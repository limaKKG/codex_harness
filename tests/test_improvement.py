from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from codex_team.git import git, git_text, head


TEAM = Path(__file__).resolve().parents[1] / "team"
GATE = ("--gate", "improvement")
CHECK = """\
import sys
from pathlib import Path
features = Path("features").read_text().split()
if "broken" in features:
    sys.exit(2)
if sys.argv[1] not in features:
    print("CODEX_TEAM_REGRESSION")
    sys.exit(1)
"""


def check(feature):
    return {"id": feature, "argv": [sys.executable, "-c", CHECK, feature]}


class ImprovementTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.repo = self.root / "project"
        self.repo.mkdir()
        git(self.repo, "init", "-b", "main")
        self.mutant = self.revision("broken")
        self.baseline = self.revision("stable old")
        self.candidate = self.revision("stable new-a new-b")

    def revision(self, features):
        (self.repo / "features").write_text(features)
        git(self.repo, "add", "features")
        git(self.repo, "commit", "-m", features)
        return head(self.repo)

    def benchmark(self, cases, *args, expected, baseline="HEAD~", mutants=()):
        spec = self.root / "spec.json"
        output = self.root / "result.json"
        spec.write_text(json.dumps({"name": "features", "cases": cases, "mutants": mutants}))
        before = git_text(self.repo, "show-ref")
        result = subprocess.run([str(TEAM), "benchmark", "--spec", spec, "--baseline", baseline,
                                 "--candidate", "HEAD", "--output", output, *args],
                                cwd=self.repo, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, expected, result.stderr + result.stdout)
        self.assertEqual(git_text(self.repo, "show-ref"), before)
        self.assertEqual(head(self.repo), self.candidate)
        self.assertEqual(output.read_text(), result.stdout)
        return json.loads(result.stdout)

    def test_two_wins_advance_despite_known_miss_and_broken_mutant(self):
        cases = [check(name) for name in ("new-a", "new-b", "stable", "missing")]
        classic = self.benchmark(cases, expected=1)
        self.assertNotIn("improvement", classic)
        report = self.benchmark(cases, *GATE, expected=0, mutants=[{"name": "bad", "revision": self.mutant}])
        self.assertFalse(report["summary"]["candidate_passed_all"])
        self.assertEqual(report["mutations"]["ineligible"], 1)
        self.assertEqual(report["improvement"], {
            "passed": True, "reasons": [], "improved": ["new-a", "new-b"], "regressed": [],
            "unchanged": ["stable", "missing"], "lift_pp": 50, "next_incumbent": self.candidate,
            "inconclusive": [],
        })

    def test_repeated_single_win_cannot_advance_even_when_candidate_perfect(self):
        cases = [check("new-a"), check("stable")]
        self.assertNotIn("improvement", self.benchmark(cases, expected=0))
        report = self.benchmark(cases, *GATE, "--repeat", "3", expected=1)
        self.assertEqual(report["comparison"]["pass_difference"], 3)
        self.assertEqual(report["improvement"]["reasons"], ["fewer_than_two_wins"])
        self.assertEqual(report["improvement"]["next_incumbent"], self.baseline)

    def test_positive_lift_does_not_override_a_regression(self):
        report = self.benchmark([check("new-a"), check("old"), check("new-b")], *GATE, expected=1)
        gate = report["improvement"]
        self.assertGreater(gate["lift_pp"], 0)
        self.assertEqual(gate["regressed"], ["old"])
        self.assertEqual(gate["reasons"], ["regressions"])
        self.assertEqual(gate["next_incumbent"], self.baseline)

    def test_ties_same_commit_aliases_and_same_command_under_new_id(self):
        tie = self.benchmark([check("stable")], *GATE, expected=1)
        self.assertIn("no_total_gain", tie["improvement"]["reasons"])
        same = self.benchmark([check("stable")], *GATE, baseline=self.candidate, expected=1)
        self.assertIn("same_commit", same["improvement"]["reasons"])
        cases = [check("new-a"), {**check("new-a"), "id": "copy"}]
        self.assertNotIn("improvement", self.benchmark(cases, expected=0))
        duplicate = self.benchmark(cases, *GATE, expected=1)
        self.assertIn("duplicate_argv", duplicate["improvement"]["reasons"])

    def test_unmarked_baseline_failures_cannot_be_wins(self):
        code = "import sys; sys.exit(int(sys.argv[1] not in open('features').read()))"
        cases = [{"id": name, "argv": [sys.executable, "-c", code, name]} for name in ("new-a", "new-b")]
        report = self.benchmark(cases, *GATE, expected=1)
        gate = report["improvement"]
        self.assertFalse(gate["passed"])
        self.assertEqual(gate["improved"], [])
        self.assertIsNone(gate["lift_pp"])
        self.assertEqual(gate["next_incumbent"], self.baseline)
        self.assertEqual([row["condition"] for row in gate["inconclusive"]], ["baseline", "baseline"])

    def test_abnormal_or_ambiguous_results_on_either_side_block_two_real_wins(self):
        scripts = {
            "time": "import time; time.sleep(10)",
            "signal": "import os, signal; os.kill(os.getpid(), signal.SIGTERM)",
            "write": "open('new-file', 'w').close()",
            "bad-exit": "import sys; print('CODEX_TEAM_REGRESSION'); sys.exit(2)",
            "bad-marker": "print('CODEX_TEAM_REGRESSION')",
        }
        cases = [check("new-a"), check("new-b"), {"id": "absent", "argv": ["./no-such-command"]}]
        cases.extend({"id": key, "argv": [sys.executable, "-c", code]} for key, code in scripts.items())
        report = self.benchmark(cases, *GATE, "--timeout", "1", expected=1)
        gate = report["improvement"]
        self.assertEqual(gate["reasons"], ["inconclusive"])
        self.assertEqual(gate["improved"], ["new-a", "new-b"])
        self.assertEqual(gate["unchanged"], [])
        for side in ("baseline", "candidate"):
            self.assertEqual({row["case"]: row["kind"] for row in gate["inconclusive"] if row["condition"] == side},
                             {"time": "timeout", "signal": "signal", "write": "modified_worktree",
                              "absent": "launch_error", "bad-exit": "completed", "bad-marker": "completed"})
