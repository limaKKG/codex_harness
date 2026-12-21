from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock

from codex_team import TeamError
from codex_team.native import validated_plan
from codex_team.runner import Runner
from codex_team.state import State, new_id


def native_task(title, acceptance, **options):
    task = {"id": "fix", "role": "team_builder", "mode": "write", "paths": ["src"],
            "depends_on": [], "title": title, "acceptance": acceptance, **options}
    return validated_plan({"tasks": [task]}, 1)["fix"]


class TaskSkillsTest(unittest.IsolatedAsyncioTestCase):
    def test_title_match_keeps_explicit_criteria_but_skips_keyword_inference(self):
        task = native_task("Fix React checkout", [
            "Use $project-verification and run an accessibility audit.",
            "Use $PROJECT-VERIFICATION and $frontend-engineering, without $security-engineering.",
            "Skip $research-lab, use $architecture-docs. Use $product-team and $unknown-method.",
        ])
        self.assertEqual(task["skills"], ["frontend-engineering", "project-verification", "architecture-docs"])
        self.assertEqual(task["skill_source"], "auto")

    def test_missing_title_match_uses_full_criteria(self):
        task = native_task("Почини оплату", [
            "Проверь в браузере через Playwright.",
            "Используй $design-quality, но не используй $market-research.",
        ])
        self.assertEqual(task["skills"], ["design-quality", "project-verification"])

    def test_native_override_replaces_both_sources(self):
        for requested in ([], ["backend-engineering"]):
            with self.subTest(requested=requested):
                task = native_task("Fix React checkout", ["Use $project-verification"], skills=requested)
                self.assertEqual(task["skills"], requested)
                self.assertEqual(task["skill_source"], "explicit")
        for invalid in (["unknown-method"], ["design-quality", "design-quality"]):
            with self.subTest(invalid=invalid), self.assertRaises(TeamError):
                native_task("Fix React checkout", ["Use $project-verification"], skills=invalid)

    async def test_unattended_and_native_respect_positive_russian_mentions(self):
        brief = "Исправь бэкенд платежей"
        criteria = ["Без $market-research и $research-lab.",
                    "Примени $security-engineering, а не $design-quality.",
                    "Проверь в браузере через Playwright."]
        await self.check_planners(brief, criteria, ["backend-engineering", "security-engineering"])

    async def test_explicit_mentions_with_exclusions_and_switches(self):
        for criterion in (
            "Use $project-verification instead of $market-research.",
            "Используй $project-verification вместо $market-research.",
            "Skip $market-research and use $project-verification.",
            "Пропусти $market-research и используй `$project-verification`.",
            "Use $project-verification, not `$research-lab`.",
            "Skip $market-research. Instead, use $project-verification.",
        ):
            with self.subTest(criterion=criterion):
                await self.check_planners("Fix React checkout", [criterion],
                                          ["frontend-engineering", "project-verification"])
        await self.check_planners("Fix React checkout", ["Не применяй $security-engineering."],
                                  ["frontend-engineering"])

    async def check_planners(self, brief, criteria, expected):
        with self.subTest(mode="native"):
            self.assertEqual(native_task(brief, criteria)["skills"], expected)

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        state = self.enterContext(State(root / "runs", new_id(), create=True))
        state.set("settings", {"run": {"parallel": 1, "checks": [], "max_tasks": 1}})
        state.set("request", {"brief": "Use $ml-systems", "allowed": ["backend"], "explicit": [],
                              "plan": False, "design_review": False, "council": "never"})
        runner = Runner(state, root)
        runner.ask = AsyncMock(side_effect=[
            {"streams": [{"name": "backend", "after": []}]},
            {"tasks": [{"id": "fix", "role": "backend_engineer", "mode": "write", "paths": ["src"],
                        "brief": brief, "depends_on": [], "acceptance": criteria}]},
        ])
        await runner.plan()
        with self.subTest(mode="unattended"):
            self.assertEqual(state.get("plan")["backend/fix"]["skills"], expected)
