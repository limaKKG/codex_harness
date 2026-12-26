import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from codex_team.briefing import briefing
from codex_team.git import git

TEAM = Path(__file__).resolve().parents[1] / "team"


class BriefingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.repo = root / "repo"
        self.env = dict(os.environ, CODEX_TEAM_STATE=str(root / "state"))
        (self.repo / "src").mkdir(parents=True)
        (self.repo / "AGENTS.md").write_text("Committed guidance")
        (self.repo / "src/AGENTS.md").write_text("Test the scoped paths")
        git(self.repo, "init", "-b", "main")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "fixture")
        (self.repo / "AGENTS.md").write_text("Manual pinned guidance")
        self.run_id = self.work("start", "--model-profile", "host", "Fixture")["id"]
        (self.repo / "AGENTS.md").write_text("Unpinned change")

    def work(self, command, *args, data=None, expected=0):
        cmd = [str(TEAM), "work", command]
        if command != "start":
            cmd.append(self.run_id)
        result = subprocess.run([*cmd, *args], cwd=self.repo, env=self.env, text=True, capture_output=True,
                                input=json.dumps(data) if data else None, timeout=30)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stderr if expected else json.loads(result.stdout)

    def test_claim_keeps_scope_guides_skills_and_resume_controls(self):
        task = dict(id="fix", mode="write", role="team_builder", paths=["src/new.py"], depends_on=[],
                    skills=["project-verification"], title="Implement fix", acceptance=["Check result"])
        self.work("plan", "--file", "-", data={"tasks": [task]})
        claim = ("claim", "fix", "--agent", "worker")
        brief = self.work(*claim, "--briefing")
        original = self.work(*claim)
        self.assertEqual(brief, briefing(original))
        self.assertEqual(original["task"]["skill_guidance"], brief["skill_guidance"])
        self.assertEqual(brief["task"]["acceptance"], task["acceptance"])
        self.assertNotIn("workflow", original)
        self.assertIn("text", original["project_guide"])
        text = json.dumps(brief)
        for guide in ("Manual pinned guidance", "Test the scoped paths"):
            self.assertEqual(text.count(guide), 1)
        self.assertNotIn("Unpinned change", text)
        self.assertLess(len(text), len(json.dumps(original)))
        self.assertIn("already assigned", self.work("claim", "fix", "--agent", "peer", "--briefing", expected=1))
        (Path(brief["cwd"]) / "src/new.py").write_text("value = 1")
        token = self.work("submit", "fix", "--agent", "worker", "--summary", "First change")["submission"]
        self.work("review", "fix", "--agent", "reviewer", "--submission", token,
                  "--verdict", "revise", "--evidence", "Handle edge cases")
        resumed = self.work(*claim, "--briefing")
        self.assertEqual(resumed["task"]["review"]["evidence"], "Handle edge cases")
        self.assertEqual(resumed["cwd"], brief["cwd"])

    def test_read_only_no_guide_and_dependency(self):
        packet = dict(cwd="/work", base="base", task={"mode": "read", "paths": []},
                      dependency_handoffs=[{"producer": "a", "artifacts": ["data"]}],
                      native_agent_id="reader", skill_guidance=[], instructions="", project_guide={}, scoped_guides=[])
        brief = briefing(packet)
        self.assertIn("read-only", brief["workflow"])
        self.assertEqual(brief["dependency_handoffs"], packet["dependency_handoffs"])
        self.assertIsNone(brief["project_guide"])
