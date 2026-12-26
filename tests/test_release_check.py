from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
import unittest

from codex_team import TeamError
from codex_team.git import git, git_text, head
from codex_team.release_check import compare


TEAM = Path(__file__).resolve().parents[1] / "team"


def digest(value):
    return sha256(value.encode()).hexdigest()


def trial(name, checks=(True, True)):
    return {"run_id": name, "artifact_sha256": digest(name), "status": "completed", "seconds": 2.5,
            "model": "fixed", "effort": "high", "checks": dict(zip(("main", "edge"), checks)),
            "usage": {"input_tokens": 10, "cached_input_tokens": 4, "output_tokens": 3}, "cost_usd": 0.125}


def task(name):
    return {"id": name, "task_sha256": digest(name), "grader_sha256": digest("shared-grader"),
            "baseline": [trial(name + "-old")], "candidate": [trial(name + "-new")]}


class ReleaseCheckTest(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.path = root / "evidence.json"
        self.repo = root / "project"
        self.repo.mkdir()
        git(self.repo, "init", "-b", "main")
        git(self.repo, "commit", "--allow-empty", "-m", "baseline")
        git(self.repo, "tag", "-a", "v0.14.0", "-m", "previous release")
        baseline = head(self.repo)
        git(self.repo, "commit", "--allow-empty", "-m", "candidate")
        self.revisions = {"baseline": baseline, "candidate": head(self.repo)}
        self.evidence = {**self.revisions, "protocol_sha256": digest("frozen plan"),
                         "development": [task("dev")], "held_out": [task("final")]}

    def invoke(self, *, code=0, baseline="v0.14.0", candidate="HEAD", error=None, path=None, raw=None, package=False):
        self.path.write_text(json.dumps(self.evidence) if raw is None else raw)
        before = git_text(self.repo, "show-ref")
        launcher = self.repo / "team" if (self.repo / "team").exists() else TEAM
        result = subprocess.run([launcher, "release-check", "--baseline", baseline, "--candidate", candidate,
                                 "--evidence", path or self.path, *(["--package"] if package else [])],
                                cwd=self.repo, capture_output=True,
                                text=True, timeout=15)
        self.assertEqual(git_text(self.repo, "show-ref"), before)
        self.assertEqual(result.returncode, 1 if error else code, result.stderr + result.stdout)
        if error:
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(result.stdout, "")
        else:
            return json.loads(result.stdout)

    def source_checkout(self, version="0.15.0"):
        shutil.copy2(TEAM, self.repo / "team")
        shutil.copy2(TEAM.parent / ".gitignore", self.repo / ".gitignore")
        shutil.copytree(TEAM.parent / "codex_team", self.repo / "codex_team",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        init = self.repo / "codex_team/__init__.py"
        init.write_text(re.sub(r'^VERSION = .*', f'VERSION = "{version}"', init.read_text(), flags=re.MULTILINE))
        (self.repo / ".gitattributes").write_text("team export-ignore\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-m", "source")
        self.evidence["candidate"] = head(self.repo)
        checkout = self.path.parent / "checkout"
        git(self.repo, "worktree", "add", "--detach", str(checkout), "HEAD")
        self.repo = checkout

    def test_package_from_exact_candidate_without_ignored_files_or_overwrite(self):
        self.source_checkout()
        git(self.repo, "tag", "v0.9.9", "HEAD~")
        git(self.repo, "tag", "v0.99.0-rc1", "HEAD~")
        (self.repo / "codex_team/local.pyc").write_bytes(b"ignored")
        output = self.repo / "dist/codex-team-0.15.0.tar.gz"
        self.assertNotIn("package", self.invoke())
        self.assertFalse(output.exists())
        report = self.invoke(package=True)
        checksum = sha256(output.read_bytes()).hexdigest()
        self.assertEqual(report["package"], {"path": str(output), "sha256": checksum, "previous_tag": "v0.14.0"})
        with tarfile.open(output) as archive:
            prefix = "codex-team-0.15.0/"
            tracked = git_text(self.repo, "ls-files").splitlines()
            self.assertCountEqual(archive.getnames(), [prefix + path for path in tracked])
            self.assertEqual(archive.getmember(prefix + "team").mode, 0o755)
            for name in tracked:
                self.assertEqual(archive.extractfile(prefix + name).read(), (self.repo / name).read_bytes())
        output.write_bytes(b"existing archive")
        self.invoke(package=True, error="already exists")
        self.assertEqual(output.read_bytes(), b"existing archive")

    def test_package_requires_pass_source_clean_head_and_latest_reachable_tag(self):
        self.invoke(package=True, error="source checkout")
        self.source_checkout()
        checks = self.evidence["held_out"][0]["candidate"][0]["checks"]
        checks["edge"] = False
        self.assertFalse(self.invoke(package=True, code=1)["passed"])
        checks["edge"] = True
        self.evidence["candidate"] = self.revisions["candidate"]
        self.invoke(package=True, candidate="HEAD~", error="exact candidate HEAD")
        self.evidence["candidate"] = head(self.repo)
        dirty = self.repo / "manual"
        dirty.write_text("local")
        self.invoke(package=True, error="clean checkout")
        dirty.unlink()
        git(self.repo, "tag", "v0.14.1", "HEAD~")
        self.invoke(package=True, error="latest reachable release tag v0.14.1")
        self.evidence["baseline"] = self.revisions["candidate"]
        git(self.repo, "tag", "v0.15.0", "HEAD")
        self.invoke(package=True, baseline="v0.14.1", error="existing tag v0.15.0")
        self.assertFalse((self.repo / "dist").exists())

    def test_package_requires_version_bump_and_rejects_redirected_output(self):
        self.source_checkout(version="0.13.9")
        self.invoke(package=True, error="VERSION must be higher")
        git(self.repo, "tag", "-d", "v0.14.0")
        self.invoke(package=True, baseline="HEAD~~", error="reachable local")
        git(self.repo, "tag", "v0.13.8", "HEAD~~")
        (self.repo / "dist").symlink_to(self.path.parent)
        self.invoke(package=True, baseline="v0.13.8", error="symlink")
        self.assertFalse((self.path.parent / "codex-team-0.13.9.tar.gz").exists())

    def test_replacements_cannot_change_release_tag_or_archived_blob(self):
        self.source_checkout()
        git(self.repo, "tag", "-a", "v0.14.1", "-m", "latest release", "HEAD~")
        git(self.repo, "replace", "refs/tags/v0.14.1", "refs/tags/v0.14.0")
        self.invoke(package=True, error="latest reachable release tag v0.14.1")
        self.invoke(package=True, baseline="v0.14.1", error="baseline must match the full commit ID")
        self.assertFalse((self.repo / "dist").exists())

        self.evidence["baseline"] = self.revisions["candidate"]
        git(self.repo, "replace", "HEAD:team", "HEAD:.gitattributes")
        report = self.invoke(package=True, baseline="v0.14.1")
        self.assertEqual(report["package"]["previous_tag"], "v0.14.1")
        with tarfile.open(report["package"]["path"]) as archive:
            self.assertEqual(archive.extractfile("codex-team-0.15.0/team").read(), TEAM.read_bytes())

    def test_replacement_cannot_make_unrelated_baseline_an_ancestor(self):
        unrelated = git_text(self.repo, "commit-tree", "HEAD^{tree}", "-m", "unrelated")
        git(self.repo, "replace", "--graft", "HEAD", unrelated)
        self.evidence["baseline"] = unrelated
        self.invoke(baseline=unrelated, error="distinct ancestor")

    def test_quality_tie_and_repeated_pairs_include_unsolved_cost(self):
        dev = self.evidence["development"][0]
        dev["baseline"].append(trial("old-failed", (False, True)))
        dev["candidate"].insert(0, trial("new-failed", (False, True)))
        report = self.invoke()
        self.assertTrue(report["passed"])
        self.assertEqual(report["regressions"], [])
        self.assertEqual(report["baseline"], self.revisions["baseline"])
        self.assertEqual(report["candidate"], self.revisions["candidate"])
        self.assertEqual(report["evidence_sha256"], sha256(self.path.read_bytes()).hexdigest())
        split = report["development"]
        self.assertEqual((split["tasks"], split["pairs"]), (1, 2))
        self.assertEqual(split["baseline"], split["candidate"])
        self.assertEqual(split["candidate"]["per_solved"], {
            "seconds": 5, "input_tokens": 20, "cached_input_tokens": 8, "uncached_input_tokens": 12,
            "output_tokens": 6, "total_tokens": 26, "cost_usd": 0.25})
        self.assertEqual(split["results"][0]["candidate"], {"passed_checks": 3, "solved": 1})
        self.assertEqual(split["results"][0]["regressed_checks"], [])
        pairs = split["results"][0]["pairs"]
        self.assertFalse(pairs[0]["candidate"]["solved"])
        self.assertEqual(pairs[1]["candidate"]["run_id"], "dev-new")
        self.assertEqual(git_text(self.repo, "status", "--porcelain"), "")

    def test_missing_measurements_are_unknown_and_no_solves_means_no_ratio(self):
        dev = self.evidence["development"][0]
        dev["baseline"].append(trial("old-2"))
        dev["candidate"].append(trial("new-2"))
        del dev["baseline"][0]["cost_usd"]
        dev["candidate"][1].update(usage=None, cost_usd=0)
        final = self.evidence["held_out"][0]
        for side in ("baseline", "candidate"):
            final[side][0].update(checks={"only": False}, cost_usd=None)
            del final[side][0]["usage"]
        report = self.invoke()
        old, new = report["development"]["baseline"], report["development"]["candidate"]
        self.assertEqual((old["usage_runs"], old["cost_runs"], old["total_tokens"], old["cost_usd"]), (2, 1, 26, None))
        self.assertEqual((new["usage_runs"], new["cost_runs"], new["total_tokens"], new["cost_usd"]), (1, 2, None, 0.125))
        self.assertIsNone(new["per_solved"]["input_tokens"])
        self.assertEqual(new["per_solved"]["seconds"], 2.5)
        self.assertEqual(set(report["held_out"]["candidate"]["per_solved"].values()), {None})

    def test_other_gains_cannot_hide_a_loss_of_passed_checks_or_fully_solved_runs(self):
        self.evidence["development"].append(task("gain"))
        dev, gain = self.evidence["development"]
        dev["baseline"][0]["checks"]["edge"] = False
        dev["candidate"][0]["checks"] = {"main": False, "edge": False}
        gain["baseline"][0]["checks"] = {"main": False, "edge": False}
        final = self.evidence["held_out"][0]
        final["baseline"].append(trial("old-2", (False, False)))
        final["candidate"] = [trial("new-1", (True, False)), trial("new-2", (False, True))]
        report = self.invoke(code=1)
        self.assertFalse(report["passed"])
        self.assertEqual(report["regressions"], ["dev", "final"])
        split = report["development"]
        self.assertGreater(split["candidate"]["passed_checks"], split["baseline"]["passed_checks"])
        self.assertEqual(report["held_out"]["candidate"]["solved"], 0)
        self.assertEqual(report["held_out"]["results"][0]["regressed_checks"], [])

    def test_gain_on_another_check_cannot_offset_a_lost_pass(self):
        dev = self.evidence["development"][0]
        for side in ("baseline", "candidate"):
            dev[side].extend((trial(side + "-both"), trial(side + "-neither")))
            dev[side][0]["checks"] = {"preserves_user_data": side == "baseline", "handles_timeout": side == "candidate"}
            dev[side][1]["checks"] = {"preserves_user_data": True, "handles_timeout": True}
            dev[side][2]["checks"] = {"preserves_user_data": False, "handles_timeout": False}
        report = self.invoke(code=1)
        self.assertEqual(report["regressions"], ["dev"])
        result = report["development"]["results"][0]
        self.assertEqual(result["baseline"], result["candidate"])
        self.assertEqual(result["regressed_checks"], ["preserves_user_data"])

    def test_distinct_ancestor_and_full_commit_binding(self):
        self.invoke(error="distinct ancestor", candidate="HEAD~")
        self.invoke(error="distinct ancestor", baseline="HEAD", candidate="HEAD~")
        for side in self.revisions:
            with self.subTest(side=side):
                self.evidence[side] = self.revisions[side][:12]
                self.invoke(error=f"{side} must match the full commit ID")
                self.evidence[side] = self.revisions[side]

    def test_external_json_and_duplicate_fields(self):
        self.invoke(error="absolute path", path="../evidence.json")
        inside = self.repo / "tracked.json"
        inside.write_text(json.dumps(self.evidence))
        alias = self.path.with_name("alias.json")
        alias.symlink_to(inside)
        self.invoke(error="outside the repository", path=alias)
        self.invoke(error="Invalid release evidence", raw="{")
        self.invoke(error="Invalid release evidence", raw="[" * 2000)
        self.invoke(error="exceeds 4 MiB", raw=json.dumps(self.evidence) + " " * 4_194_304)
        raw = json.dumps(self.evidence).replace('"edge": true', '"edge": false, "edge": true')
        self.invoke(error="Duplicate JSON field", raw=raw)
        self.evidence["held_out"][0]["baseline"][0]["status"] = "timeout"
        self.invoke(error="must have status completed")

    def test_reuse_within_or_across_splits(self):
        dev = self.evidence["development"][0]
        for field in ("id", "task_sha256", "run_id", "artifact_sha256"):
            with self.subTest(field=field):
                evidence = deepcopy(self.evidence)
                final = evidence["held_out"][0]
                if field in dev:
                    final[field] = dev[field]
                else:
                    final["baseline"][0][field] = dev["candidate"][0][field]
                with self.assertRaisesRegex(TeamError, f"Reused {field}"):
                    compare(evidence, self.revisions)
        dev["candidate"][0]["run_id"] = dev["baseline"][0]["run_id"]
        with self.assertRaisesRegex(TeamError, "Reused run_id"):
            compare(self.evidence, self.revisions)

    def test_missing_mismatched_and_invalid_observations(self):
        for split in ("development", "held_out"):
            with self.assertRaisesRegex(TeamError, split):
                compare({**self.evidence, split: []}, self.revisions)
        dev = self.evidence["development"][0]
        for obj, key, values in [
            (self.evidence, "protocol_sha256", ["bad", None]),
            (dev, "grader_sha256", ["", "z" * 64]),
            (dev, "candidate", [[], [trial("1"), trial("2")]]),
            (dev["candidate"][0], "checks", [{}, {"main": True}, {"main": True, "edge": 1}]),
            (dev["candidate"][0], "model", ["", "different"]),
            (dev["baseline"][0], "effort", ["low", None]),
            (dev["baseline"][0], "status", ["infrastructure_error", "invalid"]),
            (dev["baseline"][0], "seconds", [0, -1, True, float("inf"), float("nan")]),
            (dev["baseline"][0], "cost_usd", [False, -1, float("nan")]),
            (dev["candidate"][0], "usage", [{}, {"input_tokens": 5}]),
            (dev["candidate"][0]["usage"], "cached_input_tokens", [-1, 11, 1.5, True]),
        ]:
            original = obj[key]
            for value in values:
                with self.subTest(key=key, value=value), self.assertRaises(TeamError):
                    obj[key] = value
                    compare(self.evidence, self.revisions)
            obj[key] = original
