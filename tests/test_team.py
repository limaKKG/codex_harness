from pathlib import Path
import json
import os
import subprocess
import tempfile
import unittest

from codex_team import TeamError, VERSION
from codex_team.contracts import assert_acyclic, validate_path
from codex_team.git import Worktrees, git, git_text, head, scoped_changes
from codex_team.settings import load_settings, model_routes
from codex_team.state import State, new_id, state_root

ROOT = Path(__file__).resolve().parents[1]
FAKE = ROOT / "tests" / "fake_codex.py"


class TeamTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        (self.root / "threads").mkdir()
        self.env = dict(os.environ, CODEX_TEAM_STATE=str(self.root / "runs"),
                        FAKE_CODEX_STATE=str(self.root / "threads"))
        self.previous = os.environ.get("CODEX_TEAM_STATE")
        os.environ["CODEX_TEAM_STATE"] = self.env["CODEX_TEAM_STATE"]
        self.addCleanup(self.restore_env)
        git(self.repo, "init", "-b", "main")
        (self.repo / "README.md").write_text("# Test project\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "fixture")
        self.base = head(self.repo)

    def restore_env(self):
        if self.previous is None:
            os.environ.pop("CODEX_TEAM_STATE", None)
        else:
            os.environ["CODEX_TEAM_STATE"] = self.previous

    def cli(self, *args, expected=0):
        completed = subprocess.run(
            [str(ROOT / "team"), "-C", str(self.repo), "--codex", str(FAKE), *args],
            env=self.env, cwd=self.repo, capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(completed.returncode, expected, completed.stdout + completed.stderr)
        return completed.stdout

    def start(self, *args, expected=0):
        output = self.cli("run", "--non-interactive", *args, expected=expected)
        return output.splitlines()[0].split()[1]

    def state(self, run_id):
        return State(state_root(self.repo), run_id)

    def config(self, run_config):
        config = self.repo / ".codex-team"
        config.mkdir(exist_ok=True)
        (config / "team.toml").write_text("[run]\n" + run_config)

    def test_wait_resume_parallel_review_and_apply(self):
        run_id = self.start("--streams", "backend,ml", "question and revision", expected=20)
        with self.state(run_id) as state:
            director = state.get("thread/director")
            self.assertEqual(state.get("status"), "waiting")
            self.assertEqual(len(state.get("pending")), 1)
        self.cli("answer", run_id, "upper", "--non-interactive")
        with self.state(run_id) as state:
            events = state.events()
            workers = [e for e in events if e["kind"] == "turn_start" and e["actor"] in {"backend/fixture", "ml/fixture"}]
            self.assertEqual({e["data"]["model"] for e in workers[:2]}, {"gpt-6.1-terra"})
            first_end = next(e for e in events if e["kind"] == "turn_end" and e["actor"] in {"backend/fixture", "ml/fixture"})
            self.assertLess(workers[1]["seq"], first_end["seq"])
            self.assertTrue(any(e["kind"] == "revision_requested" for e in events))
            self.assertEqual(state.inbox("lead/backend")[0]["sender"], "ml/fixture")
            self.assertEqual(state.get("thread/director"), director)
            self.assertEqual(state.get("active_streams"), ["backend", "ml"])
            self.assertEqual(state.get("status"), "complete")
            self.assertTrue(Path(state.get("report")).is_file())
            target = state.get("head")
            self.assertGreater(state.totals()["totalTokens"], 0)
        self.assertEqual(head(self.repo), self.base)
        self.assertFalse((self.repo / "label.txt").exists())
        (self.repo / "README.md").write_text("dirty\n")
        self.cli("apply", run_id, expected=1)
        git(self.repo, "checkout", "--", "README.md")
        self.cli("apply", run_id)
        self.assertEqual(head(self.repo), target)
        self.assertEqual((self.repo / "label.txt").read_text(), "FIXTURE\n")
        self.assertEqual((self.repo / "score.txt").read_text(), "FIXTURE\n")
        self.assertTrue(json.loads(self.cli("trace", run_id, "--format", "chrome"))["traceEvents"])

    def test_reconciles_parallel_write_conflict(self):
        (self.repo / "shared.txt").write_text("base\n")
        git(self.repo, "add", "shared.txt")
        git(self.repo, "commit", "-m", "shared fixture")
        run_id = self.start("--streams", "backend,ml", "conflict")
        with self.state(run_id) as state:
            lines = git_text(self.repo, "show", state.get("head") + ":shared.txt").splitlines()
            self.assertEqual(lines[0], "base")
            self.assertCountEqual(lines[1:], ["backend", "ml"])
            self.assertTrue(any(e["kind"] == "merge_conflict" for e in state.events()))

    def test_council_and_plan_write_nothing(self):
        run_id = self.start("--streams", "backend,ml", "--council", "always", "--plan", "consult")
        with self.state(run_id) as state:
            self.assertEqual(state.get("head"), self.base)
            self.assertTrue(state.get("decisions")["decisions"])
            self.assertTrue(state.step("lead/backend/revised@0"))
            self.assertEqual(state.get("active_streams"), ["backend", "ml"])
        self.cli("run", "--profile", "engineering", "--streams", "design", "excluded", expected=1)

    def test_design_feedback_keeps_run(self):
        run_id = self.start("--streams", "design", "--review-design", "inspect mockup", expected=20)
        with self.state(run_id) as state:
            artifact = Path(state.get("artifacts")[0]["path"])
            self.assertTrue(artifact.is_file())
        self.cli("answer", run_id, "Use a larger heading", "--non-interactive", expected=20)
        self.assertEqual(artifact.read_text(), "Use a larger heading\n")
        self.cli("answer", run_id, "approve", "--non-interactive")
        with self.state(run_id) as state:
            self.assertEqual(state.get("status"), "complete")

    def test_check_repairs_then_releases_once(self):
        self.config(
            'checks = [["python3","-c","from pathlib import Path; assert Path(\'label.txt\').read_text().strip() == \'verified\'"]]\n'
            'release = [["python3","-c","print(\'release-fixture\')"]]\n'
        )
        run_id = self.start("--streams", "backend", "--release", "verify delivery")
        self.cli("resume", run_id, "--non-interactive")
        with self.state(run_id) as state:
            self.assertEqual(state.get("checks/0/1")["exit"], 1)
            self.assertEqual(state.get("checks/1/1")["exit"], 0)
            self.assertEqual(state.get("release/0/1")["tail"].strip(), "release-fixture")
            commands = [event for event in state.events() if event["kind"] == "command_start" and event["actor"] == "release"]
            self.assertEqual(len(commands), 1)

    def test_max_quality_replays_frozen_probes_after_scoped_repair(self):
        (self.repo / "label.txt").write_text("old value\n", encoding="utf-8")
        git(self.repo, "add", "label.txt")
        git(self.repo, "commit", "-m", "old behavior")
        base = head(self.repo)
        run_id = self.start("--quality", "max", "--streams", "backend,ml", "qa-regression")
        with self.state(run_id) as state:
            self.assertEqual(state.get("status"), "complete")
            rejected, = state.get("rejected_candidates")
            final = state.get("head")
            self.assertNotEqual(rejected, final)
            self.assertEqual(git_text(self.repo, "show", f"{rejected}:label.txt"), "accepted-but-wrong")
            self.assertEqual(git_text(self.repo, "show", f"{final}:label.txt"), "verified")
            self.assertEqual(git_text(self.repo, "diff", "--name-only", rejected, final), "label.txt")
            frozen = state.get("qa_frozen")
            proof = state.get("verification")
            self.assertEqual(proof["head"], final)
            self.assertEqual(proof["digest"], frozen["digest"])
            self.assertEqual(proof["audit"]["verdict"], "pass")
            report = json.loads(Path(proof["report"]).read_text(encoding="utf-8"))
            self.assertEqual(report["head"], final)
            self.assertEqual(report["frozen_plan"]["digest"], frozen["digest"])
            self.assertTrue((state.path / "verification" / (rejected + ".json")).is_file())
            self.assertEqual(state.get("done/backend/fixture")["review"]["verdict"], "pass")
            self.assertCountEqual([lane["lane"] for lane in frozen["lanes"]], ["behavior", "adversarial", "integration"])
            behavior = next(lane for lane in frozen["lanes"] if lane["lane"] == "behavior")
            receipt = behavior["baseline"][0]["receipt"]
            self.assertEqual(receipt["head"], base)
            self.assertEqual(receipt["exit"], 1)
            self.assertTrue(receipt["regression_marker"])
            for lane in proof["lanes"]:
                for check in lane["checks"]:
                    self.assertEqual(check["verdict"], "pass")
                    self.assertEqual(check["receipt"]["head"], final)
            events = state.events()
            self.assertEqual([event["actor"] for event in events if event["kind"] == "qa_plan_revision"],
                             ["qa/behavior"])
            starts = [event["data"] for event in events if event["kind"] == "qa_probe_start"
                      and event["data"]["phase"] == "candidate"]
            first_checks = [event["check"] for event in starts if event["head"] == rejected]
            self.assertEqual(len(first_checks), 3)
            self.assertCountEqual(first_checks, [event["check"] for event in starts if event["head"] == final])
            self.assertEqual([event["data"]["targets"] for event in events if event["kind"] == "repair_dispatched"],
                             [["backend/fixture"]])
            self.assertEqual([event["data"]["head"] for event in events if event["kind"] == "qa_audit"], [final])
            self.assertTrue(list((state.path / "scratch" / "candidate" / final).rglob("qa-scratch-proof")))
        self.assertEqual(head(self.repo), base)
        self.assertEqual((self.repo / "label.txt").read_text(encoding="utf-8"), "old value\n")
        self.assertFalse((self.repo / "score.txt").exists())

    def test_max_quality_rejects_probe_that_modifies_its_checkout(self):
        run_id = self.start("--quality", "max", "--streams", "backend", "--max-revisions", "0",
                            "qa-mutating", expected=1)
        with self.state(run_id) as state:
            self.assertEqual(state.get("status"), "failed")
            proof = state.get("verification")
            adversarial = next(lane for lane in proof["lanes"] if lane["lane"] == "adversarial")
            receipt = adversarial["checks"][0]["receipt"]
            self.assertEqual(receipt["kind"], "modified_snapshot")
            self.assertEqual(receipt["head"], proof["head"])
            self.assertIsNone(proof["audit"])
            self.assertEqual(git_text(self.repo, "show", proof["head"] + ":README.md"), "# Test project")
        self.assertEqual((self.repo / "README.md").read_text(encoding="utf-8"), "# Test project\n")

    def test_installs_idempotently_and_preserves_config(self):
        first = self.cli("install", str(self.repo)).strip()
        config = self.repo / ".codex-team" / "team.toml"
        config.write_text("[run]\nprofile = 'engineering'\n")
        self.assertEqual(self.cli("install", str(self.repo)).strip(), first)
        self.assertIn("engineering", config.read_text())
        output = subprocess.check_output([first, "--version"], text=True)
        self.assertEqual(output.strip(), VERSION)

    def test_upgrade_replaces_managed_runtime_and_preserves_project_files(self):
        launcher = Path(self.cli("install", str(self.repo)).strip())
        installed = launcher.parent / "codex_team" / "__init__.py"
        installed.write_text('VERSION = "old-fixture"\n', encoding="utf-8")
        config = launcher.parent.parent / "team.toml"
        settings = '[run]\nquality = "max"\n'
        config.write_text(settings, encoding="utf-8")
        skill = self.repo / ".agents" / "skills" / "product-team" / "SKILL.md"
        skill.write_text("Project-specific skill\n", encoding="utf-8")
        self.assertEqual(self.cli("install", str(self.repo), "--upgrade").strip(), str(launcher))
        self.assertEqual(subprocess.check_output([launcher, "--version"], text=True).strip(), VERSION)
        self.assertEqual(config.read_text(encoding="utf-8"), settings)
        self.assertEqual(skill.read_text(encoding="utf-8"), "Project-specific skill\n")

    def test_install_creates_project_guide_and_keeps_existing_override(self):
        target = self.root / "new project"
        target.mkdir()
        (target / "README.md").write_text("# Fixture project\n", encoding="utf-8")
        self.cli("install", str(target))
        guide = target / "AGENTS.md"
        text = guide.read_text(encoding="utf-8")
        self.assertIn("# Project guide for new project", text)
        self.assertIn("`README.md`", text)
        authored = b"# Maintainer guide\r\n\r\nUse project conventions.\r\n"
        guide.write_bytes(authored)
        self.cli("install", str(target))
        self.assertEqual(guide.read_bytes(), authored)
        separate = self.root / "override only"
        separate.mkdir()
        (separate / "AGENTS.override.md").write_bytes(authored)
        self.cli("install", str(separate))
        self.assertFalse((separate / "AGENTS.md").exists())
        self.assertEqual((separate / "AGENTS.override.md").read_bytes(), authored)

    def test_sync_guide_only_updates_managed_block(self):
        path = self.repo / "AGENTS.md"
        before = "# Repository purpose\r\n\r\nBuild our fixtures.\r\n\r\n".encode("utf-8")
        after = "\r\n## Owner rules\r\nKeep café examples.\r\n".encode("utf-8")
        path.write_bytes(before + b"<!-- codex-team:begin -->\r\nold\r\n<!-- codex-team:end -->\r\n" + after)
        self.config('profile = "engineering"\nquality = "max"\nchecks = [["python3", "-B", "check.py"]]\n')
        result = json.loads(self.cli("guide", "--sync", "--json"))
        updated = path.read_bytes()
        self.assertTrue(updated.startswith(before))
        self.assertTrue(updated.endswith(after))
        self.assertIn(b"check.py", updated)
        self.assertIn(b"Quality mode `max`", updated)
        self.assertNotIn(b"\nold\r", updated)
        self.assertEqual(json.loads(self.cli("guide", "--sync", "--json")), result)
        self.assertEqual(path.read_bytes(), updated)

    def test_pins_live_root_and_scoped_base_guides_across_resume(self):
        root = self.repo / "AGENTS.md"
        root.write_text("STALE-COMMITTED-ROOT\n", encoding="utf-8")
        src = self.repo / "src"
        src.mkdir()
        (src / "AGENTS.md").write_text("NESTED-FALLBACK\n", encoding="utf-8")
        scoped = src / "AGENTS.override.md"
        scoped.write_text("PINNED-NESTED\n", encoding="utf-8")
        other = self.repo / "other"
        other.mkdir()
        (other / "AGENTS.md").write_text("UNRELATED-SCOPE\n", encoding="utf-8")
        git(self.repo, "add", "AGENTS.md", "src", "other")
        git(self.repo, "commit", "-m", "guide fixture")
        live = self.repo / "AGENTS.override.md"
        live.write_text("PINNED-ROOT\n", encoding="utf-8")
        scoped.write_text("UNCOMMITTED-NESTED\n", encoding="utf-8")
        run_id = self.start("--streams", "backend", "question project guide", expected=20)
        snapshot = json.loads(self.cli("guide", "--run", run_id, "--json"))
        self.assertEqual(snapshot["path"], "AGENTS.override.md")
        self.assertEqual(snapshot["text"], "PINNED-ROOT\n")
        live.write_text("ROOT-EDITED-WHILE-WAITING\n", encoding="utf-8")
        self.cli("answer", run_id, "upper", "--non-interactive")
        with self.state(run_id) as state:
            events = [event for event in state.events() if event["kind"] == "thread"]
            for event in events:
                actor = event["actor"]
                thread = event["data"]["thread"]
                instructions = (self.root / "threads" / f"{thread}.instructions").read_text(encoding="utf-8")
                self.assertIn("PINNED-ROOT", instructions)
                self.assertNotIn("ROOT-EDITED-WHILE-WAITING", instructions)
                self.assertNotIn("UNRELATED-SCOPE", instructions)
                self.assertNotIn("STALE-COMMITTED-ROOT", instructions)
                self.assertNotIn("UNCOMMITTED-NESTED", instructions)
                self.assertNotIn("NESTED-FALLBACK", instructions)
                if actor == "backend/fixture" or actor.startswith("review/backend/fixture/"):
                    self.assertIn("PINNED-NESTED", instructions)
                    self.assertEqual([guide["path"] for guide in event["data"]["guides"]],
                                     ["AGENTS.override.md", "src/AGENTS.override.md"])
                else:
                    self.assertNotIn("PINNED-NESTED", instructions)
            self.assertEqual(state.get("status"), "complete")
        self.assertEqual(json.loads(self.cli("guide", "--run", run_id, "--json")), snapshot)
        self.assertEqual(json.loads(self.cli("guide", "--json"))["text"], "ROOT-EDITED-WHILE-WAITING\n")

    def test_failed_release_never_advances_on_resume(self):
        self.config('release = [["python3","-c","raise SystemExit(17)"],["python3","-c","print(2)"]]\n')
        run_id = self.start("--streams", "backend", "--release", "failed release", expected=1)
        self.cli("resume", run_id, "--non-interactive", expected=1)
        with self.state(run_id) as state:
            self.assertEqual(state.get("release/0/1")["exit"], 17)
            self.assertIsNone(state.get("release/0/2"))
            self.assertEqual(sum(e["kind"] == "command_start" and e["actor"] == "release" for e in state.events()), 1)

    def test_limits_resume_without_replanning(self):
        run_id = self.start("--streams", "backend", "--max-turns", "1", "plan budget", expected=1)
        with self.state(run_id) as state:
            self.assertEqual(state.get("turn_count"), 1)
            self.assertTrue(state.step("route@0"))
        self.cli("resume", run_id, "--max-turns", "8", "--non-interactive")
        with self.state(run_id) as state:
            self.assertEqual(state.get("status"), "complete")
            self.assertEqual(sum(e["kind"] == "turn_start" and e["data"]["step"] == "route@0"
                                 for e in state.events()), 1)

    def test_recovers_persisted_turn_after_transport_loss(self):
        run_id = self.start("--streams", "backend", "disconnect")
        with self.state(run_id) as state:
            events = state.events()
            self.assertTrue(any(e["kind"] == "transport_retry" for e in events))
            self.assertTrue(any(e["kind"] == "turn_recovered" and e["data"]["step"] == "route@0" for e in events))
            self.assertEqual(sum(e["kind"] == "turn_start" and e["data"]["step"] == "route@0" for e in events), 1)

    def test_trace_content_is_opt_in_and_export_requires_details(self):
        run_id = self.start("--streams", "backend", "--trace-content", "inspect traces")
        default = self.cli("trace", run_id)
        self.assertIn("commandExecution", default)
        self.assertNotIn("bounded trace fixture", default)
        self.assertIn("bounded trace fixture", self.cli("trace", run_id, "--details"))

    def test_rejects_out_of_scope_and_invalid_dependencies(self):
        (self.repo / "elsewhere").write_text("wrong path")
        with self.assertRaises(TeamError):
            scoped_changes(self.repo, ["owned"], self.base)
        for value in ("../outside", "/etc", ".", ".git/config"):
            with self.assertRaises(TeamError):
                validate_path(value)
        with self.assertRaisesRegex(TeamError, "Cyclic"):
            assert_acyclic({"a": ["b"], "b": ["a"]})
        with self.assertRaisesRegex(TeamError, "Unknown"):
            assert_acyclic({"a": ["missing"]})

    def test_reviewed_commit_survives_later_worker_edits(self):
        with State(state_root(self.repo), new_id(), create=True) as state:
            state.set("base", self.base)
            trees = Worktrees(self.repo, state)
            trees.start()
            worker = trees.worker("backend/fixture", self.base, "main")
            (worker / "answer.txt").write_text("reviewed\n", encoding="utf-8")
            sealed = trees.seal(worker, ["answer.txt"], self.base, "candidate")
            review = trees.snapshot(sealed)
            (worker / "answer.txt").write_text("changed after review\n", encoding="utf-8")
            self.assertEqual((review / "answer.txt").read_text(encoding="utf-8"), "reviewed\n")
            self.assertTrue(trees.integrate(sealed))
            self.assertEqual((trees.integration / "answer.txt").read_text(encoding="utf-8"), "reviewed\n")
            self.assertEqual(head(self.repo), self.base)

    def test_uses_catalog_fallback(self):
        entry = {"model": "gpt-5.6-sol", "isDefault": True, "defaultReasoningEffort": "low",
                 "supportedReasoningEfforts": [{"reasoningEffort": "low"}]}
        routes = model_routes(load_settings(self.repo), [entry])
        self.assertEqual(routes["code"], {"model": "gpt-5.6-sol", "effort": "low"})


if __name__ == "__main__":
    unittest.main()
