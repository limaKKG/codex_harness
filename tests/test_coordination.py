from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from codex_team import TeamError
from codex_team.git import git
from codex_team.native import validated_plan
from codex_team.scheduler import native_dispatch


def task(name, *deps, **options):
    return {"id": name, "title": name, "role": "team_builder", "mode": "read", "depends_on": list(deps),
            "paths": [], "skills": [], "acceptance": ["Valid response", "Missing fields rejected"], **options}


class PolicyTests(unittest.TestCase):
    def test_bad_resources_and_unknown_modes_are_rejected(self):
        for value in ("ios", None, [None], ["port:8080"], ["dev", "dev"], ["../other"]):
            with self.subTest(value=value), self.assertRaises(TeamError):
                validated_plan({"tasks": [task("a", resources=value)]}, 2)
        with self.assertRaises(TeamError):
            validated_plan({"tasks": [task("a", evidence_mode="ignore")]}, 2)

    def test_reserve_only_with_pending_reviews_and_spare_host_capacity(self):
        tasks = {name: task(name, status="queued") for name in ("a", "b", "c")}
        tasks["a"].update(status="submitted")
        ready = ["b", "c"]
        for free, target in [(0, []), (1, []), (2, ["b"]), (3, ready)]:
            actual = native_dispatch(tasks, ready, 2, free, reserve_review=10)
            self.assertEqual(actual["recommend"], target)
            self.assertEqual(actual["reserved_for_review"], min(1, free))
        tasks["a"]["review_start"] = {"agent": "independent"}
        result = native_dispatch(tasks, ready, 2, 2, reserve_review=1)
        self.assertEqual((result["review"], result["reviewing"], result["recommend"]), ([], ["a"], ready))


class CoordinationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.repo = root / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-b", "main")
        git(self.repo, "commit", "--allow-empty", "-m", "fixture")
        self.env = dict(os.environ, CODEX_TEAM_STATE=str(root / "state"))
        self.team = Path(__file__).resolve().parents[1] / "team"
        self.run_id = self.work("start", "--provider", "codex", "--brief", "Fixture")["id"]

    def work(self, command, *args, plan=None, error=None):
        cmd = [self.team, "work", command]
        if command != "start":
            cmd.append(self.run_id)
        if plan is not None:
            cmd.extend(["--file", "-"])
        result = subprocess.run([*cmd, *args], cwd=self.repo, env=self.env, text=True, capture_output=True,
                                input=json.dumps({"tasks": plan}) if plan is not None else None, timeout=30)
        if error:
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn(error, result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def claim(self, name, **options):
        return self.work("claim", name, "--agent", "writer", **options)

    def submit(self, name, *args, **options):
        return self.work("submit", name, "--agent", "writer", "--summary", "Inspection", *args, **options)

    def approve(self, name, token, *args, **options):
        return self.work("review", name, "--submission", token, "--agent", "peer", "--verdict", "pass",
                         "--evidence", "Inspected fixture", *args, **options)

    def test_resources_held_until_integration_or_retry(self):
        specs = [task("a", resources=["device"]), task("b", resources=["device"]), task("free")]
        self.work("plan", "--reserve-review", "1", plan=specs, error="--host-slots")
        self.assertEqual(self.work("show")["board"], {})
        initial = self.work("plan", "--compact", plan=specs)["dispatch"]
        self.assertEqual(initial["recommend"], ["a", "free"])
        self.assertEqual(initial["resource_conflicts"], {"b": {"device": "a"}})
        self.claim("b")  # recommendations never own the resource
        self.work("plan", "--extend", plan=[task("c", resources=["device"])])
        self.claim("c", error="device")
        self.work("retry", "b", "--agent", "lead")
        self.claim("a")
        token = self.submit("a")["submission"]
        self.claim("b", error="device")
        self.assertEqual(self.work("show", "--host-slots", "1", "--reserve-review", "1")["dispatch"]["recommend"], [])
        self.work("review-start", "a", "--submission", token, "--agent", "peer")
        during = self.work("show", "--compact", "--host-slots", "1", "--reserve-review", "1")["dispatch"]
        self.assertEqual(during["recommend"], ["free"])
        self.assertEqual(during["reviewing"], ["a"])
        self.approve("a", token)
        self.claim("b", error="device")
        self.work("integrate", "a")
        self.assertEqual(self.claim("b")["task"]["resources"], ["device"])

    def test_handoff_is_bound_to_approval_and_revalidated_on_the_claim_base(self):
        specs = [task("producer", mode="write", paths=["shape"]),
                 task("rewrite", "producer", mode="write", paths=["shape"]),
                 task("consumer", "producer", "rewrite")]
        self.work("plan", plan=specs)
        path = Path(self.claim("producer")["cwd"]) / "shape"
        path.write_text("first")
        self.submit("producer", "--artifact", "absent", error="regular file")
        old = self.submit("producer")["submission"]
        packet = self.submit("producer", "--artifact", "shape")
        token = packet["submission"]
        self.assertNotEqual(token, old)
        self.assertEqual(self.submit("producer", "--artifact", "shape")["submission"], token)
        self.approve("producer", old, error="token")
        path.write_text("unreviewed")
        self.approve("producer", token)
        self.work("integrate", "producer")
        rewrite = self.claim("rewrite")
        first = rewrite["dependency_handoffs"][0]
        self.assertEqual(first["candidate_commit"], packet["candidate_commit"])
        self.assertEqual(first["artifacts"][0]["status"], "current")
        self.assertEqual(first["artifacts"][0]["sha256"], sha256(b"first").hexdigest())
        (Path(rewrite["cwd"]) / "shape").write_text("new")
        self.approve("rewrite", self.submit("rewrite", "--artifact", "shape")["submission"])
        self.work("integrate", "rewrite")
        inputs = self.claim("consumer")["dependency_handoffs"]
        self.assertEqual([x["artifacts"][0]["status"] for x in inputs], ["changed", "current"])
        self.assertEqual(self.claim("consumer")["dependency_handoffs"], inputs)

    def test_mapped_pass_requires_all_items_and_links_evidence_in_delivery(self):
        self.work("plan", plan=[task("check", evidence_mode="criteria")])
        self.claim("check")
        token = self.submit("check")["submission"]
        first = ("--criterion", "1", "Valid fixture returned 200")
        self.approve("check", token, *first, error="items 2")
        self.approve("check", token, *first, *first, error="distinct")
        self.approve("check", token, "--criterion", "0", "Extra", error="distinct")
        self.approve("check", token, *first, "--criterion", "2", "Missing type returned 400")
        self.assertEqual(self.work("show", "--compact")["board"]["check"]["review"]["unmapped_criteria"], [])
        self.work("integrate", "check")
        checked = self.work("check")
        result = self.work("finish", "--head", checked["head"], "--agent", "auditor", "--evidence", "Audit")
        self.assertIn("Missing type returned 400", Path(result["verification"]["report"]).read_text())

    def test_retry_and_repair_retain_criteria_and_resources(self):
        self.work("plan", plan=[task("inspect", resources=["tablet"], evidence_mode="criteria")])
        self.claim("inspect")
        self.work("retry", "inspect", "--agent", "lead")
        self.assertEqual(self.claim("inspect")["task"]["evidence_mode"], "criteria")
        token = self.submit("inspect")["submission"]
        self.approve("inspect", token, "--criterion", "1", "OK", "--criterion", "2", "Rejected")
        self.work("integrate", "inspect")
        repair = self.work("repair", "inspect", "--agent", "lead", "--reason", "Missing edge")["task"]
        self.assertEqual((repair["evidence_mode"], repair["resources"]), ("criteria", ["tablet"]))

    def test_skill_change_since_claim_is_visible_and_retry_repins(self):
        path = self.repo / ".agents/skills/design-quality/SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text("original")
        self.work("plan", plan=[task("design", skills=["design-quality"])])
        claimed = self.claim("design")["skill_guidance"][0]
        path.write_text("changed")
        updated = self.claim("design")["skill_guidance"][0]
        self.assertTrue(updated["changed_since_claim"])
        self.assertEqual(updated["claim_sha256"], claimed["sha256"])
        self.assertEqual(self.submit("design")["skill_guidance"][0], updated)
        self.work("retry", "design", "--agent", "lead")
        self.assertNotIn("changed_since_claim", self.claim("design")["skill_guidance"][0])

    def test_extensions_respect_the_original_order_of_repairs(self):
        def writer(name, *deps):
            return task(name, *deps, mode="write", paths=["server"])

        def integrate(name):
            packet = self.claim(name)
            self.approve(name, self.submit(name)["submission"])
            self.work("integrate", name)
            return packet

        self.work("plan", plan=[writer("first"), writer("second", "first")])
        integrate("first")
        integrate("second")
        repair = self.work("repair", "first", "--agent", "lead", "--reason", "Missing case")["task"]["id"]
        # The repair was appended only after both earlier writers had integrated.
        self.work("plan", "--extend", plan=[task("unrelated")])
        for unsafe in (writer("unordered"), writer("parallel", "second")):
            self.work("plan", "--extend", plan=[unsafe], error="Overlapping writers")
        extended = self.work("plan", "--extend", plan=[writer("followup", repair)])
        self.assertEqual(extended["board"][repair]["depends_on"], ["first"])
        self.assertNotIn("followup", extended["ready"])
        self.assertEqual([x["producer"] for x in integrate(repair)["dependency_handoffs"]], ["first"])
        self.assertIn("followup", self.work("show")["ready"])
        self.work("plan", "--extend", plan=[writer("other", repair)], error="Overlapping writers")
