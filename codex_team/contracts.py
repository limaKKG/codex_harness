from graphlib import TopologicalSorter
from itertools import combinations
from pathlib import PurePosixPath

from . import TeamError
from .routing import COMPLEXITIES, PURPOSES, infer_purpose
from .settings import SLUG, STREAMS

TEXT = {"type": "string"}
BOOL = {"type": "boolean"}


def array(item):
    return {"type": "array", "items": item}


def enum(*values):
    return {"type": "string", "enum": list(values)}


def record(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


TEXTS = array(TEXT)
QUESTION = record(prompt=TEXT, why=TEXT, options=TEXTS)
QUESTIONS = array(QUESTION)
TASK = record(id=TEXT, role=TEXT, mode=enum("read", "write"), brief=TEXT, acceptance=TEXTS,
              depends_on=TEXTS, paths=TEXTS)
SCHEMAS = {
    "route": record(objective=TEXT, acceptance=TEXTS, assumptions=TEXTS,
                    streams=array(record(name=TEXT, brief=TEXT, after=TEXTS)),
                    council=BOOL, requires_regression=BOOL, questions=QUESTIONS),
    "lead": record(brief=TEXT, approach=TEXT, risks=TEXTS, tasks=array(TASK), questions=QUESTIONS),
    "challenge": record(objections=TEXTS, recommendation=TEXT, evidence=TEXTS, questions=QUESTIONS),
    "council": record(decisions=TEXTS, unresolved_risks=TEXTS, questions=QUESTIONS),
    "work": record(status=enum("done", "blocked"), summary=TEXT, evidence=TEXTS, artifacts=TEXTS,
                   questions=QUESTIONS),
    "review": record(verdict=enum("pass", "revise", "blocked"), findings=TEXTS, evidence=TEXTS,
                     questions=QUESTIONS),
    "audit": record(verdict=enum("pass", "revise"), findings=TEXTS, evidence=TEXTS, questions=QUESTIONS),
    "repair": record(targets=array(record(task=TEXT, instruction=TEXT)), questions=QUESTIONS),
    "delivery": record(verdict=enum("pass", "incomplete"), summary=TEXT, evidence=TEXTS,
                       remaining=TEXTS, questions=QUESTIONS),
}

SPLIT_LEAD = record(**{
    **SCHEMAS["lead"]["properties"],
    "tasks": array(record(**TASK["properties"],
                          purpose=enum("research", "diagnosis", "review", "implementation", "routine", "specialist"))),
})

ADAPTIVE_LEAD = record(**{
    **SCHEMAS["lead"]["properties"],
    "tasks": array(record(**TASK["properties"], purpose=enum(*PURPOSES), complexity=enum(*COMPLEXITIES))),
})

MAIL_TOOLS = [
    {"type": "function", "name": "team_send",
     "description": "Send a short durable evidence handoff or question to an active team address.",
     "inputSchema": record(to=TEXT, text=TEXT)},
    {"type": "function", "name": "team_inbox",
     "description": "Read recent messages sent to your team address, including from concurrent peers.",
     "inputSchema": record()},
]


def validate(data, schema, path="$"):
    expected = schema["type"]
    python_type = {"string": str, "boolean": bool, "object": dict, "array": list}[expected]
    if type(data) is not python_type:
        raise TeamError(f"{path} must be {expected}")
    if "enum" in schema and data not in schema["enum"]:
        raise TeamError(f"{path} must be one of {schema['enum']}")
    if expected == "object":
        if set(data) != set(schema["properties"]):
            raise TeamError(f"{path} must have keys {', '.join(schema['required'])}")
        for key, rule in schema["properties"].items():
            validate(data[key], rule, f"{path}.{key}")
        if data.get("verdict") == "pass" and "evidence" in data:
            if not any(item.strip() for item in data["evidence"]):
                raise TeamError(f"{path} pass requires nonempty evidence")
            for key in ("findings", "remaining"):
                if data.get(key):
                    raise TeamError(f"{path} pass requires empty {key}")
    if expected == "array":
        for i, item in enumerate(data):
            validate(item, schema["items"], f"{path}[{i}]")


def upgrade_lead(data):
    tasks = data.get("tasks") if isinstance(data, dict) else None
    if not isinstance(tasks, list) or not tasks or not isinstance(tasks[0], dict) or "complexity" in tasks[0]:
        return data
    validate(data, SPLIT_LEAD if "purpose" in tasks[0] else SCHEMAS["lead"])
    return {**data, "tasks": [
        {**task, "purpose": task.get("purpose") or infer_purpose(task["role"], {**task, "title": task["brief"]}),
         "complexity": "normal"} for task in tasks
    ]}


def validate_route(data, allowed, required):
    selected = [entry["name"] for entry in data["streams"]]
    if not selected or len(set(selected)) != len(selected) or set(selected) - set(allowed):
        raise TeamError(f"Select distinct eligible streams from {', '.join(allowed)}")
    if required and set(selected) != set(required):
        raise TeamError(f"Explicit stream selection requires exactly {', '.join(required)}")
    if not data["objective"].strip() or not any(item.strip() for item in data["acceptance"]):
        raise TeamError("Route must specify an objective and observable acceptance")
    assert_acyclic({entry["name"]: entry["after"] for entry in data["streams"]})


def validate_path(value):
    p = PurePosixPath(value)
    if (not value or value != str(p) or p.is_absolute() or ".." in p.parts
            or "\x00" in value or "\\" in value or value == "."
            or p.parts[0].casefold() in {".git", ".codex-team"}):
        raise TeamError(f"Invalid repo-relative file or directory: {value!r}")


def validate_lead(data, stream, planning):
    if not data["tasks"]:
        raise TeamError(f"{stream} needs at least one task")
    ids = []
    for task in data["tasks"]:
        key = task["id"]
        if not SLUG.fullmatch(key):
            raise TeamError(f"Task id {key!r} must be a lowercase slug")
        ids.append(key)
        if task["role"] not in STREAMS[stream]["specialists"]:
            raise TeamError(f"{task['role']} is not a specialist in the {stream} stream")
        if not task["brief"].strip() or not any(item.strip() for item in task["acceptance"]):
            raise TeamError(f"Task {key} needs a brief and observable acceptance")
        if task["mode"] == "write" and any(not item.strip() for item in task["acceptance"]):
            raise TeamError(f"Task {key} has a blank acceptance criterion")
        if planning and task["mode"] == "write":
            raise TeamError("Use read tasks for a planning run")
        if task["mode"] == "write" and not task["paths"]:
            raise TeamError(f"Write task {key} needs owned paths")
        for path in task["paths"]:
            validate_path(path)
        for dep in task["depends_on"]:
            parts = dep.split("/")
            if len(parts) > 2 or not all(SLUG.fullmatch(part) for part in parts):
                raise TeamError(f"Invalid dependency {dep!r} for {key}")
    if len(set(ids)) != len(ids):
        raise TeamError(f"Duplicate task id in {stream}")
    assert_acyclic({
        task["id"]: [dep.split("/")[-1] for dep in task["depends_on"]
                     if "/" not in dep or dep.startswith(stream + "/")]
        for task in data["tasks"]
    })


def assert_acyclic(graph):
    for name, deps in graph.items():
        unknown = set(deps) - graph.keys()
        if unknown:
            raise TeamError(f"Unknown dependency for {name}: {', '.join(sorted(unknown))}")
    remaining = set(graph)
    while remaining:
        ready = {name for name in remaining if not remaining.intersection(graph[name])}
        if not ready:
            raise TeamError(f"Cyclic dependencies: {', '.join(sorted(remaining))}")
        remaining -= ready


def join_plan(route, plans, max_tasks):
    tasks = {}
    for stream in route["streams"]:
        name = stream["name"]
        for raw in plans[name]["tasks"]:
            task = dict(raw, stream=name)
            task["id"] = f"{name}/{raw['id']}"
            task["depends_on"] = [dep if "/" in dep else f"{name}/{dep}" for dep in raw["depends_on"]]
            for dependency in stream["after"]:
                task["depends_on"].extend(f"{dependency}/{other['id']}" for other in plans[dependency]["tasks"])
            task["depends_on"] = list(dict.fromkeys(task["depends_on"]))
            tasks[task["id"]] = task
    if len(tasks) > max_tasks:
        raise TeamError(f"Plan has {len(tasks)} tasks and the limit is {max_tasks}. Increase it via resume or narrow the brief.")
    assert_acyclic({key: task["depends_on"] for key, task in tasks.items()})
    return tasks


def task_ancestors(tasks):
    graph = {key: task["depends_on"] for key, task in tasks.items()}
    ancestors = {}
    for key in TopologicalSorter(graph).static_order():
        ancestors[key] = set(graph[key]).union(*(ancestors[dep] for dep in graph[key]))
    return ancestors


def writer_overlaps(tasks):
    ancestors = task_ancestors(tasks)
    writers = [key for key, task in tasks.items() if task["mode"] == "write"]
    for left, right in combinations(writers, 2):
        if left in ancestors[right] or right in ancestors[left]:
            continue
        paths = {a if len(a) >= len(b) else b
                 for a in tasks[left]["paths"] for b in tasks[right]["paths"]
                 if a == b or a.startswith(b + "/") or b.startswith(a + "/")}
        if paths:
            yield [left, right], sorted(paths)
