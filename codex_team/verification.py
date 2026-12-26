from pathlib import PurePosixPath

from . import TeamError
from .contracts import QUESTIONS, TEXT, TEXTS, array, enum, record, validate
from .settings import SLUG


LANES = {
    "behavior": "Verify the requested observable outcomes through the public entry points. Reproduce defects and cover acceptance criteria.",
    "adversarial": "Try inputs and states likely to break the deliverable. Target boundaries, invalid inputs, permissions, and recovery where relevant.",
    "integration": "Exercise the combined workflow. Target interface contracts, dependencies, compatibility, and regressions across components.",
}

REGRESSION_MARKER = "CODEX_TEAM_REGRESSION"
PROBE_TAIL_BYTES = 4000
MAX_CHECKS = 4
MAX_TARGETS = 8
MAX_ARGV_ITEMS = 32
MAX_ARGUMENT_BYTES = 8192
MAX_COMMAND_BYTES = 16384

LEGACY_CHECK = record(id=TEXT, criterion=TEXT, argv=TEXTS, expectation=enum("regression", "invariant"),
                      targets=TEXTS)
QA_CHECK = record(**LEGACY_CHECK["properties"], criterion_ids=TEXTS)
QA_PLAN = record(summary=TEXT, checks=array(QA_CHECK), questions=QUESTIONS)


def acceptance_criteria(writers):
    return {f"{key}#{index}": text for key, task in writers.items()
            for index, text in enumerate(task["acceptance"], 1)}


def upgrade_qa_plan(result, writers):
    """Only legacy checks with one possible criterion per owner have an unambiguous mapping."""
    if not isinstance(result, dict) or not isinstance(result.get("checks"), list):
        return result
    checks = []
    for check in result["checks"]:
        if isinstance(check, dict) and "criterion_ids" not in check and isinstance(check.get("targets"), list):
            targets = check["targets"]
            if all(isinstance(t, str) and t in writers and len(writers[t]["acceptance"]) == 1 for t in targets):
                check = {**check, "criterion_ids": [f"{t}#1" for t in targets]}
        checks.append(check)
    return {**result, "checks": checks}


def validate_qa_plan(result, task_ids=None):
    writers = task_ids if isinstance(task_ids, dict) else None
    if writers is not None:
        result = upgrade_qa_plan(result, writers)
    try:
        validate(result, QA_PLAN)
    except TeamError:
        if writers is not None:
            raise
        # Public shape-only validation also accepts pre-criterion plans without assigning coverage.
        validate(result, record(summary=TEXT, checks=array(LEGACY_CHECK), questions=QUESTIONS))
    known_targets = None if task_ids is None else set(task_ids)
    criteria = acceptance_criteria(writers) if writers is not None else None
    if not result["summary"].strip() or len(result["summary"]) > 2000:
        raise TeamError("QA plan needs a nonempty summary of at most 2000 characters")
    if not 1 <= len(result["checks"]) <= MAX_CHECKS:
        raise TeamError(f"QA plan needs 1–{MAX_CHECKS} executable checks")
    ids, commands = set(), set()
    for check in result["checks"]:
        name = check["id"]
        if not SLUG.fullmatch(name) or name in ids:
            raise TeamError(f"QA check {name!r} needs a unique lowercase slug")
        ids.add(name)
        if not check["criterion"].strip() or len(check["criterion"]) > 600:
            raise TeamError(f"QA check {name} needs an observable criterion of at most 600 characters")
        targets = check["targets"]
        if not 1 <= len(targets) <= MAX_TARGETS or len(set(targets)) != len(targets):
            raise TeamError(f"QA check {name} needs 1–{MAX_TARGETS} distinct task IDs")
        for target in targets:
            parts = target.split("/")
            if len(parts) != 2 or any(not SLUG.fullmatch(part) for part in parts):
                raise TeamError(f"QA check {name} target {target!r} needs a stream/task ID")
            if known_targets is not None and target not in known_targets:
                raise TeamError(f"QA check {name} targets unknown task {target}")
        if "criterion_ids" in check:
            refs = check["criterion_ids"]
            if not 1 <= len(refs) <= MAX_TARGETS or len(set(refs)) != len(refs):
                raise TeamError(f"QA check {name} needs 1–{MAX_TARGETS} distinct criterion IDs")
            owners = set()
            for ref in refs:
                owner, _, index = ref.partition("#")
                if (not index.isascii() or not index.isdecimal() or index.startswith("0")
                        or criteria is not None and ref not in criteria):
                    raise TeamError(f"QA check {name} has unknown criterion {ref!r}")
                owners.add(owner)
            if owners != set(targets):
                raise TeamError(f"QA check {name} targets must exactly match its criterion IDs' owners")
        argv = check["argv"]
        if not 1 <= len(argv) <= MAX_ARGV_ITEMS or not argv[0].strip():
            raise TeamError(f"QA check {name} needs an executable and at most {MAX_ARGV_ITEMS} arguments")
        if PurePosixPath(argv[0]).name in {"true", "echo", "printf"}:
            raise TeamError(f"QA check {name} needs an assertion or an executable that can detect failure")
        try:
            sizes = [len(arg.encode("utf-8")) for arg in argv]
        except UnicodeEncodeError as exc:
            raise TeamError(f"QA check {name} contains invalid UTF-8 arguments") from exc
        if (any("\x00" in arg for arg in argv) or max(sizes) > MAX_ARGUMENT_BYTES
                or sum(sizes) + len(argv) > MAX_COMMAND_BYTES):
            raise TeamError(f"QA check {name} contains an invalid or oversized argument vector")
        command = tuple(argv)
        if command in commands:
            raise TeamError(f"QA check {name} repeats a command in this lane")
        commands.add(command)
    return result


def valid_completion(receipt):
    """Only credit supervisor exit statuses and unambiguous marker evidence."""
    if not isinstance(receipt, dict):
        raise TeamError("Expected a QA receipt object")
    code = receipt.get("exit")
    tail = receipt.get("tail", "")
    if (receipt.get("kind", "completed") != "completed" or type(code) is not int or not 0 <= code <= 255
            or not isinstance(receipt.get("regression_marker", False), bool) or not isinstance(tail, str)):
        return False
    if receipt.get("regression_marker") is False and REGRESSION_MARKER in tail:
        # Match the supervisor's LF boundaries. A full-size tail can start mid-line.
        if len(tail.encode("utf-8", errors="replace")) >= PROBE_TAIL_BYTES:
            tail = tail.partition("\n")[2]
        if any(line.rstrip("\r") == REGRESSION_MARKER for line in tail.split("\n")):
            return False
    return True


def _exited(receipt, code):
    return valid_completion(receipt) and receipt["exit"] == code


def _marker(receipt):
    if "regression_marker" in receipt:
        return receipt["regression_marker"] is True
    tail = receipt.get("tail", "")
    return isinstance(tail, str) and REGRESSION_MARKER in tail.splitlines()


def _outcome(receipt):
    kind = receipt.get("kind", "completed")
    exit_code = receipt.get("exit")
    if kind != "completed":
        return f"{kind} (exit {exit_code})"
    if not valid_completion(receipt):
        return "invalid completion receipt"
    return f"exit {exit_code}"


def _evidence(check, receipt, phase, passed, reason):
    return {
        "id": check["id"],
        "criterion": check["criterion"],
        "expectation": check["expectation"],
        "targets": check["targets"],
        "criterion_ids": check.get("criterion_ids", []),
        "phase": phase,
        "verdict": "pass" if passed else "revise",
        "reason": reason,
        "receipt": receipt,
    }


def baseline_evidence(check, receipt):
    if check["expectation"] == "invariant":
        executed = valid_completion(receipt)
        reason = (f"Diagnostic baseline ({_outcome(receipt)}). The candidate must pass." if executed
                  else f"The invariant could not execute on the baseline ({_outcome(receipt)}).")
        return _evidence(check, receipt, "baseline", executed, reason)
    if _exited(receipt, 1) and _marker(receipt):
        return _evidence(check, receipt, "baseline", True, "The check reproduced the expected failure.")
    if _exited(receipt, 0):
        reason = "The regression check passed on the baseline. It must distinguish the requested change."
    else:
        reason = (f"The baseline ended with {_outcome(receipt)}. A regression check must report "
                  f"{REGRESSION_MARKER} on its own line and exit 1 for the observed failure.")
    return _evidence(check, receipt, "baseline", False, reason)


def candidate_evidence(check, receipt):
    if _exited(receipt, 0):
        if _marker(receipt):
            return _evidence(check, receipt, "candidate", False,
                             "The check reported the regression marker despite exiting successfully.")
        return _evidence(check, receipt, "candidate", True, "The candidate passed the executable check.")
    return _evidence(check, receipt, "candidate", False, f"The candidate check ended with {_outcome(receipt)}.")
