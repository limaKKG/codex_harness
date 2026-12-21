from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from codex_team import TeamError
from codex_team.contracts import validate, writer_overlaps
from codex_team.git import git
from codex_team.quality import QualityGate, digest
from codex_team.runner import Runner
from codex_team.state import State
from codex_team.verification import QA_PLAN, validate_qa_plan


ROOT = Path(__file__).resolve().parents[1]
TASK = "backend/fixture"


class CriterionContractTest(unittest.TestCase):
    def setUp(self):
        self.writers = {TASK: {"acceptance": ["file exists", "correct value"]},
                        "web/show": {"acceptance": ["display value"]}}
        self.check = {"id": "exists", "argv": ["python3", "-c", "assert open('label.txt')"],
                      "criterion": "file exists", "expectation": "invariant",
                      "targets": [TASK], "criterion_ids": [TASK + "#1"]}

    def plan(self, **changes):
        return {"summary": "Check the output", "questions": [], "checks": [{**self.check, **changes}]}

    def test_strict_schema_and_target_validation(self):
        validate(self.plan(), QA_PLAN)
        for ids in ([], [TASK + "#0"], [TASK + "#3"], ["web/show#1"], [TASK + "#1"] * 2):
            with self.subTest(ids=ids), self.assertRaises(TeamError):
                validate_qa_plan(self.plan(criterion_ids=ids), self.writers)
        with self.assertRaises(TeamError):
            validate_qa_plan(self.plan(targets=[TASK, "web/show"]), self.writers)
        validate_qa_plan(self.plan(targets=[TASK, "web/show"], criterion_ids=[TASK + "#2", "web/show#1"]),
                         self.writers)

    def test_legacy_mapping_only_for_unambiguous_tasks(self):
        legacy = self.plan()
        del legacy["checks"][0]["criterion_ids"]
        with self.assertRaises(TeamError):
            validate(legacy, QA_PLAN)
        with self.assertRaises(TeamError):
            validate_qa_plan(legacy, self.writers)
        legacy["checks"][0]["targets"] = ["web/show"]
        upgraded = validate_qa_plan(legacy, self.writers)
        self.assertEqual(upgraded["checks"][0]["criterion_ids"], ["web/show#1"])
        self.assertNotIn("criterion_ids", legacy["checks"][0])

    def test_overlap_warning_respects_transitive_dependencies_and_path_segments(self):
        tasks = {
            "a": {"mode": "write", "paths": ["src"], "depends_on": []},
            "read": {"mode": "read", "paths": ["src"], "depends_on": ["a"]},
            "b": {"mode": "write", "paths": ["src/app"], "depends_on": ["read"]},
            "c": {"mode": "write", "paths": ["src/lib", "src2"], "depends_on": []},
        }
        self.assertEqual(list(writer_overlaps(tasks)), [(["a", "c"], ["src/lib"])])


class CriterionRunTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.repo = root / "repo"
        git(root, "init", "-b", "main", str(self.repo))
        (self.repo / "README.md").write_text("# Test project\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "baseline")
        (root / "threads").mkdir()
        self.env = dict(os.environ, FAKE_CODEX_STATE=str(root / "threads"), CODEX_TEAM_STATE=str(root / "runs"))

    def cli(self, *args, expected=0):
        result = subprocess.run([str(ROOT / "team"), "-C", str(self.repo), "--codex", str(ROOT / "tests/fake_codex.py"),
                                 *args, "--non-interactive"], env=self.env, cwd=self.repo, capture_output=True,
                                text=True, timeout=45)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def start(self, *args, expected=0):
        self.cli("run", *args, expected=expected)
        path, = Path(self.env["CODEX_TEAM_STATE"]).glob("*/*/run.sqlite3")
        return self.enterContext(State(path.parent.parent, path.parent.name))

    def test_warning_precedes_execution_and_keeps_reconciliation(self):
        state = self.start("--streams", "backend,ml", "conflict")
        events = state.events()
        warning, = [e for e in events if e["kind"] == "writer_overlap"]
        self.assertEqual(warning["data"]["tasks"], [TASK, "ml/fixture"])
        self.assertEqual(warning["data"]["paths"], ["shared.txt"])
        self.assertIn("depends_on", warning["data"]["message"])
        self.assertLess(warning["seq"], next(e["seq"] for e in events if e["kind"] == "task_start"))
        self.assertTrue(any(e["kind"] == "merge_conflict" for e in events))

    def test_missing_criterion_gets_real_probe_and_repair_across_resume(self):
        state = self.start("--quality", "max", "--streams", "backend", "--max-turns", "8",
                           "qa-criteria", expected=1)
        frozen = state.get("qa_frozen")
        self.assertEqual(set(frozen["acceptance_criteria"]), {TASK + "#1", TASK + "#2"})
        self.assertIsNotNone(state.get("pending_repair"))
        self.cli("resume", state.run_id, "--max-turns", "20")
        self.assertEqual(state.get("qa_frozen"), frozen)
        lane, = [lane for lane in frozen["lanes"] if lane["lane"] == "coverage-1"]
        self.assertEqual(lane["baseline"][0]["criterion_ids"], [TASK + "#2"])
        self.assertEqual(lane["baseline"][0]["receipt"]["head"], state.get("base"))
        rejected, = state.get("rejected_candidates")
        for commit, verdict in [(rejected, "revise"), (state.get("head"), "pass")]:
            report = json.loads((state.path / "verification" / f"{commit}.json").read_text())
            self.assertEqual(report["digest"], frozen["digest"])
            check, = [c for lane in report["lanes"] for c in lane["checks"] if TASK + "#2" in c["criterion_ids"]]
            self.assertEqual(check["receipt"]["head"], commit)
            self.assertEqual(check["verdict"], verdict)
            self.assertTrue(Path(check["receipt"]["log"]).is_file())

    async def replay_plan(self, state):
        runner = Runner(state, self.repo)
        runner.retry_blockers = state.get("status") == "failed"
        await runner.plan()
        return runner

    async def test_resume_pins_skill_assignments_for_unchanged_contracts(self):
        state = self.start("--quality", "max", "--streams", "backend", "--max-turns", "7", "single", expected=1)
        original = state.get("plan")
        self.assertEqual(original[TASK]["skills"], [])
        frozen = state.get("qa_frozen")
        self.assertEqual(len(frozen["lanes"]), 3)

        # A newer vocabulary could classify the same task differently on upgrade.
        with patch("codex_team.runner.select_skills", return_value=["backend-engineering"]):
            runner = await self.replay_plan(state)
            self.assertEqual(runner.tasks, original)
            gate = QualityGate(runner)
            await gate.freeze(await gate.plan_lanes())
            self.assertEqual(state.get("qa_frozen"), frozen)

        self.cli("resume", state.run_id, "--max-turns", "9")
        self.assertEqual(state.get("status"), "complete")
        self.assertEqual(sum(e["kind"] == "qa_plan_frozen" for e in state.events()), 3)

    async def test_existing_skill_list_is_reused_only_for_the_same_task(self):
        state = self.start("--streams", "backend", "single")
        prior = state.get("plan")
        prior[TASK]["skills"] = ["architecture-docs"]
        state.set("plan", prior)
        await self.replay_plan(state)
        self.assertEqual(state.get("plan"), prior)

        prior[TASK]["acceptance"] = ["A different requirement"]
        state.set("plan", prior)
        await self.replay_plan(state)
        self.assertEqual(state.get("plan")[TASK]["skills"], [])

    async def test_legacy_single_criterion_plan_resumes_from_original_probe_receipts(self):
        state = self.start("--quality", "max", "--streams", "backend", "single")
        runner = Runner(state, self.repo)
        runner.tasks = state.get("plan")
        runner.route = state.get("terms")
        gate = QualityGate(runner)
        lanes = state.get("qa_frozen")["lanes"]
        for lane in lanes:
            for check, evidence in zip(lane["checks"], lane["baseline"]):
                del check["criterion_ids"], evidence["criterion_ids"], evidence["receipt"]["check_digest"]
                key = gate.probe_key(lane["lane"], state.get("base"), check, "baseline")
                state.set(key, evidence["receipt"])
            state.set(f"qa/{gate.identity}/plans/{lane['lane']}", lane)
        plan = {lane["lane"]: lane["checks"] for lane in lanes}
        state.set("qa_frozen", {"digest": digest(plan), "lanes": lanes})
        await gate.freeze(await gate.plan_lanes())
        for lane in state.get("qa_frozen")["lanes"]:
            self.assertEqual(lane["checks"][0]["criterion_ids"], [TASK + "#1"])
            self.assertEqual(lane["baseline"][0]["criterion_ids"], [TASK + "#1"])

    async def test_invalid_cached_coverage_or_baseline_does_not_freeze(self):
        state = self.start("--quality", "max", "--streams", "backend", "qa-criteria")
        runner = Runner(state, self.repo)
        runner.tasks = state.get("plan")
        runner.route = state.get("terms")
        gate = QualityGate(runner)
        lanes = state.get("qa_frozen")["lanes"]
        initial = [lane for lane in lanes if lane["lane"] != "coverage-1"]
        wrong_head = deepcopy(initial)
        wrong_head[0]["baseline"][0]["receipt"]["head"] = "stale"
        with self.assertRaises(TeamError):
            await gate.freeze(wrong_head)
        wrong_command = deepcopy(initial)
        wrong_command[0]["checks"][0]["argv"] = ["python3", "-c", "pass"]
        with self.assertRaises(TeamError):
            await gate.freeze(wrong_command)
        wrong_regression = deepcopy(initial)
        wrong_regression[0]["baseline"][0]["receipt"]["regression_marker"] = False
        with self.assertRaises(TeamError):
            await gate.freeze(wrong_regression)
        key = f"qa/{gate.identity}/plans/coverage-1"
        stale = state.get(key)
        stale["checks"][0]["criterion_ids"] = [TASK + "#1"]
        state.set(key, stale)
        with self.assertRaises(TeamError):
            await gate.freeze(initial)
