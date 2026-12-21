import asyncio
from pathlib import Path
import tempfile
import unittest
from unittest.mock import DEFAULT, patch

from codex_team import TeamError
from codex_team.git import git, head
from codex_team.runner import NeedsInput, Runner
from codex_team.state import State, new_id


class RepairHandoffsTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        repo = Path(temp).resolve() / "repo"
        git(repo.parent, "init", "-b", "main", str(repo))
        git(repo, "commit", "--allow-empty", "-m", "rejected")
        self.base = head(repo)
        self.state = self.enterContext(State(repo.parent / "runs", new_id(), create=True))
        self.state.set("base", self.base)
        self.state.set("settings", {"run": {"parallel": 2, "max_revisions": 0}})
        self.runner = Runner(self.state, repo)
        self.runner.trees.start()
        self.runner.ask = self.ask
        self.work = []
        self.pause = None

    def task(self, name, *deps, mode="write"):
        self.runner.tasks[name] = {"id": name, "mode": mode, "depends_on": list(deps),
                                   "role": "backend_engineer", "stream": "backend", "paths": [name]}
        self.state.set(f"done/{name}", {"result": {"summary": f"old {name}"}})

    async def ask(self, phase, key, actor, role, cwd, context, **options):
        if phase == "repair":
            return {"targets": [{"task": name, "instruction": "fix"} for name in context["probe_targets"]]}
        if phase == "review":
            return {"verdict": "pass", "evidence": [context["candidate_commit"]]}
        self.assertEqual(phase, "work")
        name = context["task"]["id"]
        self.work.append((name, head(cwd), context["dependency_handoffs"]))
        await asyncio.sleep(0)
        if self.pause == name:
            raise NeedsInput(actor, [{"prompt": "Continue?"}])
        artifacts = []
        if context["task"]["mode"] == "write":
            with (cwd / name).open("a") as output:
                output.write("repaired\n")
            artifacts.append(name)
        return {"summary": f"new {name}", "status": "done", "artifacts": artifacts, "evidence": []}

    async def test_publish_repaired_packet_before_dependents_and_delivery(self):
        self.task("context", mode="read")
        self.task("first")
        self.task("second", "first", "context")
        self.task("audit", "second", "context", mode="read")
        await self.runner.repair_delivery(self.base, ["failed"], ["first", "second"])
        first = self.state.get(f"repair/{self.base}/first")
        second = self.state.get(f"repair/{self.base}/second")
        self.assertEqual(self.work[1][2], {"first": first, "context": self.state.get("done/context")})
        self.assertEqual(self.work[2][2], {"second": second, "context": self.state.get("done/context")})
        self.assertEqual(self.state.get("done/second"), second)
        self.assertEqual({item["name"] for item in self.runner.artifacts()}, {"first", "second"})

    async def test_project_unchanged_writer_and_refresh_intermediate_read_on_final_head(self):
        self.task("first")
        self.task("unchanged", "first")
        self.task("witness", "unchanged", mode="read")
        self.task("second", "witness")
        self.task("independent")
        await self.runner.repair_delivery(self.base, ["failed"], ["first", "second", "independent"])
        self.assertEqual([name for name, _, _ in self.work],
                         ["first", "independent", "witness", "second", "witness"])
        self.assertEqual(self.work[0][1], self.work[1][1])
        self.assertNotEqual(self.work[2][1], self.base)
        self.assertEqual(self.work[2][2], {"unchanged": self.state.get("done/unchanged")})
        self.assertEqual(self.work[3][2]["witness"]["observed_head"], self.work[2][1])
        final = head(self.runner.trees.integration)
        self.assertNotEqual(final, self.work[2][1])
        self.assertEqual(self.state.get("done/witness")["observed_head"], final)

    async def test_resume_republishes_saved_repair_without_repeating_work(self):
        self.task("first")
        self.task("second", "first")
        self.pause = "second"
        with self.assertRaises(NeedsInput):
            await self.runner.repair_delivery(self.base, ["failed"], ["first", "second"])
        receipt = self.state.get(f"repair/{self.base}/first")
        self.state.set("done/first", {"result": {"summary": "legacy stale handoff"}})
        self.pause = None
        await self.runner.repair_delivery(self.base, ["failed"], ["first", "second"])
        self.assertEqual([name for name, _, _ in self.work], ["first", "second", "second"])
        self.assertEqual(self.state.get("done/first"), receipt)
        self.assertEqual(self.work[-1][2], {"first": receipt})

    async def test_unintegrated_candidate_cannot_be_reused_after_its_inputs_change(self):
        self.task("context", mode="read")
        self.task("writer", "context")
        with patch.object(self.runner.trees, "integrate", side_effect=TeamError("interrupted")):
            with self.assertRaisesRegex(TeamError, "interrupted"):
                await self.runner.repair_delivery(self.base, ["failed"], ["writer"])
        updated = {"result": {"summary": "new context"}}
        self.state.set("done/context", updated)
        await self.runner.repair_delivery(self.base, ["failed"], ["writer"])
        self.assertEqual(self.work[-1][2], {"context": updated})

    async def test_resume_after_cherry_pick_before_receipt(self):
        await self.check_interrupted_receipt()

    async def test_resume_recovers_reconciled_packet_after_cherry_pick(self):
        # The second writer's first integration conflicts. Its reconciliation succeeds.
        with patch.object(self.runner.trees, "integrate", wraps=self.runner.trees.integrate,
                          side_effect=[DEFAULT, False, DEFAULT]):
            await self.check_interrupted_receipt()

    async def check_interrupted_receipt(self):
        self.task("first")
        self.task("witness", "first", mode="read")
        self.task("second", "witness")
        pending = {"rejected": self.base, "feedback": ["failed"], "targets": ["first", "second"]}
        self.state.set("pending_repair", pending)
        receipt = f"repair/{self.base}/second"
        write = self.state._set
        interrupted = []

        def interrupt(table, key, value):
            if key == receipt:
                interrupted.append(value)
                raise TeamError("receipt interrupted")
            write(table, key, value)

        with patch.object(self.state, "_set", interrupt):
            with self.assertRaisesRegex(TeamError, "receipt interrupted"):
                await self.runner.repair_delivery(**pending)
        integrated = head(self.runner.trees.integration)
        self.state.db.close()
        state = self.enterContext(State(self.state.path.parent, self.state.run_id))
        resumed = Runner(state, self.runner.repo)
        resumed.tasks = self.runner.tasks
        resumed.ask = self.ask
        resumed.trees.start()
        self.work.clear()
        await resumed.execute()
        await resumed.repair_delivery(**state.get("pending_repair"))
        self.assertEqual((resumed.trees.integration / "second").read_text(), "repaired\n")
        self.assertEqual(head(resumed.trees.integration), integrated)
        self.assertEqual([name for name, _, _ in self.work], ["witness"])
        self.assertEqual(state.get(receipt), interrupted[0])
        self.assertEqual(state.get("done/second"), interrupted[0])
        self.assertEqual(state.get("done/witness")["observed_head"], integrated)
