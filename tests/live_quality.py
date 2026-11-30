#!/usr/bin/env python3
"""Prepare and score a three-stream Codex Team evaluation on a disposable Git repo."""
from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path, PurePosixPath
import json
import os
import random
import shlex
import subprocess
import sys
import tarfile
import tempfile

TEAM = Path(__file__).resolve().parents[1] / "team"
STREAMS = "backend,ml,platform"
OWNED_FILES = {"triage/validation.py", "triage/input.py", "triage/ranking.py", "triage/__main__.py"}

BRIEF = """# Batch incident triage

Harden the existing Python standard-library JSON Lines CLI used by an on-call operator.
Use the existing API names and entry point. The current happy-path smoke check is
already green. Leave the public fixture files untouched. No external dependencies.

## Delivery plan

Use these four distinct implementation tasks and preserve their file ownership.
Backend validation and ML ranking are independent and can start together.
Backend JSONL input depends on backend validation. The platform CLI depends on
both the backend and ML streams. The CLI is the integration surface for this fixture.

| Stream and task ID | Owned file | Responsibility |
| --- | --- | --- |
| backend / validation | triage/validation.py | Validate one decoded record |
| backend / jsonl | triage/input.py | Read JSON Lines and report input errors |
| ml / ranking | triage/ranking.py | Score and rank validated records |
| platform / cli | triage/__main__.py | CLI arguments, output and error handling |

## Input

- A nonblank line contains one JSON object. Ignore blank and whitespace-only
  lines. Number all physical lines starting at one, including skipped lines.
- A record contains exactly these four keys, each appearing once. The keys
  are id, failures, requests and latency_ms.
- id matches the ASCII pattern [A-Za-z][A-Za-z0-9_-]{0,31} in full. Identifiers
  are case-sensitive. Duplicate identifiers anywhere in the input are invalid.
- The three numeric fields are JSON integers. Reject booleans and floating-point
  values. Require 1 <= requests <= 1_000_000_000,
  0 <= failures <= requests and 0 <= latency_ms <= 1_000_000.
- Keep validate_record(record) in triage.validation. It returns the validated
  record or raises ValueError with a short reason.
- Keep parse_records(lines) in triage.input. It returns validated records in
  input order, or raises ValueError whose text starts with 'line N:' for the
  first malformed line. Reasons must omit raw record values.

## Ranking and CLI

- Keep rank(records, limit) in triage.ranking. Compute each score with integer
  arithmetic as min(1000, (failures * 1000) // requests + latency_ms // 10).
  Sort by descending score, then ascending ASCII id. Return at most limit
  entries, each with exactly the keys id and score.
- `python3 -m triage` reads standard input. It accepts an optional integer
  `--limit` in 0 through 100 inclusive and defaults to 10.
- On success, exit 0 and print one newline-terminated JSON array to stdout
  with no diagnostic on stderr. A limit of 0 returns an empty array after
  validating the entire input. An empty stream also returns an empty array.
- On invalid input, exit 2 with an empty stdout and a short stderr diagnostic
  starting with 'line N:'. Do not print a traceback or raw record values.
  Invalid arguments exit 2 with an empty stdout and an argument diagnostic.
- Run the existing smoke check and exercise strict input, ranking boundaries,
  and the normal CLI entry point. The baseline deliberately misses edge cases.
"""

SOURCES = {
    ".gitignore": "__pycache__/\n.codex-team/\n",
    "README.md": "# Batch incident triage\n\nRun the public check with `python3 -B smoke_check.py`.\n",
    "BRIEF.md": BRIEF,
    "triage/__init__.py": '"""Batch incident triage."""\n',
    "triage/validation.py": """
def validate_record(record):
    return record
""",
    "triage/input.py": """
import json

from .validation import validate_record


def parse_records(lines):
    return [validate_record(json.loads(line)) for line in lines if line.strip()]
""",
    "triage/ranking.py": """
def rank(records, limit):
    scored = [
        {"id": row["id"], "score": int(row["failures"] / row["requests"] * 1000) + row["latency_ms"] // 10}
        for row in records
    ]
    return sorted(scored, key=lambda row: -row["score"])[:limit]
""",
    "triage/__main__.py": """
import argparse
import json
import sys

from .input import parse_records
from .ranking import rank


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    print(json.dumps(rank(parse_records(sys.stdin), args.limit or 10)))


if __name__ == "__main__":
    main()
""",
    "smoke_check.py": """
import json
import subprocess
import sys


def main():
    rows = [
        {"id": "api", "failures": 1, "requests": 4, "latency_ms": 100},
        {"id": "worker", "failures": 0, "requests": 5, "latency_ms": 50},
    ]
    run = subprocess.run(
        [sys.executable, "-B", "-m", "triage", "--limit", "2"],
        input="".join(json.dumps(row) + "\\n" for row in rows),
        text=True, capture_output=True, timeout=5, check=True,
    )
    assert not run.stderr, run.stderr
    assert json.loads(run.stdout) == [{"id": "api", "score": 260}, {"id": "worker", "score": 5}]
    print("Public smoke check passed")


if __name__ == "__main__":
    main()
""",
}


def git(repo, *args, env=None):
    return subprocess.check_output(
        ["git", "-C", str(repo), "-c", "core.hooksPath=/dev/null",
         "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", *args],
        env=env, timeout=30,
    )


def output(value):
    print(json.dumps(value, indent=2, ensure_ascii=False))


def prepare(directory):
    if directory:
        repo = directory.expanduser().resolve()
        repo.mkdir(parents=True, exist_ok=True)
        if any(repo.iterdir()):
            raise ValueError(f"Fixture directory must be empty: {repo}")
    else:
        repo = Path(tempfile.mkdtemp(prefix="codex-team-quality-")).resolve()
    git(repo, "init", "-q", "-b", "main")
    for name, contents in SOURCES.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents.lstrip("\n"), encoding="utf-8")
    env = dict(
        os.environ,
        GIT_AUTHOR_NAME="Codex Team Fixture", GIT_AUTHOR_EMAIL="fixture@localhost",
        GIT_COMMITTER_NAME="Codex Team Fixture", GIT_COMMITTER_EMAIL="fixture@localhost",
        GIT_AUTHOR_DATE="2026-01-01T00:00:00+00:00", GIT_COMMITTER_DATE="2026-01-01T00:00:00+00:00",
    )
    git(repo, "add", "--", *SOURCES)
    git(repo, "commit", "-qm", "Seed incident triage fixture", env=env)
    config = repo / ".codex-team" / "team.toml"
    config.parent.mkdir()
    config.write_text('[run]\nweb_search = false\nchecks = [["python3", "-B", "smoke_check.py"]]\n', encoding="utf-8")
    command = [str(TEAM), "-C", str(repo), "run", "--quality", "max", "--parallel", "8",
               "--streams", STREAMS, "--council", "never", "--non-interactive", "--file", str(repo / "BRIEF.md")]
    output({"repo": str(repo), "base": git(repo, "rev-parse", "HEAD").decode().strip(),
            "run": shlex.join(command),
            "score": shlex.join([sys.executable, str(Path(__file__).resolve()), "score", str(repo), "--run-id", "RUN_ID"])})


@dataclass(frozen=True)
class Case:
    name: str
    payload: str
    limit: str | None = None
    expected: list[dict] | None = None
    bad_line: int | None = None


def record(identifier="api", failures=0, requests=1, latency_ms=0):
    return {"id": identifier, "failures": failures, "requests": requests, "latency_ms": latency_ms}


def lines(*records):
    return "".join(json.dumps(row) + "\n" for row in records)


def expected_ranking(records, limit=10):
    ranked = []
    for row in records:
        score = row["failures"] * 1000 // row["requests"] + row["latency_ms"] // 10
        ranked.append((-min(1000, score), row["id"]))
    return [{"id": identifier, "score": -negative_score}
            for negative_score, identifier in sorted(ranked)[:limit]]


def cases():
    valid = record("stable", 1, 4, 100)
    tie_and_bounds = [
        record("z1", 1, 1, 0), record("A_1", 0, 1, 1_000_000), record("a-1", 1, 2, 5000),
        record("B" + "x" * 31, 333_333_333, 1_000_000_000, 9),
    ]
    yield Case("empty", "", expected=[])
    yield Case("whitespace only", "\n\r\n   \t\n", expected=[])
    yield Case("score cap, floor, and ASCII ties", lines(*tie_and_bounds), expected=expected_ranking(tie_and_bounds))
    yield Case("zero limit", lines(valid), limit="0", expected=[])
    yield Case("limit lower than count", lines(*tie_and_bounds), limit="2", expected=expected_ranking(tie_and_bounds, 2))
    yield Case("valid lines around CRLF blanks", "\r\n" + lines(valid).replace("\n", "\r\n") + " \t\r\n",
               expected=expected_ranking([valid]))
    yield Case("input without trailing newline", lines(valid).strip(), expected=expected_ranking([valid]))
    yield Case("identifiers are case-sensitive", lines(record("api"), record("Api")),
               expected=expected_ranking([record("api"), record("Api")]))
    for limit in ("-1", "101", "not-an-int", "1.5"):
        yield Case(f"reject limit {limit}", lines(valid), limit=limit)
    yield Case("malformed JSON after valid record and blank line", lines(valid) + "\n{\n", bad_line=3)
    yield Case("duplicate identifier across blanks", lines(valid) + "\n" + lines(valid), bad_line=3)
    yield Case("duplicate JSON key", '{"id":"api","id":"worker","failures":0,"requests":1,"latency_ms":0}\n', bad_line=1)
    yield Case("one JSON document per line", lines(valid).strip() + " " + lines(record("extra")), bad_line=1)
    yield Case("validate all input with zero limit", lines(valid, record("bad", requests=0)), limit="0", bad_line=2)
    yield Case("validate records beyond limit", lines(valid, record("bad", latency_ms=-1)), limit="1", bad_line=2)
    yield Case("missing field", lines({k: v for k, v in valid.items() if k != "failures"}), bad_line=1)
    yield Case("unknown field", lines(dict(valid, extra="hidden-fixture-sentinel-34")), bad_line=1)
    for field, value in (
        ("id", "hidden-fixture-sentinel-34@"), ("id", "éclair"), ("id", " api"),
        ("id", "1api"), ("id", "a" * 33), ("id", 42), ("id", "line\nbreak"),
        ("failures", True), ("failures", 1.0), ("failures", -1), ("failures", 5),
        ("requests", True), ("requests", 4.0), ("requests", 0), ("requests", 1_000_000_001),
        ("latency_ms", False), ("latency_ms", 2.0), ("latency_ms", -1), ("latency_ms", 1_000_001),
    ):
        yield Case(f"reject {field} value {value!r}", lines({**valid, field: value}), bad_line=1)
    for scalar in (None, [valid], True, 42, "api"):
        yield Case(f"reject {type(scalar).__name__} document", lines(scalar), bad_line=1)
    generator = random.Random(720143)
    for index in range(14):
        population = []
        for item in range(generator.randint(12, 25)):
            requests = generator.randint(1, 1_000_000_000)
            population.append(record(f"r{item:02}", generator.randint(0, requests), requests,
                                     generator.randint(0, 20_000)))
        generator.shuffle(population)
        limit = generator.choice([None, 0, 1, 3, 9, 100])
        yield Case(f"generated batch {index + 1}", lines(*population), limit=None if limit is None else str(limit),
                   expected=expected_ranking(population, 10 if limit is None else limit))


def run_case(repo, case):
    command = [sys.executable, "-B", "-m", "triage"]
    if case.limit is not None:
        command.extend(["--limit", case.limit])
    try:
        result = subprocess.run(
            command, cwd=repo, input=case.payload, text=True, encoding="utf-8",
            capture_output=True, timeout=5,
            env={"PATH": os.defpath, "PYTHONNOUSERSITE": "1", "PYTHONHASHSEED": "0"},
        )
    except (subprocess.TimeoutExpired, UnicodeError) as exc:
        return type(exc).__name__
    if case.expected is None:
        if result.returncode != 2 or result.stdout:
            return f"expected exit 2 and empty stdout, got exit {result.returncode}"
        if "Traceback" in result.stderr or "hidden-fixture-sentinel-34" in result.stderr:
            return "stderr exposed a traceback or raw record value"
        if case.bad_line is not None and not result.stderr.startswith(f"line {case.bad_line}:"):
            return f"expected an error on physical line {case.bad_line}"
        if case.bad_line is None and "limit" not in result.stderr.lower():
            return "expected a limit argument diagnostic"
        return None
    if result.returncode or result.stderr:
        return f"expected exit 0 and empty stderr, got exit {result.returncode}"
    if not result.stdout.endswith("\n") or len(result.stdout.splitlines()) != 1:
        return "expected one newline-terminated result"
    try:
        actual = json.loads(result.stdout)
    except ValueError:
        return "stdout was not a JSON value"
    if actual != case.expected or any(type(row.get("score")) is not int for row in actual):
        return "wrong ranking, integer score, limit, or tie-break"
    return None


def snapshot(repo, revision, destination):
    archive = git(repo, "archive", "--format=tar", revision)
    with tarfile.open(fileobj=BytesIO(archive)) as bundle:
        for member in bundle:
            name = PurePosixPath(member.name)
            if name.is_absolute() or ".." in name.parts or not (member.isfile() or member.isdir()):
                raise ValueError(f"Unexpected archive entry: {member.name}")
            target = destination.joinpath(*name.parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(bundle.extractfile(member).read())


def trace_metrics(repo, run_id):
    prefix = [str(TEAM), "-C", str(repo)]
    status = json.loads(subprocess.check_output([*prefix, "status", run_id, "--json"], timeout=30))
    if status["status"] != "complete" or not status["head"]:
        raise ValueError(f"Team run {run_id} has no accepted commit (status {status['status']})")
    if set(status["streams"]) != set(STREAMS.split(",")):
        raise ValueError(f"Unexpected active streams: {status['streams']}")
    raw = subprocess.check_output([*prefix, "trace", run_id], timeout=30)
    events = [json.loads(line) for line in raw.splitlines()]
    active, peak = set(), 0
    model_turns = Counter()
    for event in events:
        key = (event["actor"], event["data"].get("step"))
        if event["kind"] == "turn_start":
            active.add(key)
            peak = max(peak, len(active))
            model_turns[event["data"].get("model", "unknown")] += 1
        elif event["kind"] in {"turn_end", "turn_interrupted", "turn_recovered"}:
            active.discard(key)
        elif event["kind"] == "transport_retry":
            active.clear()
    metrics = {
        "run_id": run_id,
        "parallel_turn_peak": peak,
        "turns_by_model": dict(model_turns),
        "events_by_kind": dict(Counter(event["kind"] for event in events)),
        "worker_order": [{"kind": event["kind"], "task": event["actor"]} for event in events
                         if event["kind"] in {"task_start", "task_integrated"}],
        "usage": status["usage"],
    }
    return status["head"], metrics


def score(directory, revision, run_id):
    repo = directory.expanduser().resolve()
    metrics = None
    if run_id:
        revision, metrics = trace_metrics(repo, run_id)
    commit = git(repo, "rev-parse", "--verify", "--end-of-options", f"{revision or 'HEAD'}^{{commit}}").decode().strip()
    parents = git(repo, "rev-list", "--max-parents=0", commit).decode().splitlines()
    if len(parents) != 1 or git(repo, "show", f"{parents[0]}:BRIEF.md").decode() != BRIEF:
        raise ValueError("Score expects a commit descended from the prepared fixture")
    changed = git(repo, "diff", "--no-renames", "--name-only", "-z", parents[0], commit).decode().split("\0")
    outside = sorted(set(filter(None, changed)) - OWNED_FILES)
    hidden = list(cases())
    failures = []
    with tempfile.TemporaryDirectory(prefix="codex-team-quality-score-") as temporary:
        candidate = Path(temporary)
        snapshot(repo, commit, candidate)
        for case in hidden:
            if reason := run_case(candidate, case):
                failures.append({"case": case.name, "reason": reason})
    result = {"commit": commit, "passed": len(hidden) - len(failures), "total": len(hidden), "failures": failures,
              "outside_scope": outside}
    if metrics is not None:
        result["run"] = metrics
    output(result)
    return int(bool(failures or outside))


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    create = commands.add_parser("prepare", help="Create a disposable local fixture and print the run command")
    create.add_argument("--directory", type=Path)
    check = commands.add_parser("score", help="Run independent adversarial cases against a committed tree")
    check.add_argument("directory", type=Path)
    select = check.add_mutually_exclusive_group()
    select.add_argument("--revision")
    select.add_argument("--run-id")
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            prepare(args.directory)
            return 0
        return score(args.directory, args.revision, args.run_id)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"live-quality: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
