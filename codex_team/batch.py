import json

from . import TeamError
from .contracts import (
    BOOL, TASK, TEXT, TEXTS, array, enum, join_plan, record, validate,
    validate_lead, validate_route, writer_overlaps,
)
from .routing import COMPLEXITIES, PURPOSES, infer_purpose
from .verification import LANES, MAX_CHECKS, MAX_TARGETS


MAX_BATCH_BYTES = 1024 * 1024
BATCH = record(stream=TEXT, acceptance=TEXTS, requires_regression=BOOL, tasks=array(TASK))
ROUTING_FIELDS = {"purpose": enum(*PURPOSES), "complexity": enum(*COMPLEXITIES)}


def distinct_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise TeamError(f"Duplicate batch field: {key!r}")
        result[key] = value
    return result


def validate_batch(batch):
    if not isinstance(batch, dict) or not isinstance(batch.get("tasks"), list):
        validate(batch, BATCH)
        return
    validate({**batch, "tasks": []}, BATCH)
    for i, task in enumerate(batch["tasks"]):
        fields = {key: rule for key, rule in ROUTING_FIELDS.items() if isinstance(task, dict) and key in task}
        validate(task, record(**TASK["properties"], **fields), f"$.tasks[{i}]")


def load_batch(path, *, brief, allowed, planning, options, auto_models=False):
    try:
        if not path.is_file():
            raise TeamError(f"Batch path must be a regular file: {path}")
        with path.open("rb") as source:
            data = source.read(MAX_BATCH_BYTES + 1)
        if len(data) > MAX_BATCH_BYTES:
            raise TeamError(f"Batch file exceeds {MAX_BATCH_BYTES} bytes")
        batch = json.loads(data.decode("utf-8"), object_pairs_hook=distinct_fields)
        json.dumps(batch, ensure_ascii=False).encode("utf-8")
    except (OSError, ValueError, RecursionError) as exc:
        raise TeamError(f"Cannot read batch file {path}: {exc}") from exc

    validate_batch(batch)
    stream = batch["stream"]
    terms = {
        "objective": brief, "acceptance": batch["acceptance"], "assumptions": [],
        "streams": [{"name": stream, "brief": brief, "after": []}],
        "council": False, "requires_regression": batch["requires_regression"], "questions": [],
    }
    validate_route(terms, allowed, ())
    if any(not criterion.strip() for criterion in batch["acceptance"]):
        raise TeamError("Batch acceptance criteria cannot be blank")
    validate_batch_budget(batch["tasks"], options)
    validate_lead(batch, stream, planning)
    tasks = join_plan(terms, {stream: batch}, options["max_tasks"])
    for owners, paths in writer_overlaps(tasks):
        raise TeamError(
            f"Overlapping writers {' and '.join(owners)} own {', '.join(paths)}. "
            "Use one owner or add a depends_on edge."
        )
    if options.get("auto_parallel") or auto_models:
        for task in tasks.values():
            if "purpose" not in task:
                task["purpose"] = infer_purpose(task["role"], {**task, "title": task["brief"]})
    return {"terms": terms, "tasks": tasks}


def validate_batch_budget(tasks, options):
    if len(tasks) > options["max_tasks"]:
        raise TeamError(f"Batch has {len(tasks)} tasks and the limit is {options['max_tasks']}. Adjust --max-tasks.")
    writers = [task for task in tasks if task["mode"] == "write"]
    minimum = len(tasks) + len(writers) + 1
    if options.get("quality") == "max":
        minimum += 1
        if writers:
            minimum += len(LANES)
            criteria = sum(len(task["acceptance"]) for task in writers)
            extra = max(0, criteria - len(LANES) * MAX_CHECKS * MAX_TARGETS)
            minimum += (extra + MAX_TARGETS - 1) // MAX_TARGETS
    if minimum > options["max_turns"]:
        raise TeamError(f"Batch needs at least {minimum} turns. Adjust --max-turns or reduce the batch.")
