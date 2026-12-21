from pathlib import Path
import json
import os
import subprocess
import tempfile
import unittest

from codex_team.git import git
from codex_team.scheduler import native_dispatch

TEAM = Path(__file__).resolve().parents[1] / "team"


class DispatchTest(unittest.TestCase):
    def test_longest_remaining_chain_wins_and_ties_keep_plan_order(self):
        graph = {
            "leaf": [], "wide": [], "z": [], "a": [], "held": [], "conflict": [],
            "left": ["wide"], "right": ["wide"], "third": ["wide"],
            "finish": ["join"], "join": ["z", "a"],
            "blocked": ["held", "conflict"], "further": ["blocked"], "last": ["further"],
        }
        tasks = {key: {"status": "queued", "depends_on": deps} for key, deps in graph.items()}
        tasks["conflict"]["status"] = "conflict"
        ready = ["leaf", "wide", "z", "a", "held"]
        result = native_dispatch(tasks, ready, parallel=5)
        self.assertEqual(result["recommend"], ["z", "a", "wide", "leaf", "held"])
        self.assertEqual(ready, ["leaf", "wide", "z", "a", "held"])

    def test_revision_returned_after_refill_can_exceed_capacity(self):
        statuses = {"new": "queued", "working": "claimed", "fix": "revise",
                    "sent": "submitted", "passed": "reviewed", "done": "integrated"}
        tasks = {key: {"status": status, "depends_on": []} for key, status in statuses.items()}
        self.assertEqual(native_dispatch(tasks, ["new"], parallel=1, host_slots=4), {
            "open_slots": 0, "host_slots": 4, "recommend": [], "review": ["sent"], "integrate": ["passed"],
        })


def task(name, *deps, write=False):
    return {"id": name, "title": name, "role": "team_builder", "mode": "write" if write else "read",
            "paths": [f"{name}.txt"] if write else [], "depends_on": list(deps),
            "acceptance": ["Verify the fixture"], "skills": []}


class DispatchCliTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.repo = root / "repo"
        self.env = dict(os.environ, CODEX_TEAM_STATE=str(root / "state"))
        (self.repo / ".codex-team").mkdir(parents=True)
        (self.repo / ".codex-team/team.toml").write_text("[run]\nparallel = 2\n")
        git(self.repo, "init", "-b", "main")
        git(self.repo, "commit", "--allow-empty", "-m", "fixture")
        self.run_id = self.work("start", "--provider", "codex", "--brief", "Fixture")["id"]

    def work(self, command, *args, tasks=None, expected=0):
        cmd = [str(TEAM), "work", command]
        if command != "start":
            cmd.append(self.run_id)
        if tasks is not None:
            cmd.extend(["--file", "-"])
        result = subprocess.run([*cmd, *args], cwd=self.repo, env=self.env, text=True, capture_output=True,
                                input=json.dumps({"tasks": tasks}) if tasks is not None else None, timeout=30)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stderr if expected else json.loads(result.stdout)

    def test_reject_invalid_headroom_before_saving_plan(self):
        error = self.work("plan", "--host-slots", "-1", tasks=[task("old")], expected=2)
        self.assertIn("--host-slots", error)
        self.assertIn("--host-slots", self.work("show", "--host-slots", "1.5", expected=2))
        self.assertEqual(self.work("show")["board"], {})

    def test_recommendations_follow_claim_review_revision_and_integration(self):
        tasks = [task("aside"), task("slow"), task("core", write=True), task("build", "core")]
        plan = self.work("plan", "--compact", "--host-slots", "1", tasks=tasks)
        self.assertEqual(plan["ready"], ["aside", "slow", "core"])
        self.assertEqual(plan["dispatch"], {
            "open_slots": 2, "host_slots": 1, "recommend": ["core"], "review": [], "integrate": [],
        })
        shown = self.work("show")
        self.assertEqual(shown["dispatch"]["recommend"], ["core", "aside"])
        self.assertIsNone(shown["dispatch"]["host_slots"])
        self.assertEqual(self.work("show", "--compact")["dispatch"], shown["dispatch"])

        # A coordinator can still pick any ready task. Every claim rechecks the ledger.
        self.work("claim", "slow", "--agent", "reader")
        core = self.work("claim", "core", "--agent", "writer")
        self.assertIn("occupied", self.work("claim", "aside", "--agent", "extra", expected=1))
        self.assertIn("immutable", self.work("plan", tasks=tasks, expected=1))
        extended = self.work("plan", "--extend", "--host-slots", "4", tasks=[task("verify", "build")])
        self.assertEqual(extended["ready"], ["aside"])
        self.assertEqual(extended["dispatch"]["recommend"], [])
        self.assertEqual(extended["board"]["core"]["agent"], "writer")

        path = Path(core["cwd"]) / "core.txt"
        path.write_text("draft")
        first = self.work("submit", "core", "--agent", "writer", "--summary", "Draft")["submission"]
        shown = self.work("show", "--compact", "--host-slots", "2")
        self.assertEqual(shown["dispatch"], {
            "open_slots": 1, "host_slots": 2, "recommend": ["aside"], "review": ["core"], "integrate": [],
        })
        self.assertIn("approval", self.work("integrate", "core", expected=1))
        self.work("review", "core", "--submission", first, "--agent", "reviewer",
                  "--verdict", "revise", "--evidence", "Replace draft")
        self.assertEqual(self.work("show")["dispatch"]["open_slots"], 0)
        self.assertIn("occupied", self.work("claim", "aside", "--agent", "extra", expected=1))
        self.assertEqual(self.work("claim", "core", "--agent", "writer")["cwd"], core["cwd"])
        path.write_text("final")
        final = self.work("submit", "core", "--agent", "writer", "--summary", "Final")["submission"]
        review = ("core", "--verdict", "pass", "--evidence", "Verified final")
        self.assertIn("token", self.work("review", *review, "--submission", first, "--agent", "reviewer", expected=1))
        self.assertIn("different", self.work("review", *review, "--submission", final, "--agent", "writer", expected=1))
        self.work("review", *review, "--submission", final, "--agent", "reviewer")
        waiting = self.work("show", "--compact", "--host-slots", "0")
        self.assertEqual(waiting["dispatch"], {
            "open_slots": 1, "host_slots": 0, "recommend": [], "review": [], "integrate": ["core"],
        })
        self.assertIn("dependencies", self.work("claim", "build", "--agent", "next", expected=1))
        self.work("integrate", "core")
        refill = self.work("show")
        self.assertEqual(refill["ready"], ["aside", "build"])
        self.assertEqual(refill["dispatch"]["recommend"], ["build"])
        self.assertEqual(refill["dispatch"]["integrate"], [])
        self.assertEqual(refill["board"]["slow"]["status"], "claimed")
        build = self.work("claim", "build", "--agent", "next")
        self.assertEqual((Path(build["cwd"]) / "core.txt").read_text(), "final")
