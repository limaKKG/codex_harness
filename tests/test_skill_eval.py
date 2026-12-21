from hashlib import sha256
from pathlib import Path
import json
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from codex_team import TeamError
from codex_team.capabilities import evaluate
from codex_team.selection import select_skills, skill_guidance

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "docs" / "experiments" / "skills.json"


class SkillEvaluationTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.spec = self.root / "cases.json"

    def cli(self, path, *flags, code=0):
        result = subprocess.run([ROOT / "team", "capabilities", "--evaluate", path, *flags],
                                cwd=self.root, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def test_examples_are_reproducible_outside_git_and_match_task_selection(self):
        first = self.cli(EXAMPLES, "--json")
        self.assertEqual(first, self.cli(EXAMPLES, "--json"))
        report = json.loads(first)
        self.assertTrue(report["ok"])
        self.assertEqual(report["split"], "development")
        self.assertEqual(report["sha256"], sha256(EXAMPLES.read_bytes()).hexdigest())
        self.assertEqual(report["summary"], {"total": 28, "matched": 28, "misses": 0, "false_positives": 0})
        self.assertEqual(report["by_source"]["auto"]["total"], 26)
        self.assertEqual(report["by_source"]["explicit"]["total"], 2)
        self.assertEqual(set(report["by_stage"]),
                         {"research", "design", "implementation", "review", "verification", "repair"})
        for case, row in zip(json.loads(EXAMPLES.read_bytes())["cases"], report["cases"], strict=True):
            with self.subTest(case=case["id"]):
                self.assertEqual(row["id"], case["id"])
                self.assertEqual(row["selected"], select_skills(
                    case["title"], requested=case.get("skills"), acceptance=case.get("acceptance", [])))

    def test_misses_and_false_positives_count_individual_skills(self):
        cases = [
            {"id": "wrong", "stage": "review", "title": "Fix React checkout",
             "expected": ["design-quality", "backend-engineering"]},
            {"id": "reordered", "stage": "review", "title": "Исправь бэкенд",
             "acceptance": ["Используй $security-engineering."],
             "expected": ["security-engineering", "backend-engineering"]},
            {"id": "extra", "stage": "repair", "title": "Проверь оплату в браузере.", "expected": []},
        ]
        self.spec.write_text(json.dumps({"split": "held-out", "cases": cases}), encoding="utf-8")
        report = json.loads(self.cli(self.spec, "--json", code=1))
        self.assertFalse(report["ok"])
        self.assertEqual(report["split"], "held-out")
        self.assertEqual(report["summary"], {"total": 3, "matched": 1, "misses": 2, "false_positives": 2})
        self.assertEqual(report["by_stage"]["review"],
                         {"total": 2, "matched": 1, "misses": 2, "false_positives": 1})
        self.assertEqual(report["by_stage"]["repair"]["false_positives"], 1)
        self.assertEqual(report["cases"][0]["misses"], ["backend-engineering", "design-quality"])
        self.assertEqual(report["cases"][0]["false_positives"], ["frontend-engineering"])
        readable = self.cli(self.spec, code=1)
        self.assertIn("review/wrong", readable)
        self.assertIn("Unexpected project-verification", readable)

    def test_invalid_files_and_conflicting_flags_fail_without_scores(self):
        valid = EXAMPLES.read_bytes()
        repeated = valid.replace(b'"split":', b'"split":"held-out","split":', 1)
        for raw in (b"{", b"\xff", b" " * 1_000_001, repeated, valid.replace(b'"development"', b'"invalid"')):
            self.spec.write_bytes(raw)
            self.assertEqual(self.cli(self.spec, "--json", code=1), "")
        self.assertEqual(self.cli(EXAMPLES, "--for", "Fix React", code=1), "")
        self.assertEqual(self.cli(EXAMPLES, "design-quality", code=1), "")

    def test_invalid_cases_never_count_as_passes(self):
        case = {"id": "one", "stage": "design", "title": "Inspect copy", "expected": []}
        invalid = (
            [], [case, case], [None], [dict(case, id="")], [dict(case, stage=1)], [dict(case, title=" ")],
            [dict(case, title="bad\x00")], [dict(case, acceptance="not a list")], [dict(case, acceptance=[None])],
            [dict(case, expected=["unknown"])], [dict(case, expected=["research-lab", "research-lab"])],
            [dict(case, skills=None)], [dict(case, skills=["unknown"])], [dict(case, unexpected=True)],
        )
        for cases in invalid:
            with self.subTest(cases=cases), self.assertRaises(TeamError):
                self.spec.write_text(json.dumps({"split": "development", "cases": cases}), encoding="utf-8")
                evaluate(self.spec)


class GuidanceDigestTest(unittest.TestCase):
    def test_resolved_entrypoint_bytes_follow_each_host_override(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        names = ["design-quality"]
        bundled, = skill_guidance(names)
        self.assertEqual(bundled["sha256"], sha256(Path(bundled["path"]).read_bytes()).hexdigest())
        for provider, directory in (("codex", ".agents"), ("claude", ".claude")):
            with self.subTest(provider=provider):
                self.assertEqual(skill_guidance(names, repo=root, provider=provider), [bundled])
                path = root / directory / "skills" / names[0] / "SKILL.md"
                path.parent.mkdir(parents=True)
                raw = provider.encode() + b"\r\n" + b"x" * 300_000
                path.write_bytes(raw)
                resolved, = skill_guidance(names, repo=root, provider=provider)
                self.assertEqual(resolved["path"], str(path))
                self.assertEqual(resolved["sha256"], sha256(raw).hexdigest())
                (path.parent / "notes.md").write_text("Separate resource", encoding="utf-8")
                self.assertEqual(skill_guidance(names, repo=root, provider=provider), [resolved])
                path.write_bytes(raw + b"\n")
                updated, = skill_guidance(names, repo=root, provider=provider)
                self.assertNotEqual(updated["sha256"], resolved["sha256"])

    def test_unreadable_entrypoint_reports_the_name(self):
        with patch("codex_team.selection.file_digest", side_effect=OSError("read failed")):
            with self.assertRaisesRegex(TeamError, "design-quality.*read failed"):
                skill_guidance(["design-quality"])
