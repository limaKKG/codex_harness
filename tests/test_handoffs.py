from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from codex_team import TeamError
from codex_team.git import git, head
from codex_team.handoffs import (
    MAX_ARTIFACT_BYTES, MAX_ARTIFACTS, MAX_CONCLUSION, MAX_PATH_BYTES,
    collect_artifacts, dependency_handoffs,
)


class HandoffsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name).resolve()
        git(self.repo, "init", "-b", "main")
        (self.repo / "docs").mkdir()
        (self.repo / "docs/input.bin").write_bytes(b"\x00\xffprivate contents\n")
        (self.repo / "script").write_bytes(b"")
        (self.repo / "script").chmod(0o755)
        (self.repo / "link").symlink_to("docs/input.bin")
        (self.repo / "alias").symlink_to("docs", target_is_directory=True)
        self.candidate = self.commit()

    def commit(self):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "fixture")
        return head(self.repo)

    def producer(self, *paths):
        return {"status": "integrated", "integrated_head": head(self.repo),
                "submission": {"candidate_commit": self.candidate, "summary": " Ready.\n\nCheck inputs. ",
                               "artifacts": collect_artifacts(self.repo, self.candidate, paths)}}

    def test_artifacts_read_immutable_blobs_in_requested_order(self):
        (self.repo / "docs/input.bin").write_bytes(b"changed")
        newer = self.commit()
        git(self.repo, "replace", self.candidate, newer)
        (self.repo / "script").unlink()
        artifacts = collect_artifacts(self.repo, self.candidate, ["script", "docs/input.bin"])
        contents = b"\x00\xffprivate contents\n"
        self.assertEqual(artifacts, [
            {"path": "script", "mode": "100755", "size": 0, "sha256": sha256(b"").hexdigest()},
            {"path": "docs/input.bin", "mode": "100644", "size": len(contents),
             "sha256": sha256(contents).hexdigest()},
        ])
        self.assertEqual(collect_artifacts(self.repo, self.candidate, []), [])

    def test_reject_unsafe_paths_nonfiles_and_mutable_revisions(self):
        git(self.repo, "update-index", "--add", "--cacheinfo", "160000", self.candidate, "vendor")
        git(self.repo, "commit", "-m", "gitlink")
        revision = head(self.repo)
        (self.repo / "untracked").write_text("only on disk")
        invalid = ["", " ", None, 1, [], ".", "docs", "link", "alias/input.bin", "vendor", "untracked",
                   "/script", "../script", "docs/../script", "./script", "docs//input.bin", ".git/config",
                   ".codex-team/team.toml", "docs\\input.bin", "script\x00", "script\n", "--help",
                   ":(glob)**", ":!script", ":(icase)SCRIPT", "docs/*", "scrip?", "[s]cript",
                   "é" * (MAX_PATH_BYTES // 2 + 1)]
        for path in invalid:
            with self.subTest(path=path), self.assertRaises(TeamError):
                collect_artifacts(self.repo, revision, [path])
        for revision in ["HEAD", "--help", self.candidate[:10], self.candidate + "^"]:
            with self.subTest(revision=revision), self.assertRaises(TeamError):
                collect_artifacts(self.repo, revision, ["script"])

    def test_size_and_count_limits(self):
        names = [f"file {i}" for i in range(MAX_ARTIFACTS + 1)]
        for name in names:
            (self.repo / name).touch()
        (self.repo / names[0]).write_bytes(b"x" * MAX_ARTIFACT_BYTES)
        (self.repo / names[-1]).write_bytes(b"x" * (MAX_ARTIFACT_BYTES + 1))
        revision = self.commit()
        files = collect_artifacts(self.repo, revision, names[:-1])
        self.assertEqual(len(files), MAX_ARTIFACTS)
        self.assertEqual(files[0]["size"], MAX_ARTIFACT_BYTES)
        with self.assertRaisesRegex(TeamError, "exceeds"):
            collect_artifacts(self.repo, revision, [names[-1]])
        with self.assertRaisesRegex(TeamError, "at most"):
            collect_artifacts(self.repo, revision, names)
        with self.assertRaisesRegex(TeamError, "Duplicate"):
            collect_artifacts(self.repo, revision, ["script", "script"])

    def test_only_direct_integrated_results_and_no_legacy_artifacts(self):
        (self.repo / "unrelated").write_text("later change")
        integrated = self.commit()
        legacy = self.producer()
        del legacy["submission"]["artifacts"]
        legacy["submission"]["summary"] = "x" * 10000
        tasks = {"other": self.producer("script"), "legacy": legacy,
                 "source": {**self.producer("docs/input.bin"), "depends_on": ["other"]},
                 "waiting": {"status": "reviewed"}}
        tasks["source"]["submission"]["artifacts"][0]["unrelated"] = "private contents"
        before = deepcopy(tasks)
        result = dependency_handoffs(self.repo, integrated, tasks, ["source", "legacy"])
        self.assertEqual([item["producer"] for item in result], ["source", "legacy"])
        self.assertEqual(result[0]["candidate_commit"], self.candidate)
        self.assertEqual(result[0]["integrated_head"], integrated)
        self.assertEqual(result[0]["conclusion"], "Ready. Check inputs.")
        self.assertEqual(result[0]["artifacts"][0]["status"], "current")
        self.assertNotIn("private contents", str(result))
        self.assertEqual(len(result[1]["conclusion"]), MAX_CONCLUSION)
        self.assertEqual(result[1]["artifacts"], [])
        self.assertEqual(tasks, before)
        self.assertEqual(dependency_handoffs(self.repo, integrated, tasks, []), [])
        with self.assertRaisesRegex(TeamError, "integrated"):
            dependency_handoffs(self.repo, integrated, tasks, ["waiting"])

    def test_changed_and_missing_versus_pinned_claim_base(self):
        tasks = {"source": self.producer("docs/input.bin", "script")}
        (self.repo / "docs/input.bin").write_bytes(b"\x00\xffPRIVATE CONTENTS\n")
        (self.repo / "script").unlink()
        changed = self.commit()
        artifacts = dependency_handoffs(self.repo, changed, tasks, ["source"])[0]["artifacts"]
        self.assertEqual([item["status"] for item in artifacts], ["changed", "missing"])
        self.assertEqual(artifacts[0]["sha256"], tasks["source"]["submission"]["artifacts"][0]["sha256"])
        original = dependency_handoffs(self.repo, self.candidate, tasks, ["source"])[0]["artifacts"]
        self.assertEqual([item["status"] for item in original], ["current", "current"])

    def test_mode_symlink_directory_and_oversized_replacements_are_stale(self):
        tasks = {"source": self.producer("docs/input.bin", "script")}
        path = self.repo / "docs/input.bin"
        path.unlink()
        path.symlink_to("../script")
        (self.repo / "script").chmod(0o644)
        first = self.commit()
        path.unlink()
        path.mkdir()
        (path / "nested").touch()
        (self.repo / "script").write_bytes(b"x" * (MAX_ARTIFACT_BYTES + 1))
        second = self.commit()
        for revision in [first, second]:
            artifacts = dependency_handoffs(self.repo, revision, tasks, ["source"])[0]["artifacts"]
            self.assertEqual([item["status"] for item in artifacts], ["changed", "changed"])
