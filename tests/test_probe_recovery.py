"""Disrupt the actual probe subprocess inside an offline controller fixture."""

from pathlib import Path
import os
import subprocess
import tempfile
import unittest

from codex_team.git import git
from codex_team.state import State

ROOT = Path(__file__).resolve().parents[1]
FAKE = ROOT / "tests/fake_codex.py"


class ProbeRecoveryTest(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.repo = root / "repo"
        git(root, "init", "-b", "main", str(self.repo))
        (self.repo / "README.md").write_text("# Test project\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "fixture")
        (root / "threads").mkdir()
        self.env = dict(os.environ, FAKE_CODEX_STATE=str(root / "threads"), CODEX_TEAM_STATE=str(root / "runs"))
        self.wrapper = root / "offline-codex"
        self.wrapper.write_text(
            "#!/usr/bin/env python3\nimport os, sys\nfrom pathlib import Path\n"
            "if sys.argv[1] == 'sandbox':\n"
            "    cwd = Path(sys.argv[sys.argv.index('-C') + 1])\n"
            "    if cwd.name.startswith('qa-behavior-') and (cwd / 'label.txt').exists():\n"
            "        sys.exit(125)\n"
            f"os.execv({str(FAKE)!r}, [{str(FAKE)!r}, *sys.argv[1:]])\n")
        self.wrapper.chmod(0o755)

    def cli(self, *args, expected=0, binary=FAKE):
        job = subprocess.run([str(ROOT / "team"), "-C", str(self.repo), "--codex", str(binary), *args],
                             env=self.env, cwd=self.repo, capture_output=True, text=True, timeout=60)
        self.assertEqual(job.returncode, expected, job.stderr + job.stdout)
        return job.stdout + job.stderr

    def state(self):
        path, = Path(self.env["CODEX_TEAM_STATE"]).glob("*/*/run.sqlite3")
        return self.enterContext(State(path.parent.parent, path.parent.name))

    def test_failed_probe_requires_explicit_recovery_after_repair(self):
        self.cli("run", "--quality", "max", "--streams", "backend", "--non-interactive", "single",
                 binary=self.wrapper, expected=1)
        state = self.state()

        def launches():
            return [e["data"] for e in state.events() if e["kind"] == "qa_probe_start"]

        self.assertIn("--retry-qa", state.get("error"))
        old = launches()
        self.assertEqual([e["attempt"] for e in old if e["phase"] == "candidate" and e["check"] == "behavior-fixture"],
                         [1, 2])
        frozen = state.get("qa_frozen")
        with state.lock():
            busy = self.cli("resume", state.run_id, "--retry-qa", expected=1)
        self.assertIn("active runner", busy)
        self.assertIsNone(state.get("qa_retry_epoch"))
        self.assertEqual(state.get("binary"), str(self.wrapper))
        self.cli("resume", state.run_id, "--non-interactive", expected=1)
        self.assertEqual(launches(), old)
        self.cli("resume", state.run_id, "--retry-qa", "--non-interactive")
        self.assertEqual(state.get("status"), "complete")
        self.assertEqual(state.get("qa_frozen"), frozen)
        self.assertEqual(len(launches()), len(old) + 1)
        fresh = launches()[-1]
        self.assertEqual((fresh["check"], fresh["attempt"], fresh["retry_epoch"]), ("behavior-fixture", 1, 1))
        self.assertEqual(fresh["head"], state.get("verification")["head"])
        self.assertEqual(sum(e["kind"] == "qa_retry_requested" for e in state.events()), 1)
        self.cli("resume", state.run_id, "--retry-qa", expected=1)
        self.assertEqual(state.get("qa_retry_epoch"), 1)

    def test_paused_baseline_can_resume_after_repair(self):
        self.wrapper.write_text(self.wrapper.read_text().replace("and (cwd / 'label.txt').exists()",
                                                                 "and not (cwd / 'label.txt').exists()"))
        self.cli("run", "--quality", "max", "--streams", "backend", "--non-interactive", "single",
                 binary=self.wrapper, expected=1)
        state = self.state()
        self.assertIn("--retry-qa", state.get("error"))
        self.assertIsNone(state.get("qa_frozen"))
        state.set("status", "paused")
        self.cli("resume", state.run_id, "--retry-qa", "--non-interactive")
        self.assertEqual(state.get("status"), "complete")
        attempts = [e["data"]["attempt"] for e in state.events() if e["kind"] == "qa_probe_start"
                    and e["data"]["phase"] == "baseline" and e["data"]["check"] == "behavior-fixture"]
        self.assertEqual(attempts, [1, 2, 1])

    def test_native_session_rejects_controller_option(self):
        self.cli("work", "start", "--model-profile", "host", "native")
        state = self.state()
        self.assertIn("--retry-qa", self.cli("resume", state.run_id, "--retry-qa", expected=1))
        self.assertIsNone(state.get("qa_retry_epoch"))

    def test_standard_controller_rejects_option_without_applying_overrides(self):
        self.cli("run", "--quality", "standard", "--streams", "backend", "--non-interactive",
                 "--max-turns", "1", "single", expected=1)
        state = self.state()
        before = state.get("settings")
        self.assertIn("--retry-qa", self.cli("resume", state.run_id, "--max-turns", "20", "--retry-qa", expected=1))
        self.assertEqual(state.get("settings"), before)
        self.assertIsNone(state.get("qa_retry_epoch"))
