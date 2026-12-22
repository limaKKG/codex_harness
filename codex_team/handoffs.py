"""Small, revision-bound inputs for dependent native tasks."""

from hashlib import sha256
import os
import re

from . import TeamError
from .contracts import validate_path
from .git import git
from .settings import MAX_PARALLEL

MAX_ARTIFACTS = 8
MAX_PATH_BYTES = 512
MAX_ARTIFACT_BYTES = 1024 * 1024
MAX_CONCLUSION = 500


def _entry(repo, revision, path):
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", revision):
        raise TeamError("Artifacts require an immutable Git revision")
    if (not isinstance(path, str) or not path.isprintable() or not path.strip() or path.startswith("-")
            or any(c in path for c in ":*?[]") or len(path.encode("utf-8")) > MAX_PATH_BYTES):
        raise TeamError(f"Expected a literal artifact path of at most {MAX_PATH_BYTES} UTF-8 bytes")
    validate_path(path)
    # Query one exact name. A recursive listing of a directory could be arbitrarily large.
    raw = git(repo, "--no-replace-objects", "--literal-pathspecs", "ls-tree", "--full-tree",
              "-z", "-l", revision, "--", path).stdout
    if not raw:
        return None
    header, name = raw.removesuffix(b"\0").split(b"\t", 1)
    if os.fsdecode(name) != path:
        raise TeamError(f"Unexpected Git entry for artifact: {path}")
    mode, kind, oid, size = header.decode("ascii").split()
    regular = kind == "blob" and mode in {"100644", "100755"}
    return mode, oid, int(size) if regular else None


def _digest(repo, oid):
    return sha256(git(repo, "--no-replace-objects", "cat-file", "blob", oid).stdout).hexdigest()


def collect_artifacts(repo, candidate, paths):
    """Fingerprint explicitly selected regular files in the sealed candidate."""
    if not isinstance(paths, (tuple, list)) or len(paths) > MAX_ARTIFACTS:
        raise TeamError(f"Specify at most {MAX_ARTIFACTS} artifact paths")
    result = []
    seen = set()
    for path in paths:
        entry = _entry(repo, candidate, path)
        if not entry or entry[2] is None:
            raise TeamError(f"Artifact must be a regular file in the submitted revision: {path}")
        if path in seen:
            raise TeamError(f"Duplicate artifact: {path}")
        seen.add(path)
        mode, oid, size = entry
        if size > MAX_ARTIFACT_BYTES:
            raise TeamError(f"Artifact exceeds {MAX_ARTIFACT_BYTES} bytes: {path}")
        result.append({"path": path, "sha256": _digest(repo, oid), "size": size, "mode": mode})
    return result


def _revalidate(repo, base, artifact):
    # Preserve the reviewed digest. Never substitute an unreviewed digest or file contents.
    record = {key: artifact[key] for key in ("path", "sha256", "size", "mode") if key in artifact}
    entry = _entry(repo, base, record.get("path"))
    if not entry:
        return {**record, "status": "missing"}
    mode, oid, size = entry
    matches = (size is not None and size <= MAX_ARTIFACT_BYTES
               and mode == record.get("mode", mode) and size == record.get("size", size)
               and _digest(repo, oid) == record.get("sha256"))
    return {**record, "status": "current" if matches else "changed"}


def dependency_handoffs(repo, base, tasks, dependencies):
    """Keep only direct, integrated submissions, in declared dependency order."""
    if len(dependencies) > MAX_PARALLEL:
        raise TeamError(f"A claim can have at most {MAX_PARALLEL} direct dependencies")
    result = []
    for producer in dependencies:
        task = tasks.get(producer)
        if not task or task["status"] != "integrated":
            raise TeamError(f"Dependency must be integrated before handoff: {producer}")
        submission = task["submission"]
        artifacts = submission.get("artifacts", [])
        if len(artifacts) > MAX_ARTIFACTS:
            raise TeamError(f"Too many artifacts in dependency: {producer}")
        conclusion = " ".join(submission["summary"].split())
        if len(conclusion) > MAX_CONCLUSION:
            conclusion = conclusion[:MAX_CONCLUSION - 1] + "…"
        result.append({"producer": producer, "candidate_commit": submission["candidate_commit"],
                       "integrated_head": task["integrated_head"], "conclusion": conclusion,
                       "artifacts": [_revalidate(repo, base, artifact) for artifact in artifacts]})
    return result
