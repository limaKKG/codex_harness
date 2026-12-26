from contextlib import suppress
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import time

from . import TeamError
from .git import git, git_text, head
from .settings import SLUG
from .state import encode
from .verification import REGRESSION_MARKER


def add_parser(subs):
    parser = subs.add_parser("benchmark", help="Compare frozen commits against an external executable case specification")
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--timeout", type=float)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--gate", choices=["improvement"],
                        help="Require more passes on at least two distinct cases and no losses. "
                             f"Report behavioral failures with {REGRESSION_MARKER} on its own line and exit 1.")


def text(value, name, maximum):
    if not isinstance(value, str) or not value.strip() or "\x00" in value or len(value) > maximum:
        raise TeamError(f"{name} must contain 1–{maximum} characters")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise TeamError(f"{name} must contain valid UTF-8") from exc
    return value


def bounded_timeout(value):
    if type(value) not in {int, float} or not math.isfinite(value) or not 0 < value <= 600:
        raise TeamError("Benchmark timeout must be greater than 0 and at most 600 seconds")
    return float(value)


def specification(path):
    try:
        raw = path.read_bytes()
        if len(raw) > 4_194_304:
            raise TeamError("Benchmark specification exceeds 4 MiB")
        source = json.loads(raw)
    except (OSError, ValueError) as exc:
        raise TeamError(f"Could not read benchmark specification: {exc}") from exc
    if (not isinstance(source, dict) or not {"name", "cases"} <= source.keys()
            or source.keys() - {"name", "cases", "mutants", "timeout", "inputs"}):
        raise TeamError("Benchmark specification needs name and cases, with optional mutants, timeout and inputs")
    name = text(source["name"], "Benchmark name", 200)
    cases = source["cases"]
    if not isinstance(cases, list) or not 1 <= len(cases) <= 64:
        raise TeamError("Benchmark needs 1–64 cases")
    normalized, seen = [], set()
    for case in cases:
        if (not isinstance(case, dict) or not {"id", "argv"} <= case.keys()
                or case.keys() - {"id", "argv", "expected_exit"}):
            raise TeamError("Each benchmark case needs id and argv, with an optional expected_exit")
        key, argv = case["id"], case["argv"]
        if not isinstance(key, str) or not SLUG.fullmatch(key) or key in seen:
            raise TeamError("Benchmark case IDs must be unique lowercase slugs")
        seen.add(key)
        if (not isinstance(argv, list) or not 1 <= len(argv) <= 64
                or any(not isinstance(arg, str) or "\x00" in arg or len(arg) > 32768 for arg in argv)
                or not argv[0].strip()):
            raise TeamError(f"Case {key} needs a bounded executable argument vector")
        try:
            if sum(len(arg.encode("utf-8")) + 1 for arg in argv) > 65536:
                raise TeamError(f"Case {key} argument vector exceeds 64 KiB")
        except UnicodeEncodeError as exc:
            raise TeamError(f"Case {key} contains invalid UTF-8 arguments") from exc
        expected = case.get("expected_exit", 0)
        if type(expected) is not int or not 0 <= expected <= 255:
            raise TeamError(f"Case {key} expected_exit must be an integer from 0 to 255")
        normalized.append({"id": key, "argv": argv, "expected_exit": expected})
    mutants = source.get("mutants", [])
    if not isinstance(mutants, list) or len(mutants) > 16:
        raise TeamError("Benchmark supports at most 16 mutant revisions")
    seen = {"baseline", "candidate"}
    for mutant in mutants:
        if not isinstance(mutant, dict) or set(mutant) != {"name", "revision"}:
            raise TeamError("Each mutant needs name and revision")
        key = mutant["name"]
        if not isinstance(key, str) or not SLUG.fullmatch(key) or key in seen:
            raise TeamError("Mutant names must be distinct lowercase slugs other than baseline or candidate")
        seen.add(key)
        text(mutant["revision"], "Mutant revision", 256)
    inputs = source.get("inputs", [])
    if not isinstance(inputs, list) or len(inputs) > 64:
        raise TeamError("Benchmark supports at most 64 declared external input files")
    for path in inputs:
        text(path, "External input path", 4096)
        if not Path(path).is_absolute():
            raise TeamError("Declared external input paths must be absolute")
    return {"name": name, "cases": normalized, "mutants": mutants, "inputs": inputs,
            "timeout": bounded_timeout(source.get("timeout", 60))}, sha256(raw).hexdigest(), raw


def input_paths(spec, repo):
    paths = [Path(os.path.abspath(value)) for value in spec["inputs"]]
    if len(set(paths)) != len(paths):
        raise TeamError("Declared external input paths must be distinct")
    for path in paths:
        if not path.is_file() or path.resolve().is_relative_to(repo):
            raise TeamError(f"Declared input must be a file outside the repository: {path}")
    for case in spec["cases"]:
        inline = False
        for index, argument in enumerate(case["argv"]):
            if inline:
                inline = False
                continue
            if argument == "-c":
                inline = True
                continue
            if (argument == ".." or argument.startswith("../") or "/../" in argument or argument.endswith("/..")):
                raise TeamError("Use absolute declared inputs instead of relative paths containing '..'")
            if index == 0 or not Path(argument).is_absolute():
                continue
            path = Path(os.path.abspath(argument))
            is_file = False
            with suppress(OSError):
                is_file = path.is_file()
            if is_file and path not in paths:
                raise TeamError(f"Declare the absolute file operand in benchmark inputs: {path}")
    return paths


def file_digest(path):
    digest = sha256()
    with path.open("rb") as source:
        while block := source.read(1_048_576):
            digest.update(block)
    return digest.hexdigest()


def guard_inputs(inputs):
    for item in inputs:
        path, snapshot = Path(item["path"]), Path(item["snapshot"])
        try:
            stable = (path.is_file() and snapshot.is_file() and str(path.resolve()) == item["resolved_path"]
                      and file_digest(path) == item["sha256"]
                      and file_digest(snapshot) == item["sha256"])
        except OSError as exc:
            raise TeamError(f"Benchmark input became unavailable: {path}") from exc
        if not stable:
            raise TeamError(f"Benchmark input changed during evaluation: {path}")


def snapshot_inputs(paths, artifacts):
    manifest = []
    directory = artifacts / "inputs"
    directory.mkdir(exist_ok=True)
    for index, path in enumerate(paths, 1):
        snapshot = directory / f"input-{index:02d}"
        digest = sha256()
        with path.open("rb") as source, snapshot.open("wb") as copy:
            while block := source.read(1_048_576):
                digest.update(block)
                copy.write(block)
        manifest.append({"path": str(path), "resolved_path": str(path.resolve()), "sha256": digest.hexdigest(),
                         "snapshot": str(snapshot), "bytes": snapshot.stat().st_size})
    guard_inputs(manifest)
    (artifacts / "inputs-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                                     encoding="utf-8")
    return manifest


def commit(repo, revision):
    text(revision, "Git revision", 256)
    return git_text(repo, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}")


def changed(cwd):
    return bool(git_text(cwd, "status", "--porcelain=v1", "--untracked-files=all", "--ignored"))


def remove_worktree(repo, cwd):
    if cwd.exists():
        git(repo, "worktree", "remove", "--force", "--force", str(cwd))


def create_worktree(repo, cwd, frozen):
    remove_worktree(repo, cwd)
    git(repo, "worktree", "add", "--quiet", "--detach", str(cwd), frozen)
    if head(cwd) != frozen or changed(cwd):
        raise TeamError(f"Benchmark checkout is not clean at {frozen}")


def execute(cwd, frozen, case, repeat, timeout, log, scratch, retain):
    if head(cwd) != frozen or changed(cwd):
        raise TeamError(f"Benchmark checkout changed before case {case['id']}")
    scratch.mkdir(parents=True, exist_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    inherited_paths = {"PYTHONPATH", "PYTHONHOME", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"}
    environment = {key: value for key, value in os.environ.items() if key not in inherited_paths}
    environment.update(CODEX_TEAM_BENCHMARK_SCRATCH=str(scratch), TMPDIR=str(scratch), TMP=str(scratch),
                       TEMP=str(scratch), XDG_CACHE_HOME=str(scratch), PYTHONDONTWRITEBYTECODE="1")
    started = time.monotonic()
    kind, code = "completed", 127
    with log.open("wb") as output:
        try:
            child = subprocess.Popen(case["argv"], cwd=cwd, env=environment, stdin=subprocess.DEVNULL,
                                     stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                code = child.wait(timeout=timeout)
                if code < 0:
                    kind = "signal"
            except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
                with suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGKILL)
                child.wait()
                if isinstance(exc, KeyboardInterrupt):
                    raise
                kind, code = "timeout", 124
            finally:
                with suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGKILL)
        except OSError as exc:
            output.write(str(exc).encode("utf-8", errors="replace"))
            kind = "launch_error"
    duration = round((time.monotonic() - started) * 1000, 3)
    modified = False
    try:
        modified = head(cwd) != frozen or changed(cwd)
    except TeamError:
        modified = True
    if modified:
        kind = "modified_worktree"
    with log.open("rb") as output:
        marker = any(line.rstrip(b"\r\n") == REGRESSION_MARKER.encode("ascii") for line in output)
        output.seek(max(0, log.stat().st_size - 4000))
        tail = output.read().decode("utf-8", errors="replace")
    passed = kind == "completed" and code == case["expected_exit"] and not marker
    return {"case": case["id"], "repeat": repeat, "head": frozen, "kind": kind, "exit": code,
            "expected_exit": case["expected_exit"], "passed": passed, "duration_ms": duration,
            "regression_marker": marker, "modified_worktree": modified, "tail": tail,
            "log": str(log) if retain else None, "scratch": str(scratch) if retain else None}


def evaluate_condition(repo, cwd, artifacts, condition, spec, repeats, timeout, retain, inputs):
    frozen, results = condition["commit"], []
    create_worktree(repo, cwd, frozen)
    try:
        for repeat in range(1, repeats + 1):
            for case in spec["cases"]:
                guard_inputs(inputs)
                folder = artifacts / condition["name"] / f"repeat-{repeat}" / case["id"]
                result = execute(cwd, frozen, case, repeat, timeout, folder / "command.log", folder / "scratch", retain)
                guard_inputs(inputs)
                results.append(result)
                if result["modified_worktree"]:
                    create_worktree(repo, cwd, frozen)
    finally:
        remove_worktree(repo, cwd)
    passed = sum(result["passed"] for result in results)
    return {**condition, "results": results, "total": len(results), "passed": passed,
            "failed": len(results) - passed, "score": passed / len(results),
            "median_duration_ms": median(result["duration_ms"] for result in results)}


def compare(baseline, candidate, cases):
    pairs = []
    for old, new in zip(baseline["results"], candidate["results"]):
        if (old["case"], old["repeat"]) != (new["case"], new["repeat"]):
            raise TeamError("Benchmark conditions produced different case sequences")
        pairs.append({"case": old["case"], "repeat": old["repeat"], "baseline_passed": old["passed"],
                      "candidate_passed": new["passed"], "pass_difference": int(new["passed"]) - int(old["passed"]),
                      "duration_difference_ms": round(new["duration_ms"] - old["duration_ms"], 3)})
    per_case = []
    for case in cases:
        old = [result for result in baseline["results"] if result["case"] == case["id"]]
        new = [result for result in candidate["results"] if result["case"] == case["id"]]
        old_passed, new_passed = sum(row["passed"] for row in old), sum(row["passed"] for row in new)
        per_case.append({"case": case["id"], "baseline_passed": old_passed, "candidate_passed": new_passed,
                         "pass_difference": new_passed - old_passed,
                         "baseline_median_duration_ms": median(row["duration_ms"] for row in old),
                         "candidate_median_duration_ms": median(row["duration_ms"] for row in new)})
    return {"baseline_score": baseline["score"], "candidate_score": candidate["score"],
            "score_difference": candidate["score"] - baseline["score"],
            "pass_difference": candidate["passed"] - baseline["passed"], "cases": per_case, "pairs": pairs}


def behavioral_failure(row):
    return row["kind"] == "completed" and row["exit"] == 1 and row["regression_marker"] and not row["passed"]


def improvement(report):
    baseline, candidate = report["conditions"][:2]
    comparison = report["comparison"]
    cases = report["spec"]["cases"]
    inconclusive = [
        {"condition": condition["name"], "case": row["case"], "repeat": row["repeat"],
         "kind": row["kind"], "exit": row["exit"]}
        for condition in (baseline, candidate) for row in condition["results"]
        if not row["passed"] and not behavioral_failure(row)
    ]
    invalid = {row["case"] for row in inconclusive}
    valid = [row for row in comparison["cases"] if row["case"] not in invalid]
    improved = [row["case"] for row in valid if row["pass_difference"] > 0]
    regressed = [row["case"] for row in valid if row["pass_difference"] < 0]
    unchanged = [row["case"] for row in valid if row["pass_difference"] == 0]
    reasons = []
    if baseline["commit"] == candidate["commit"]:
        reasons.append("same_commit")
    if len({tuple(case["argv"]) for case in cases}) != len(cases):
        reasons.append("duplicate_argv")
    if inconclusive:
        reasons.append("inconclusive")
    elif comparison["pass_difference"] <= 0:
        reasons.append("no_total_gain")
    if len(improved) < 2:
        reasons.append("fewer_than_two_wins")
    if regressed:
        reasons.append("regressions")
    return {"passed": not reasons, "reasons": reasons, "improved": improved, "regressed": regressed,
            "unchanged": unchanged, "inconclusive": inconclusive,
            "lift_pp": None if inconclusive else 100 * comparison["pass_difference"] / candidate["total"],
            "next_incumbent": baseline["commit"] if reasons else candidate["commit"]}


def mutations(candidate, conditions):
    accepted = {(result["case"], result["repeat"]) for result in candidate["results"] if result["passed"]}
    mutants = []
    for condition in conditions:
        eligible = [row for row in condition["results"] if (row["case"], row["repeat"]) in accepted]
        detected = [row for row in eligible if behavioral_failure(row)]
        invalid = [row for row in eligible if not row["passed"] and row not in detected]
        assessed = [row for row in eligible if row["passed"] or row in detected]
        status = "detected" if detected else "survived" if assessed else "ineligible"
        mutants.append({"name": condition["name"], "commit": condition["commit"], "detected": bool(detected),
                        "status": status, "candidate_pass_pairs": len(eligible), "eligible_pairs": len(assessed),
                        "detected_by": [{"case": row["case"], "repeat": row["repeat"]}
                                                                         for row in detected],
                        "unclassified_failures": [{"case": row["case"], "repeat": row["repeat"],
                                                   "kind": row["kind"], "exit": row["exit"]} for row in invalid]})
    detected = sum(item["detected"] for item in mutants)
    eligible = sum(item["status"] != "ineligible" for item in mutants)
    return {"total": len(mutants), "eligible": eligible, "ineligible": len(mutants) - eligible,
            "detected": detected, "undetected": eligible - detected,
            "detection_rate": detected / eligible if eligible else None, "mutants": mutants}


def command(args, repo):
    started = time.monotonic()
    spec_path = args.spec.expanduser().resolve()
    if spec_path.is_relative_to(repo):
        raise TeamError("Keep the benchmark specification outside the repository for held-out evaluation")
    spec, spec_digest, raw = specification(spec_path)
    paths = input_paths(spec, repo)
    if type(args.repeat) is not int or not 1 <= args.repeat <= 10:
        raise TeamError("Benchmark repeat count must be 1–10")
    timeout = bounded_timeout(args.timeout if args.timeout is not None else spec["timeout"])
    conditions = [{"name": "baseline", "role": "baseline", "revision": args.baseline,
                   "commit": commit(repo, args.baseline)},
                  {"name": "candidate", "role": "candidate", "revision": args.candidate,
                   "commit": commit(repo, args.candidate)}]
    conditions.extend({"name": item["name"], "role": "mutant", "revision": item["revision"],
                       "commit": commit(repo, item["revision"])} for item in spec["mutants"])
    output = args.output.expanduser().resolve() if args.output else None
    with tempfile.TemporaryDirectory(prefix="codex-team-benchmark-") as workspace:
        temporary = Path(workspace).resolve()
        artifacts = temporary / "artifacts"
        if output:
            output.parent.mkdir(parents=True, exist_ok=True)
            artifacts = Path(tempfile.mkdtemp(prefix=output.stem + "-artifacts-", dir=output.parent)).resolve()
        artifacts.mkdir(parents=True, exist_ok=True)
        (artifacts / "spec.json").write_bytes(raw)
        inputs = snapshot_inputs(paths, artifacts)
        results = [evaluate_condition(repo, temporary / f"condition-{index}", artifacts, condition,
                                      spec, args.repeat, timeout, output is not None, inputs)
                   for index, condition in enumerate(conditions)]
    baseline, candidate = results[:2]
    execution = {"spec_sha256": spec_digest, "inputs": [{"path": item["path"], "sha256": item["sha256"]} for item in inputs]}
    integrity = {"execution_sha256": sha256(encode(execution).encode("utf-8")).hexdigest(),
                 "inputs": [{**item, "snapshot": item["snapshot"] if output else None} for item in inputs],
                 "scope": "JSON argv and declared input bytes. Interpreter binaries, undeclared imports and network data are outside this integrity scope."}
    report = {"name": spec["name"], "spec": {"path": str(spec_path), "sha256": spec_digest, "cases": spec["cases"]},
              "integrity": integrity,
              "commits": {"baseline": baseline["commit"], "candidate": candidate["commit"],
                          "mutants": [{"name": row["name"], "commit": row["commit"]} for row in results[2:]]},
              "repeat": args.repeat, "timeout_seconds": timeout, "conditions": results,
              "comparison": compare(baseline, candidate, spec["cases"]), "mutations": mutations(candidate, results[2:]),
              "elapsed_seconds": round(time.monotonic() - started, 3),
              "order": [row["name"] for row in results],
              "order_note": "Fixed baseline-first order can bias timing comparisons through machine load and warm caches.",
              "artifacts": str(artifacts) if output else None,
              "summary": {"baseline_passed": baseline["passed"], "candidate_passed": candidate["passed"],
                          "total_per_condition": candidate["total"], "candidate_passed_all": candidate["failed"] == 0}}
    passed = report["summary"]["candidate_passed_all"]
    if args.gate == "improvement":
        report["improvement"] = improvement(report)
        passed = report["improvement"]["passed"]
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if output:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False) as staged:
            staged.write(rendered)
            staged_path = Path(staged.name)
        try:
            staged_path.replace(output)
        finally:
            staged_path.unlink(missing_ok=True)
    sys.stdout.write(rendered)
    return 0 if passed else 1
