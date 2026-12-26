"""Check external paired coding-run receipts before a Codex Team release."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import gzip
import json
import math
import os
import re
import tarfile
import tempfile

from . import TeamError, VERSION
from .contracts import validate_path
from .evaluation import file_digest, text
from .git import git, git_text
from .install import SOURCE


SIDES = ("baseline", "candidate")
SPLITS = ("development", "held_out")
TOKENS = ("input_tokens", "cached_input_tokens", "output_tokens")
MEASURES = (*TOKENS, "uncached_input_tokens", "total_tokens", "seconds", "cost_usd")
MAX_EVIDENCE_BYTES = 4_194_304
RELEASE_TAG = re.compile(r"v(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")


def add_parser(subs):
    parser = subs.add_parser("release-check", help="Check paired coding runs for a Codex Team release")
    parser.add_argument("--baseline", required=True, help="Previous release tag")
    parser.add_argument("--candidate", required=True, help="Frozen release candidate")
    parser.add_argument("--evidence", required=True, type=Path, help="Absolute path to external JSON evidence")
    parser.add_argument("--package", action="store_true",
                        help="After a pass, build the next Codex Team archive from the clean candidate at HEAD")


def unique_fields(pairs):
    item = dict(pairs)
    if len(item) != len(pairs):
        raise TeamError("Duplicate JSON field in release evidence")
    return item


def fields(item, name, required, optional=()):
    if not isinstance(item, dict) or not required <= item.keys() or item.keys() - required - set(optional):
        raise TeamError(f"Invalid {name}. Required fields are {', '.join(sorted(required))}")


def label(value, name):
    if text(value, name, 256) != value.strip():
        raise TeamError(f"Unexpected surrounding whitespace in {name}")
    return value


def digest(value, name):
    if not isinstance(value, str) or not re.fullmatch("[a-f0-9]{64}", value):
        raise TeamError(f"{name} must be a lowercase SHA-256 digest")


def record(item, seen, *keys):
    for key in keys:
        value = item[key]
        if key.endswith("_sha256"):
            digest(value, key)
        else:
            label(value, key)
        if value in seen[key]:
            raise TeamError(f"Reused {key} in release evidence")
        seen[key].add(value)


def measurements(run):
    seconds, cost = run["seconds"], run.get("cost_usd")
    if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds <= 0:
        raise TeamError("Run seconds must be a positive finite number")
    if cost is not None and (type(cost) not in (int, float) or not math.isfinite(cost) or cost < 0):
        raise TeamError("Run cost_usd must be null or a nonnegative finite number")
    usage = run.get("usage")
    values = {**dict.fromkeys(MEASURES), "seconds": seconds, "cost_usd": cost}
    if usage is not None:
        fields(usage, "usage", set(TOKENS))
        if (any(type(n) is not int or n < 0 for n in usage.values())
                or usage["cached_input_tokens"] > usage["input_tokens"]):
            raise TeamError("Token counts must be nonnegative integers with cached input included in input")
        values.update(usage, uncached_input_tokens=usage["input_tokens"] - usage["cached_input_tokens"],
                      total_tokens=usage["input_tokens"] + usage["output_tokens"])
    return values


def score(run, seen):
    fields(run, "run", {"run_id", "artifact_sha256", "status", "model", "effort", "seconds", "checks"},
           ("usage", "cost_usd"))
    record(run, seen, "run_id", "artifact_sha256")
    if run["status"] != "completed":
        raise TeamError(f"Run {run['run_id']} must have status completed")
    checks = run["checks"]
    if not isinstance(checks, dict) or not checks or any(type(value) is not bool for value in checks.values()):
        raise TeamError("Each run needs a nonempty map of boolean checks")
    for key in checks:
        label(key, "check name")
    return {"run_id": run["run_id"], "checks": len(checks), "passed_checks": sum(checks.values()),
            "solved": all(checks.values()), **measurements(run)}


def quality(rows):
    return {key: sum(row[key] for row in rows) for key in ("passed_checks", "solved")}


def totals(rows):
    counts = quality(rows)
    solved = counts["solved"]
    measures = {}
    for key in MEASURES:
        values = [row[key] for row in rows]
        measures[key] = sum(values) if None not in values else None
    return {"runs": len(rows), "checks": sum(row["checks"] for row in rows), **counts,
            "usage_runs": sum(row["input_tokens"] is not None for row in rows),
            "cost_runs": sum(row["cost_usd"] is not None for row in rows), **measures,
            "per_solved": {key: value / solved if solved and value is not None else None
                           for key, value in measures.items()}}


def compare_task(task, seen):
    fields(task, "task", {"id", "task_sha256", "grader_sha256", *SIDES})
    record(task, seen, "id", "task_sha256")
    digest(task["grader_sha256"], "grader_sha256")
    if (any(not isinstance(task[side], list) or not task[side] for side in SIDES)
            or len(task["baseline"]) != len(task["candidate"])):
        raise TeamError(f"Task {task['id']} needs equal nonempty lists of independent runs")
    rows = {side: [score(run, seen) for run in task[side]] for side in SIDES}
    first = task["baseline"][0]
    model, effort = label(first["model"], "model"), label(first["effort"], "effort")
    for side in SIDES:
        for run in task[side]:
            if (run["model"] != model or run["effort"] != effort or run["checks"].keys() != first["checks"].keys()):
                raise TeamError(f"Task {task['id']} needs the same model, effort and check names on every run")

    def passes(side, name):
        return sum(run["checks"][name] for run in task[side])

    lost = sorted(name for name in first["checks"] if passes("candidate", name) < passes("baseline", name))
    counts = {side: quality(rows[side]) for side in SIDES}
    regressed = bool(lost) or counts["candidate"]["solved"] < counts["baseline"]["solved"]
    pairs = [{"baseline": old, "candidate": new} for old, new in zip(rows["baseline"], rows["candidate"])]
    return {"id": task["id"], "model": model, "effort": effort, **counts,
            "regressed": regressed, "regressed_checks": lost, "pairs": pairs}


def compare(source, revisions):
    fields(source, "release evidence", {"protocol_sha256", *SIDES, *SPLITS})
    for side, sha in revisions.items():
        if source[side] != sha:
            raise TeamError(f"Release evidence {side} must match the full commit ID {sha}")
    digest(source["protocol_sha256"], "protocol_sha256")
    report = {**revisions, "protocol_sha256": source["protocol_sha256"], "regressions": []}
    seen = {key: set() for key in ("id", "task_sha256", "run_id", "artifact_sha256")}
    for split in SPLITS:
        if not isinstance(source[split], list) or not source[split]:
            raise TeamError(f"Release evidence needs at least one {split} task")
        results = [compare_task(task, seen) for task in source[split]]
        pairs = [pair for result in results for pair in result["pairs"]]
        summary = {side: totals([pair[side] for pair in pairs]) for side in SIDES}
        report[split] = {"tasks": len(results), "pairs": len(pairs), **summary, "results": results}
        report["regressions"].extend(result["id"] for result in results if result["regressed"])
    return {**report, "passed": not report["regressions"]}


def version_key(tag):
    return tuple(map(int, tag[1:].split(".")))


def release_commit(repo, revision):
    text(revision, "Git revision", 256)
    return git_text(repo, "--no-replace-objects", "rev-parse", "--verify", "--end-of-options",
                    f"{revision}^{{commit}}")


def release_base(repo, baseline, candidate):
    if repo != SOURCE:
        raise TeamError("Package releases from the Codex Team source checkout using its own launcher")
    status = git(repo, "--no-replace-objects", "status", "--porcelain=v1", "--untracked-files=all", "-z")
    if release_commit(repo, "HEAD") != candidate or status.stdout:
        raise TeamError("Packaging requires a clean checkout at the exact candidate HEAD")
    target = f"v{VERSION}"
    if not RELEASE_TAG.fullmatch(target):
        raise TeamError("Codex Team VERSION must be X.Y.Z")
    tagged = git(repo, "--no-replace-objects", "show-ref", "--verify", "--quiet", f"refs/tags/{target}", required=False)
    if tagged.returncode != 1:
        raise TeamError(f"Cannot create a release for existing tag {target}")
    tags = git_text(repo, "--no-replace-objects", "tag", "--merged", candidate, "--list", "v*",
                    "--format=%(refname:strip=2)").splitlines()
    previous = max(filter(RELEASE_TAG.fullmatch, tags), key=version_key, default=None)
    if not previous:
        raise TeamError("Packaging requires a reachable local vX.Y.Z release tag")
    if release_commit(repo, f"refs/tags/{previous}") != baseline:
        raise TeamError(f"Packaging requires the latest reachable release tag {previous} as baseline")
    if version_key(target) <= version_key(previous):
        raise TeamError(f"Codex Team VERSION must be higher than {previous}")
    return previous


def write_tree(repo, candidate, archive):
    # Read Git blobs directly so export attributes, checkout filters and ignored files cannot alter the release.
    tree = git(repo, "--no-replace-objects", "ls-tree", "-rz", candidate).stdout
    files = {}
    for entry in tree.split(b"\0")[:-1]:
        header, raw_name = entry.split(b"\t", 1)
        name = os.fsdecode(raw_name)
        validate_path(name)
        mode, kind, oid = header.decode("ascii").split()
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise TeamError(f"Release archives require regular files: {name}")
        files[name] = mode, oid
    if "team" not in files or files["team"][0] != "100755":
        raise TeamError("The committed team launcher must be executable")
    if not {"codex_team/__init__.py", "codex_team/cli.py", "codex_team/release_check.py"} <= files.keys():
        raise TeamError("Candidate is missing committed Codex Team source files")
    for name, (mode, oid) in files.items():
        data = git(repo, "--no-replace-objects", "cat-file", "blob", oid).stdout
        if name == "codex_team/__init__.py":
            versions = re.findall(rb"""^VERSION\s*=\s*['"]([0-9.]+)['"]""", data, re.MULTILINE)
            if versions != [VERSION.encode("ascii")]:
                raise TeamError("The committed VERSION must match the running launcher")
        member = tarfile.TarInfo(f"codex-team-{VERSION}/{name}")
        member.mode = int(mode, 8) & 0o777
        member.size = len(data)
        archive.addfile(member, BytesIO(data))


def package_release(repo, baseline, candidate):
    directory = repo / "dist"
    if directory.is_symlink():
        raise TeamError("The release dist directory cannot be a symlink")
    previous = release_base(repo, baseline, candidate)
    directory.mkdir(exist_ok=True)
    output = directory / f"codex-team-{VERSION}.tar.gz"
    if output.exists() or output.is_symlink():
        raise TeamError(f"Archive already exists: {output}")
    with tempfile.NamedTemporaryFile(dir=directory) as staged:
        with gzip.GzipFile(filename="", mode="wb", fileobj=staged, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w") as archive:
                write_tree(repo, candidate, archive)
        staged.flush()
        checksum = file_digest(Path(staged.name))
        if release_base(repo, baseline, candidate) != previous:
            raise TeamError("The previous release changed during packaging")
        try:
            os.link(staged.name, output)
        except FileExistsError as exc:
            raise TeamError(f"Archive already exists: {output}") from exc
    return {"path": str(output), "sha256": checksum, "previous_tag": previous}


def command(args, repo):
    path = args.evidence.expanduser()
    if not path.is_absolute() or not path.is_file() or path.resolve().is_relative_to(repo):
        raise TeamError("Release evidence must be an absolute path to a file outside the repository")
    revisions = {side: release_commit(repo, getattr(args, side)) for side in SIDES}
    baseline, candidate = revisions["baseline"], revisions["candidate"]
    ancestry = git(repo, "--no-replace-objects", "merge-base", "--is-ancestor", baseline, candidate, required=False)
    if baseline == candidate or ancestry.returncode:
        raise TeamError("Release baseline must be a distinct ancestor of the candidate")
    with path.open("rb") as stream:
        raw = stream.read(MAX_EVIDENCE_BYTES + 1)
    if len(raw) > MAX_EVIDENCE_BYTES:
        raise TeamError("Release evidence exceeds 4 MiB")
    try:
        source = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
        report = compare(source, revisions)
        report["evidence_sha256"] = sha256(raw).hexdigest()
        rendered = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    except (ValueError, RecursionError, OverflowError) as exc:
        raise TeamError(f"Invalid release evidence: {exc}") from exc
    if args.package and report["passed"]:
        report["package"] = package_release(repo, baseline, candidate)
        rendered = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    print(rendered)
    return 0 if report["passed"] else 1
