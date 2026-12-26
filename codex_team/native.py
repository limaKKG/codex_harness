from argparse import ArgumentTypeError
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
import asyncio
import json
import os
import shlex
import signal
import subprocess
import sys
import time

from . import TeamError
from .briefing import briefing
from .contracts import assert_acyclic, validate_path
from .git import Worktrees, dirty_paths, git_text, head, safe_scope
from .guide import instructions, root_guide, scoped_guides
from .handoffs import collect_artifacts, dependency_handoffs
from .metrics import native_metrics
from .routing import COMPLEXITIES, PURPOSES, adaptive_tier, infer_purpose
from .scheduler import held_resources, native_can_claim, native_dispatch
from .selection import select_skills, skill_guidance
from .settings import MAX_PARALLEL, MODEL_PROFILES, SLUG, codex_binary, load_settings, parallel_options, project_settings
from .state import State, encode, new_id, state_root


def add_parser(subs):
    parser = subs.add_parser("work", help="Coordinate the host's native subagents through a durable local ledger")
    modes = parser.add_subparsers(dest="work_command", required=True)
    start = modes.add_parser("start")
    brief = start.add_mutually_exclusive_group(required=True)
    brief.add_argument("objective", nargs="?", help="Task for the native team")
    brief.add_argument("--brief")
    start.add_argument("--provider", choices=("codex", "claude", "antigravity"),
                       help="Use the sole installed host, otherwise Codex")
    start.add_argument("--model-profile", choices=(*MODEL_PROFILES, "host"),
                       help="Select from a catalog with auto, or leave all model selection to the host")
    start.add_argument("--catalog", type=Path, help="Use a provider-tagged model inventory for native auto routing")
    start.add_argument("--session-model", help="Choose a listed Antigravity coordinator model")
    parallel_options(start)
    start.add_argument("--max-tasks", type=int, help="Total task budget, independent of concurrent workers")
    launch = modes.add_parser("launch", help="Open an interactive Antigravity session for a native run or assignment")
    launch.add_argument("run_id")
    launch.add_argument("--task", help="Open an active author or reviewer assignment")
    launch.add_argument("--agent", help="Current owner or active reviewer of that task")
    launch.add_argument("--preview", action="store_true", help="Show the session command without launching it")
    plan = modes.add_parser("plan")
    plan.add_argument("run_id")
    plan.add_argument("--file", required=True)
    plan.add_argument("--extend", action="store_true", help="Append discovered tasks without changing existing assignments")
    for name in ("claim", "submit", "review-start", "review", "retry", "repair"):
        action = modes.add_parser(name)
        action.add_argument("run_id")
        action.add_argument("task")
        action.add_argument("--agent", required=True)
        if name == "claim":
            action.add_argument("--briefing", action="store_true",
                                help="Print a concise worker handoff with each guide included once")
        if name in {"claim", "review"}:
            add_reported_route_options(action)
        if name in {"review-start", "review"}:
            action.add_argument("--submission", required=True)
        if name == "submit":
            action.add_argument("--summary", required=True)
            action.add_argument("--artifact", action="append", default=[], metavar="PATH",
                                help="Hand off a regular file from this Git revision. Repeat for multiple files.")
        elif name == "review":
            action.add_argument("--verdict", choices=("pass", "revise"), required=True)
            action.add_argument("--evidence", required=True)
            action.add_argument("--criterion", nargs=2, action="append", default=[], metavar=("N", "EVIDENCE"),
                                help="Link an observation to acceptance item N (1-based). Repeat per item.")
        elif name == "repair":
            action.add_argument("--reason", required=True)
    integrate = modes.add_parser("integrate")
    integrate.add_argument("run_id")
    integrate.add_argument("task")
    check = modes.add_parser("check")
    check.add_argument("run_id")
    finish = modes.add_parser("finish")
    finish.add_argument("run_id")
    finish.add_argument("--agent", required=True)
    finish.add_argument("--head", required=True)
    finish.add_argument("--evidence", required=True)
    add_reported_route_options(finish)
    note = modes.add_parser("note")
    note.add_argument("run_id")
    note.add_argument("--agent", required=True)
    note.add_argument("--text", required=True)
    note.add_argument("--question", action="store_true")
    show = modes.add_parser("show")
    show.add_argument("run_id")
    metrics = modes.add_parser("metrics", help="Summarize observed native task and review timings")
    metrics.add_argument("run_id")
    for action in (plan, show):
        action.add_argument("--compact", action="store_true", help="Only show dispatch status, routes and steering")
        action.add_argument("--host-slots", type=nonnegative_int, metavar="N",
                            help="Free host slots right now. Limits recommendations for this response only.")
        action.add_argument("--reserve-review", type=nonnegative_int, default=0, metavar="N",
                            help="Leave up to N free host slots for submissions awaiting a reviewer.")


def nonnegative_int(value):
    count = int(value)
    if count < 0:
        raise ArgumentTypeError("must be a nonnegative integer")
    return count


def add_reported_route_options(parser):
    parser.add_argument("--model", help="Model reported by the host for this agent")
    parser.add_argument("--effort", help="Reasoning effort reported by the host for this agent")


def bounded(value, name, maximum):
    if not isinstance(value, str) or not value.strip() or "\x00" in value or len(value) > maximum:
        raise TeamError(f"{name} must contain 1–{maximum} characters")
    return value.strip()


def reported_route(args):
    return {field: bounded(value, label, 200)
            for field, label in (("model", "Model ID"), ("effort", "Reasoning effort"))
            if (value := getattr(args, field, None))}


def fingerprint(value):
    return sha256(encode(value).encode("utf-8")).hexdigest()


def checked_tree(cwd):
    entries = []
    for directory, folders, files in os.walk(cwd, followlinks=False):
        folders[:] = sorted(name for name in folders if name != ".git")
        for name in sorted(set(folders + files) - {".git"}):
            path = Path(directory) / name
            if path.is_symlink():
                value = ["symlink", os.readlink(path)]
            elif path.is_file():
                digest = sha256()
                with path.open("rb") as source:
                    while block := source.read(131072):
                        digest.update(block)
                value = [path.stat().st_mode, digest.hexdigest()]
            elif path.is_dir():
                value = ["directory", path.stat().st_mode]
            else:
                raise TeamError(f"Unsupported file in acceptance snapshot: {path}")
            entries.append([path.relative_to(cwd).as_posix(), value])
    return fingerprint(entries)


def inventory(repo, provider, binary=None, snapshot=None):
    if snapshot is not None:
        try:
            with snapshot.open("rb") as stream:
                data = stream.read(1_000_001)
            if len(data) > 1_000_000:
                raise TeamError("Model inventory exceeds 1 MB")
            packet = json.loads(data)
        except (ValueError, RecursionError, OSError) as exc:
            raise TeamError(f"Could not read model inventory: {exc}") from exc
        if not isinstance(packet, dict) or packet.get("provider") != provider or not isinstance(packet.get("models"), list):
            raise TeamError(f"Expected a {provider} inventory with provider and models fields")
        return packet["models"], "snapshot"
    if provider == "antigravity":
        from .antigravity import antigravity_catalog

        return antigravity_catalog(repo), "agy models"
    from .codex import Codex

    async def discover():
        async with Codex(codex_binary(binary), repo) as server:
            return await server.catalog()

    return asyncio.run(discover()), "model/list"


def native_model_route(settings, roles, phase, role, task, attempt=0, *, targets=None):
    from .native_install import provider_settings

    definition = roles.get(role, {})
    fallback = definition.get("tier", "standard")
    tier = adaptive_tier(phase, role, task, attempt=attempt, fallback=fallback)
    if definition.get("status") in {"custom", "invalid"}:
        installed = definition.get("installed") or {}
        return {"tier": tier, "model": installed.get("model"), "effort": installed.get("effort"),
                "source": definition["status"]}
    if targets:
        if "subagent" not in definition:
            tier = settings.get("codex_role_pins", {}).get(role, tier)
        route = {"tier": tier, **targets[tier]}
        if "subagent" in definition:
            route.update(subagent=definition["subagent"], scope="session")
        return route
    _, values = provider_settings(settings, "codex", "", {"tier": tier})
    return {"tier": tier, "model": values["model"], "effort": values["effort"], "source": "adaptive"}


def plan_models(state, task, attempt=0):
    settings = state.get("settings")
    routing = state.get("audit_route") is not None
    if not routing and not settings["run"].get("auto_parallel"):
        return
    role = task["role"]
    if state.get("provider") in ("antigravity", "claude"):
        role = role.replace("-", "_")
    task.setdefault("purpose", infer_purpose(role, task))
    task.setdefault("complexity", "normal")
    if not routing:
        return
    roles = state.get("codex_routes") or state.get("antigravity_routes", {})
    if state.get("provider") == "antigravity" and role not in roles:
        roles[role] = {"subagent": "inherit"}
    targets = state.get("model_routes")
    task["model_plan"] = {
        "attempt": attempt,
        "work": native_model_route(settings, roles, "work", role, task, attempt, targets=targets),
        "review": native_model_route(settings, roles, "review", "team_reviewer", task, attempt, targets=targets),
    }


def validated_plan(value, limit, *, adaptive=False, repair_ids=()):
    if not isinstance(value, dict) or set(value) != {"tasks"} or not isinstance(value["tasks"], list):
        raise TeamError("Plan must contain a tasks array")
    if not 1 <= len(value["tasks"]) <= limit:
        raise TeamError(f"Plan must contain 1–{limit} tasks")
    tasks = {}
    keys = {"id", "role", "title", "mode", "paths", "depends_on", "acceptance"}
    optional = {"skills", "resources", "evidence_mode"}
    if adaptive:
        optional.update({"purpose", "complexity"})
    for task in value["tasks"]:
        if not isinstance(task, dict) or set(task) - optional != keys:
            raise TeamError("Each task needs id, role, title, mode, paths, depends_on and acceptance")
        for field, choices in (("purpose", PURPOSES), ("complexity", COMPLEXITIES)):
            if field in task and task[field] not in choices:
                raise TeamError(f"Task {field} must be one of {', '.join(choices)}")
        for field in ("id", "role"):
            if not isinstance(task[field], str) or not SLUG.fullmatch(task[field]):
                raise TeamError(f"Task {field} must be a lowercase slug")
        name = task["id"]
        if name in tasks:
            raise TeamError(f"Duplicate task: {name}")
        bounded(task["title"], "Task title", 600)
        if not isinstance(task["mode"], str) or task["mode"] not in {"read", "write"}:
            raise TeamError(f"Task {name} mode must be read or write")
        if task.get("evidence_mode", "summary") not in ("summary", "criteria"):
            raise TeamError(f"Task {name} evidence_mode must be summary or criteria")
        for field in ("paths", "depends_on", "acceptance", "resources"):
            items = task.get(field, [])
            if not isinstance(items, list) or any(not isinstance(item, str) for item in items):
                raise TeamError(f"Task {name} {field} must be a string array")
            maximum = MAX_PARALLEL if field == "depends_on" else 64
            if len(items) > maximum or len(items) != len(set(items)):
                raise TeamError(f"Task {name} {field} must have at most {maximum} distinct entries")
        if not task["acceptance"] or (task["mode"] == "write" and not task["paths"]):
            raise TeamError(f"Task {name} needs acceptance criteria and owned paths for writes")
        if any(not SLUG.fullmatch(resource) for resource in task.get("resources", [])):
            raise TeamError(f"Task {name} resources must be lowercase slugs")
        for criterion in task["acceptance"]:
            bounded(criterion, "Acceptance criterion", 2000)
        for path in task["paths"]:
            validate_path(path)
        if "skills" in task and not isinstance(task["skills"], list):
            raise TeamError(f"Task {name} skills must be a string array")
        selected = select_skills(task["title"], requested=task.get("skills"), acceptance=task["acceptance"])
        tasks[name] = {**task, "skills": selected, "skill_source": "explicit" if "skills" in task else "auto",
                       "status": "queued", "attempt": 0, "revision": 0}
    graph = {key: task["depends_on"] for key, task in tasks.items()}
    assert_acyclic(graph)
    # A recorded final repair was appended only after every earlier task
    # integrated. Include that ordering for ownership checks, without expanding
    # the repair's direct inputs or letting a new plan declare its own barrier.
    if repair_ids:
        earlier = []
        for key in graph:
            if key in repair_ids:
                graph[key] = earlier.copy()
            earlier.append(key)

    lineage = {}

    def ancestors(name):
        if name in lineage:
            return lineage[name]
        result = set(graph[name])
        for dep in graph[name]:
            result.update(ancestors(dep))
        lineage[name] = result
        return result

    lineage = {key: ancestors(key) for key in tasks}
    writers = [task for task in tasks.values() if task["mode"] == "write"]
    for index, left in enumerate(writers):
        for right in writers[index + 1:]:
            overlaps = any(a == b or a.startswith(b + "/") or b.startswith(a + "/")
                           for a in left["paths"] for b in right["paths"])
            if overlaps and left["id"] not in lineage[right["id"]] and right["id"] not in lineage[left["id"]]:
                raise TeamError(f"Overlapping writers need an ordered dependency: {left['id']} and {right['id']}")
    return tasks


def save_tasks(state, tasks):
    with state.db:
        state._set("data", "native_tasks", tasks)
        state._set("data", "task_status", {key: task["status"] for key, task in tasks.items()})


def task_for(tasks, name):
    if name not in tasks:
        raise TeamError(f"Unknown task: {name}")
    return tasks[name]


def clean_head(trees):
    if dirty_paths(trees.integration):
        raise TeamError(f"Inspect unexpected integration changes at {trees.integration}")
    return head(trees.integration)


def context(state, repo, task, handoffs):
    nested = scoped_guides(repo, task["base"], task["paths"])
    return {"cwd": task["cwd"], "base": task["base"], "task": task, "dependency_handoffs": handoffs,
            "skill_guidance": task.get("skill_guidance", []),
            "native_agent_id": task["agent"], "project_guide": state.get("project_guide"),
            "scoped_guides": nested, "instructions": instructions(state.get("project_guide"), nested)}


def board(state, host_slots=None, reserve_review=0):
    tasks = state.get("native_tasks", {})
    run = state.get("settings")["run"]
    parallel = run["parallel"]
    ready = [key for key, task in tasks.items() if task["status"] == "queued"
             and all(tasks[dep]["status"] == "integrated" for dep in task["depends_on"])]
    return {**state.summary(), "kind": "native", "provider": state.get("provider"),
            "brief": state.get("request", {}).get("brief"), "ready": ready,
            "parallel": parallel, "max_tasks": run.get("max_tasks"), "board": tasks,
            "dispatch": native_dispatch(tasks, ready, parallel, host_slots, reserve_review,
                                        auto=run.get("auto_parallel", False)),
            **({"model_routes": targets} if (targets := state.get("model_routes")) else {}),
            "checks": state.get("native_checks"), "project_guide": state.get("project_guide"),
            "suggested_skills": state.get("suggested_skills", []),
            "source_packets": state.get("source_packets", []),
            "notes": state.get("native_notes", [])[-30:], "inputs": state.inputs()[-16:]}


def dispatch_summary(result):
    def select(data, fields):
        return {key: data[key] for key in fields if key in data}

    summary = select(result, ("id", "kind", "provider", "status", "phase", "head", "parallel", "max_tasks",
                              "ready", "dispatch", "model_profile", "inventory", "session_route", "auto_parallel",
                              "pending", "inputs", "notes", "audit_route", "native_audit"))
    if "audit_route" not in result and "codex_routes" in result:
        summary["codex_routes"] = result["codex_routes"]
    if result.get("checks"):
        summary["checks"] = select(result["checks"], ("head", "passed"))
    tasks = {}
    for key, task in result["board"].items():
        tasks[key] = select(task, ("role", "title", "mode", "status", "depends_on", "resources", "evidence_mode",
                                   "skills", "agent", "purpose",
                                   "complexity", "model_plan", "claimed_route", "model", "effort", "attempt", "revision"))
        if task.get("review"):
            tasks[key]["review"] = select(task["review"], ("agent", "verdict", "planned", "model", "effort",
                                                          "unmapped_criteria"))
        if task.get("review_start"):
            tasks[key]["review_start"] = select(task["review_start"], ("agent", "revision"))
    return {**summary, "compact": True, "board": tasks}


def start(args, repo):
    from .native_install import default_provider

    brief = bounded(args.brief if args.brief is not None else args.objective, "Brief", 50000)
    provider = args.provider or default_provider(repo)
    overrides = {name: value for name in ("parallel", "max_parallel", "max_tasks")
                 if (value := getattr(args, name)) is not None}
    profile = args.model_profile
    if args.catalog and profile not in (None, "auto"):
        raise TeamError("--catalog requires automatic model selection")
    if provider == "claude":
        if args.catalog or profile not in (None, "host"):
            raise TeamError("Claude Code uses host model selection")
        profile = "host"
    if provider == "antigravity":
        profile = profile or "auto"
        if profile not in ("auto", "host"):
            raise TeamError("Antigravity supports auto and host model selection")
    project = project_settings(repo)
    settings = load_settings(repo, overrides, project=project, model_profile=profile if profile != "host" else None,
                             catalog=bool(args.catalog))
    if (provider == "codex" and profile is None and not args.catalog and "model_profile" not in project and "models" not in project
            and not settings.get("native", {}).get("codex") and not codex_binary(args.codex, required=False)):
        print("Codex CLI unavailable. The native host will select models for this run.", file=sys.stderr)
        profile = "host"
    profile = profile or settings["model_profile"]
    if args.session_model is not None and (provider != "antigravity" or profile != "auto"):
        raise TeamError("--session-model requires Antigravity with automatic routing")
    base = head(repo)
    routes = targets = session = None
    if provider == "codex" and profile != "host":
        from .native_install import codex_role_routes

        routes = codex_role_routes(repo, settings=settings)
    elif provider == "antigravity":
        from .native_install import antigravity_role_routes

        routes = antigravity_role_routes(settings)
    if profile == "auto":
        from .catalog import auto_routes

        models, source = inventory(repo, provider, args.codex, args.catalog)
        targets = auto_routes(settings, models, provider, native=True)
        if provider == "antigravity":
            session = {"tier": "deep", **targets["deep"]}
            if args.session_model is not None:
                if not any(item["model"] == args.session_model and not item.get("hidden")
                           and not item.get("isHidden") for item in models):
                    raise TeamError("Requested Antigravity session model is absent from the inventory")
                session = {"model": args.session_model, "source": "explicit"}
    audit = None
    if profile in ("adaptive", "auto"):
        audit = native_model_route(settings, routes, "audit", "team_reviewer", {}, targets=targets)
    with State(state_root(repo), new_id(), create=True) as state:
        with state.lock():
            state.set("suggested_skills", select_skills(brief))
            for key, value in {"kind": "native", "provider": provider, "request": {"brief": brief},
                               "settings": settings, "base": base, "head": base, "status": "running",
                               "phase": "planning", "project_guide": root_guide(repo), "native_tasks": {},
                               "native_required_checks": settings["run"]["checks"]}.items():
                state.set(key, value)
            state.set("model_profile", profile)
            if routes is not None:
                state.set(f"{provider}_routes", routes)
            if targets:
                state.set("inventory", {"source": source, "count": len(models), "sha256": fingerprint(models)})
                state.set("model_routes", targets)
            if session:
                state.set("session_route", session)
            if audit:
                state.set("audit_route", audit)
            Worktrees(repo, state).start()
            state.event("native_started", provider=provider, head=base)
            return board(state)


def launch_session(args, state, repo):
    from .antigravity import antigravity_binary, antigravity_catalog

    if state.get("provider") != "antigravity" or state.get("status") == "complete":
        raise TeamError("Launch requires an unfinished native Antigravity run")
    if (args.task is None) != (args.agent is None):
        raise TeamError("Supply both --task and --agent for an active assignment")
    cwd = repo
    route = state.get("session_route")
    executable = Path(__file__).resolve().parents[1] / "team"
    show = shlex.join([str(executable), "-C", str(repo), "work", "show", state.run_id])
    prompt = (f"Use the product-team skill to coordinate the existing native Antigravity run. Read `{show}` "
              "for the brief and current state. Use invoke_subagent for independent work within dispatch limits. "
              "Keep this run ID and verify each handoff. Do not start another controller or publish changes.")
    read_only = False
    if args.task is not None:
        task = task_for(state.get("native_tasks", {}), args.task)
        if task["status"] in {"claimed", "revise"} and task["agent"] == args.agent:
            phase, cwd, role = "work", Path(task["cwd"]), task["role"]
            read_only = task["mode"] == "read"
        elif task["status"] == "submitted" and task.get("review_start", {}).get("agent") == args.agent:
            phase, cwd, role = "review", Path(task["submission"]["review_cwd"]), "team_reviewer"
            read_only = True
        else:
            raise TeamError("Claim the task or start its independent review before launching that assignment")
        route = task.get("model_plan", {}).get(phase)
        expected = task["submission"]["candidate_commit"] if phase == "review" else task["base"]
        if head(cwd) != expected or (read_only and dirty_paths(cwd)):
            raise TeamError("Assignment workspace changed since handoff. Inspect it before launch.")
        prompt = (f"Read `{show}` for task {args.task}, role {role}, phase {phase}. Check the pinned project guide, "
                  "scoped AGENTS.md files at the task base, dependency artifacts, skills and acceptance criteria. "
                  "Stay within the assigned paths in this directory. Return evidence to the coordinator. "
                  "Do not change the ledger, commit, publish or delegate.")
    command = ["agy" if args.preview else antigravity_binary()]
    if route:
        model = route["model"]
        if not args.preview and model not in {entry["model"] for entry in antigravity_catalog(repo)}:
            raise TeamError(f"Saved Antigravity model {model!r} is no longer listed. No session launched.")
        command.extend(["--model", model])
    if read_only:
        command.extend(["--mode", "plan"])
    command.extend(["--prompt-interactive", prompt])
    if args.preview:
        print(json.dumps({"cwd": str(cwd), "argv": command, "requested": route}, indent=2))
        return 0
    session = f"task {args.task}" if args.task else "coordinator"
    with state.lock(session=session):
        with state.lock():
            if state.get("status") == "complete" or (args.task and task != state.get("native_tasks").get(args.task)):
                raise TeamError("The assignment changed during model discovery. Check the current run before launch.")
            state.event("session_requested", args.agent or "coordinator", assignment=args.task, requested=route)
            process = subprocess.Popen(command, cwd=cwd)
        with process:
            return process.wait()


def resolved_guidance(state, repo, task):
    guidance = skill_guidance(task.get("skills", []), repo=repo, provider=state.get("provider"))
    for entry in guidance:
        pinned = task.get("claimed_skill_digests", {}).get(entry["name"])
        if pinned and pinned != entry.get("sha256"):
            entry.update(changed_since_claim=True, claim_sha256=pinned)
    return guidance


def claim(args, state, repo, trees, tasks):
    task = task_for(tasks, args.task)
    actor = bounded(args.agent, "Native agent ID", 200)
    task["skill_guidance"] = resolved_guidance(state, repo, task)
    if task["status"] in {"claimed", "revise"} and task.get("agent") == actor:
        reported = reported_route(args)
        if any(task.get(field) not in (None, value) for field, value in reported.items()):
            raise TeamError("Reported model or effort conflicts with this task's existing claim")
        updates = {field: value for field, value in reported.items() if task.get(field) is None}
        if updates:
            task.update(updates)
            save_tasks(state, tasks)
            state.event("native_claim_reported", actor, task=args.task, **updates)
        handoffs = dependency_handoffs(repo, task["base"], tasks, task["depends_on"])
        return context(state, repo, task, handoffs)
    if task["status"] != "queued":
        raise TeamError("Task is already assigned. Resume its owner or use work retry after stopping it.")
    if any(tasks[dep]["status"] != "integrated" for dep in task["depends_on"]):
        raise TeamError("Task dependencies must be integrated before claim")
    owners = held_resources(tasks)
    for name in task.get("resources", []):
        if name in owners:
            raise TeamError(f"Resource {name} is reserved by {owners[name]} until integration or retry")
    run = state.get("settings")["run"]
    if not native_can_claim(tasks, args.task, run["parallel"], auto=run.get("auto_parallel", False)):
        raise TeamError("The configured native task concurrency limit is occupied")
    reported = reported_route(args)
    base = clean_head(trees)
    handoffs = dependency_handoffs(repo, base, tasks, task["depends_on"])
    if task["skill_guidance"]:
        task["claimed_skill_digests"] = {item["name"]: item["sha256"] for item in task["skill_guidance"]}
    suffix = f"native-{task['attempt']}"
    cwd = trees.worker(args.task, base, suffix) if task["mode"] == "write" else trees.snapshot(base, f"{args.task}-{suffix}")
    safe_scope(cwd, task["paths"])
    task.update(agent=actor, base=base, cwd=str(cwd), status="claimed", **reported)
    if "model_plan" in task:
        task["claimed_route"] = task["model_plan"]["work"]
    state.set("native_plan_locked", True)
    participants = set(state.get("native_authors", []))
    state.set("native_authors", sorted(participants | {actor}))
    save_tasks(state, tasks)
    state.set("phase", "execution")
    state.event("native_claimed", actor, task=args.task, skills=task.get("skills", []), model=task.get("model"),
                effort=task.get("effort"), head=base, mode=task["mode"],
                **({"planned": task["model_plan"]["work"]} if "model_plan" in task else {}))
    return context(state, repo, task, handoffs)


def submit(args, state, repo, trees, tasks):
    task = task_for(tasks, args.task)
    if task.get("agent") != args.agent or task["status"] not in {"claimed", "revise", "submitted", "reviewed"}:
        raise TeamError("Only this task's current native owner can submit its work")
    task["skill_guidance"] = resolved_guidance(state, repo, task)
    summary = bounded(args.summary, "Submission evidence summary", 10000)
    cwd = Path(task["cwd"])
    if task["mode"] == "write":
        candidate = trees.seal(cwd, task["paths"], task["base"], f"Native {state.run_id} {args.task}")
    else:
        if head(cwd) != task["base"] or dirty_paths(cwd):
            raise TeamError("Read task changed its snapshot")
        candidate = task["base"]
    artifacts = collect_artifacts(repo, candidate, args.artifact)
    previous = task.get("submission")
    planned = {"model_plan": task["model_plan"]} if "model_plan" in task else {}
    if (previous and git_text(cwd, "rev-parse", previous["candidate_commit"] + "^{tree}")
            == git_text(cwd, "rev-parse", candidate + "^{tree}") and previous["summary"] == summary
            and previous.get("artifacts", []) == artifacts and task["status"] in {"submitted", "reviewed"}):
        return {"task": args.task, "submission": previous["token"],
                "skill_guidance": task["skill_guidance"], **planned, **previous}
    if task["revision"] >= state.get("settings")["run"]["max_revisions"] + 1:
        raise TeamError("The task submission revision allowance is exhausted")
    revision = task["revision"] + 1
    payload = [state.run_id, args.task, revision, candidate, summary]
    if artifacts:
        payload.append(artifacts)
    token = fingerprint(payload)
    review_cwd = trees.snapshot(candidate, f"native-review-{args.task}-{revision}")
    task.update(status="submitted", revision=revision,
                submission={"token": token, "candidate_commit": candidate, "revision": revision,
                            "summary": summary, "author": args.agent, "review_cwd": str(review_cwd),
                            "artifacts": artifacts})
    task.pop("review", None)
    task.pop("review_start", None)
    save_tasks(state, tasks)
    state.event("native_submitted", args.agent, task=args.task, head=candidate, revision=revision)
    return {"task": args.task, **planned, "skill_guidance": task.get("skill_guidance", []),
            "submission": token, "candidate_commit": candidate,
            "revision": revision, "review_cwd": str(review_cwd), "summary": summary, "artifacts": artifacts}


def criterion_evidence(task, args):
    numbers = [str(n) for n in range(1, len(task["acceptance"]) + 1)]
    observations = {}
    for number, text in args.criterion:
        if number not in numbers or number in observations:
            raise TeamError(f"Use distinct --criterion numbers between 1 and {len(numbers)}")
        observations[number] = bounded(text, "Criterion evidence", 2000)
    missing = [n for n in numbers if n not in observations]
    if args.verdict == "pass" and task.get("evidence_mode") == "criteria" and missing:
        raise TeamError("Pass requires --criterion evidence for acceptance items " + ", ".join(missing))
    return {"criterion_evidence": observations, "unmapped_criteria": missing}


def review(args, state, trees, tasks):
    task = task_for(tasks, args.task)
    supplied = task.get("submission")
    actor = bounded(args.agent, "Reviewer native agent ID", 200)
    if task["status"] not in {"submitted", "reviewed"} or not supplied or supplied["token"] != args.submission:
        raise TeamError("Review must identify the exact current submission token")
    if actor == supplied["author"]:
        raise TeamError("A different native agent must independently review this submission")
    if args.work_command == "review-start":
        if task["status"] != "submitted":
            raise TeamError("Only a pending submission can start a review")
        marker = {"agent": actor, "submission": supplied["token"], "revision": task["revision"]}
        if task.get("review_start") != marker:
            task["review_start"] = marker
            state.set("native_reviewers", sorted(set(state.get("native_reviewers", [])) | {actor}))
            save_tasks(state, tasks)
            state.event("native_review_started", actor, task=args.task, revision=task["revision"])
        return {"task": args.task, "status": task["status"], **marker}
    evidence = bounded(args.evidence, "Review evidence", 10000)
    coverage = criterion_evidence(task, args)
    reported = reported_route(args)
    snapshot = trees.snapshot(supplied["candidate_commit"], f"native-review-{args.task}-{task['revision']}")
    candidate = head(snapshot)
    planned = {"planned": task["model_plan"]["review"]} if "model_plan" in task else {}
    task["review"] = {"agent": actor, "verdict": args.verdict, "evidence": evidence,
                      "submission": supplied["token"], "head": candidate, **coverage, **planned, **reported}
    task.pop("review_start", None)
    task["status"] = "reviewed" if args.verdict == "pass" else "revise"
    if task["status"] == "revise" and "model_plan" in task:
        plan_models(state, task, task["model_plan"]["attempt"] + 1)
    state.set("native_reviewers", sorted(set(state.get("native_reviewers", [])) | {actor}))
    save_tasks(state, tasks)
    state.event("native_reviewed", actor, task=args.task, head=candidate, verdict=args.verdict,
                revision=task["revision"], **planned, **reported)
    return {"task": args.task, **task["review"], "status": task["status"],
            **({"model_plan": task["model_plan"]} if "model_plan" in task else {})}


def integrate(args, state, trees, tasks):
    task = task_for(tasks, args.task)
    if task["status"] == "integrated":
        return {"task": args.task, "head": task["integrated_head"], "status": "integrated"}
    supplied, approval = task.get("submission"), task.get("review")
    if (task["status"] != "reviewed" or not supplied or not approval or approval["verdict"] != "pass"
            or approval["submission"] != supplied["token"] or approval["head"] != supplied["candidate_commit"]):
        raise TeamError("Integration requires independent approval of the current immutable submission")
    clean_head(trees)
    trees.snapshot(supplied["candidate_commit"], f"native-review-{args.task}-{task['revision']}")
    if task["mode"] == "write" and supplied["candidate_commit"] != task["base"]:
        if not trees.integrate(supplied["candidate_commit"]):
            task["status"] = "conflict"
            task.pop("review", None)
            save_tasks(state, tasks)
            state.event("native_conflict", task=args.task, head=head(trees.integration))
            raise TeamError("Integration conflicted. Use work retry, then claim and rebuild against the latest integrated head.")
    current = clean_head(trees)
    task.update(status="integrated", integrated_head=current)
    save_tasks(state, tasks)
    state.set("head", current)
    state.set("native_checks", None)
    state.event("native_integrated", supplied["author"], task=args.task, head=current, candidate=supplied["candidate_commit"])
    return {"task": args.task, "head": current, "status": "integrated"}


def retry(args, state, tasks):
    task = task_for(tasks, args.task)
    actor = bounded(args.agent, "Coordinator native agent ID", 200)
    if task["status"] == "integrated":
        raise TeamError("Integrated work is immutable. Start a new run for follow-up work.")
    if task["attempt"] >= state.get("settings")["run"]["max_revisions"]:
        raise TeamError("The task retry allowance is exhausted")
    kept = {key: task[key] for key in ("id", "role", "title", "mode", "paths", "depends_on", "acceptance",
                                       "resources", "evidence_mode", "revision", "skills", "skill_source",
                                       "skill_guidance", "purpose", "complexity") if key in task}
    kept.update(status="queued", attempt=task["attempt"] + 1)
    if "model_plan" in task:
        if "repair_origin" in task:
            kept["repair_origin"] = task["repair_origin"]
        plan_models(state, kept, task["model_plan"]["attempt"] + int(task["status"] != "revise"))
    tasks[args.task] = kept
    save_tasks(state, tasks)
    state.event("native_retried", actor, task=args.task, attempt=kept["attempt"])
    return {"task": args.task, "status": "queued", "attempt": kept["attempt"]}


def repair(args, state, trees, tasks):
    source = task_for(tasks, args.task)
    actor = bounded(args.agent, "Coordinator native agent ID", 200)
    reason = bounded(args.reason, "Repair reason", 10000)
    if any(task["status"] != "integrated" for task in tasks.values()):
        raise TeamError("Integrate all existing tasks before scheduling a final repair")
    repairs = state.get("native_repairs", [])
    settings = state.get("settings")["run"]
    if len(repairs) >= settings["max_revisions"]:
        raise TeamError("The run's final repair allowance is exhausted")
    if len(tasks) >= settings["max_tasks"]:
        raise TeamError("The run's task allowance is exhausted")
    candidate = clean_head(trees)
    proof = state.get("native_checks") or {}
    current = (proof.get("head") == candidate
               and proof.get("commands_digest") == fingerprint(load_settings(trees.repo)["run"]["checks"]))
    trigger = "check_failure" if current and not proof.get("passed") else "audit_defect"
    number = len(repairs) + 1
    suffix = f"-repair-{number}"
    name = source["id"][:40 - len(suffix)] + suffix
    if name in tasks:
        raise TeamError(f"Repair task ID already exists: {name}")
    task = {key: source[key] for key in ("role", "mode", "paths", "acceptance", "skills", "skill_source",
                                         "resources", "evidence_mode", "skill_guidance", "purpose", "complexity")
            if key in source}
    task.update(id=name, title=f"Repair {source['id']}: {reason[:500]}", depends_on=[source["id"]],
                status="queued", attempt=0, revision=0, repair_reason=reason)
    if "model_plan" in source:
        origin = source.get("repair_origin", source["id"])
        task.update(purpose=source["purpose"], complexity=source["complexity"], repair_origin=origin)
        previous = max(item["model_plan"]["attempt"] for item in tasks.values()
                       if item.get("repair_origin", item["id"]) == origin)
        plan_models(state, task, previous + 1)
    tasks[name] = task
    repairs.append({"task": name, "source": source["id"], "head": candidate,
                    "reason": reason, "trigger": trigger, "agent": actor})
    with state.db:
        state._set("data", "native_repairs", repairs)
        state._set("data", "native_checks", None)
        state._set("data", "phase", "repair")
        state._set("data", "native_tasks", tasks)
        state._set("data", "task_status", {key: task["status"] for key, task in tasks.items()})
    state.event("native_repair_planned", actor, task=name, source=source["id"], head=candidate, trigger=trigger)
    return {"task": task, "trigger": trigger, "head": candidate}


def note(args, state):
    actor = bounded(args.agent, "Native agent ID", 200)
    text = bounded(args.text, "Native team note", 4000)
    notes = state.get("native_notes", [])
    item = {"id": len(notes) + 1, "agent": actor, "text": text,
            "question": args.question, "time": time.time()}
    notes.append(item)
    with state.db:
        state._set("data", "native_notes", notes)
        if args.question:
            pending = state.get("pending", [])
            pending.append({"id": f"native-note-{item['id']}", "actor": actor,
                            "prompt": text, "why": "A native team decision needs input", "options": []})
            state._set("data", "pending", pending)
    state.event("native_question" if args.question else "native_note", actor, note=item["id"])
    return item


def run_checks(state, repo, trees, tasks):
    if not tasks or any(task["status"] != "integrated" for task in tasks.values()):
        raise TeamError("All planned tasks must be integrated before final checks")
    config = load_settings(repo)["run"]
    commands = config["checks"]
    if not commands and any(task["mode"] == "write" for task in tasks.values()):
        raise TeamError("Configure executable run.checks in .codex-team/team.toml before accepting write work")
    preserve_checks(state, commands)
    state.set("native_required_checks", commands)
    candidate = clean_head(trees)
    audit_name = f"native-check-{time.time_ns()}"
    checked = trees.snapshot(candidate, audit_name)
    receipts = []
    state.set("phase", "verification")
    state.set("native_checks", None)
    for index, argv in enumerate(commands, 1):
        log = state.path / "logs" / "native-checks" / candidate / f"{time.time_ns()}-{index}.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        state.event("native_check_started", head=candidate, index=index)
        started = time.monotonic()
        kind, code = "completed", 127
        with log.open("wb") as output:
            try:
                scratch = log.parent / (log.stem + "-artifacts")
                scratch.mkdir()
                environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CODEX_TEAM_ARTIFACTS=str(scratch))
                child = subprocess.Popen(argv, cwd=checked, env=environment, stdin=subprocess.DEVNULL,
                                         stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
                try:
                    code = child.wait(timeout=config["check_timeout"])
                    if code < 0:
                        kind = "signal"
                except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
                    if isinstance(exc, KeyboardInterrupt):
                        raise
                    kind, code = "timeout", 124
                finally:
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    child.wait()
            except OSError as exc:
                output.write(str(exc).encode("utf-8"))
                kind = "launch_error"
        with log.open("rb") as output:
            output.seek(max(0, log.stat().st_size - 4000))
            tail = output.read().decode("utf-8", errors="replace")
        if head(checked) != candidate or dirty_paths(checked):
            kind, code = "modified_worktree", 125
        receipt = {"argv": argv, "head": candidate, "kind": kind, "exit": code, "log": str(log),
                   "tail": tail, "duration_ms": round((time.monotonic() - started) * 1000)}
        receipts.append(receipt)
        state.event("native_check_completed", head=candidate, index=index, status=kind, exit_code=code)
        if code:
            break
    proof = {**({"audit_route": state.get("audit_route")} if state.get("audit_route") else {}),
             "head": candidate, "audit_cwd": str(checked), "audit_name": audit_name,
             "working_tree_digest": checked_tree(checked),
             "commands_digest": fingerprint(commands), "receipts": receipts,
             "passed": len(receipts) == len(commands) and all(r["exit"] == 0 and r["kind"] == "completed" for r in receipts)}
    state.set("native_checks", proof)
    return proof


def preserve_checks(state, commands):
    required = state.get("native_required_checks")
    if required is None:
        required = state.get("settings")["run"]["checks"]
        previous = state.get("native_checks")
        if previous and previous["commands_digest"] != fingerprint(commands):
            raise TeamError("Restore the previous acceptance commands before continuing this legacy run")
    cursor = 0
    for command in commands:
        if cursor < len(required) and command == required[cursor]:
            cursor += 1
    if cursor != len(required):
        raise TeamError("Acceptance commands cannot be removed, replaced or reordered within a run. Restore them; additional checks may be added.")


def finish(args, state, repo, trees, tasks):
    actor = bounded(args.agent, "Auditor native agent ID", 200)
    evidence = bounded(args.evidence, "Final audit evidence", 10000)
    reported = reported_route(args)
    if not tasks or any(task["status"] != "integrated" for task in tasks.values()):
        raise TeamError("All planned tasks require independent review and integration")
    if actor in set(state.get("native_authors", [])) | set(state.get("native_reviewers", [])):
        raise TeamError("The final auditor must be independent of task authors and reviewers")
    candidate = clean_head(trees)
    if args.head != candidate:
        raise TeamError("The final auditor must identify the exact current delivery HEAD")
    if state.get("pending", []):
        raise TeamError("Resolve the native team's pending questions before finish")
    commands = load_settings(repo)["run"]["checks"]
    if not commands and any(task["mode"] == "write" for task in tasks.values()):
        raise TeamError("Write work requires configured executable run.checks")
    preserve_checks(state, commands)
    proof = state.get("native_checks")
    if (not proof or not proof["passed"] or proof["head"] != candidate
            or proof["commands_digest"] != fingerprint(commands) or "working_tree_digest" not in proof):
        raise TeamError("Run work check against the current commit and current configured commands before finish")
    checked = trees.snapshot(candidate, proof["audit_name"])
    if checked_tree(checked) != proof["working_tree_digest"]:
        raise TeamError("The tested runtime files changed after verification. Run work check again.")
    report = state.path / "delivery.md"
    lines = ["# Native team delivery", "", state.get("request")["brief"], "", f"Commit {candidate}", "", evidence]
    for key, task in tasks.items():
        lines.extend(["", f"## {key}", "", task["submission"]["summary"], "", task["review"]["evidence"]])
        linked = task["review"].get("criterion_evidence", {})
        for number, criterion in enumerate(task["acceptance"], 1):
            observation = linked.get(str(number), "No separate observation recorded")
            lines.extend(["", f"{number}. {criterion}", f"   {observation}"])
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    state.set("head", candidate)
    state.set("result", {"summary": evidence, "evidence": [receipt["log"] for receipt in proof["receipts"]], "remaining": []})
    state.set("verification", {"head": candidate, "report": str(report), "lanes": [],
                               "configured_checks": proof["receipts"],
                               "audit": {"agent": actor, "verdict": "pass", "evidence": evidence, **reported}})
    state.set("report", str(report))
    paths = git_text(trees.integration, "diff", "--name-only", trees.base, candidate).splitlines()
    state.set("artifacts", [{"name": name, "path": str(trees.integration / name)} for name in paths
                             if (trees.integration / name).is_file()])
    state.set("status", "complete")
    state.set("phase", "complete")
    state.event("native_finished", actor, head=candidate, **reported)
    return board(state)


def command(args, repo):
    if getattr(args, "reserve_review", 0) and args.host_slots is None:
        raise TeamError("--reserve-review requires --host-slots with current free host capacity")
    if args.work_command == "start":
        result = start(args, repo)
    else:
        with State(state_root(repo), args.run_id) as state:
            if state.get("kind") != "native":
                raise TeamError("This run uses the app-server lifecycle. Choose a native work run.")
            if args.work_command == "launch":
                return launch_session(args, state, repo)
            if args.work_command == "show":
                result = board(state, args.host_slots, args.reserve_review)
            elif args.work_command == "metrics":
                result = native_metrics(state)
            else:
                protect = state.get("provider") == "antigravity" and args.work_command in {
                    "submit", "review-start", "review", "integrate", "retry",
                }
                guard = state.lock(session=f"task {args.task}") if protect else nullcontext()
                with guard, state.lock():
                    if state.get("status") == "complete":
                        raise TeamError("This run is complete. Start a new run for further work.")
                    trees = Worktrees(repo, state)
                    trees.start()
                    tasks = state.get("native_tasks", {})
                    if args.work_command == "plan":
                        if state.get("native_plan_locked") and not args.extend:
                            raise TeamError("Existing tasks are immutable after the first claim; use plan --extend for new work")
                        try:
                            raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
                            plan = json.loads(raw)
                            if args.extend:
                                if (not isinstance(plan, dict) or set(plan) != {"tasks"}
                                        or not isinstance(plan["tasks"], list) or not plan["tasks"]):
                                    raise TeamError("An extension needs a nonempty tasks array")
                                keys = ("id", "role", "title", "mode", "paths", "depends_on", "acceptance")
                                existing = [{key: task[key] for key in keys} for task in tasks.values()]
                                plan = {"tasks": existing + plan["tasks"]}
                            updated = validated_plan(
                                plan, state.get("settings")["run"]["max_tasks"],
                                adaptive=bool(state.get("audit_route") or state.get("settings")["run"].get("auto_parallel")),
                                repair_ids={item["task"] for item in state.get("native_repairs", [])},
                            )
                            for name, task in updated.items():
                                if args.extend and name in tasks:
                                    continue
                                if len(updated) == 1 and task["skill_source"] == "auto" and not task["skills"]:
                                    task["skills"] = state.get("suggested_skills", [])
                                plan_models(state, task)
                                task["skill_guidance"] = skill_guidance(
                                    task["skills"], repo=repo, provider=state.get("provider"))
                            tasks = {**updated, **tasks} if args.extend else updated
                        except (OSError, ValueError) as exc:
                            raise TeamError(f"Could not read task plan: {exc}") from exc
                        save_tasks(state, tasks)
                        state.set("native_checks", None)
                        state.set("active_streams", sorted({task["role"] for task in tasks.values()}))
                        state.event("native_planned", tasks=len(tasks), extended=args.extend)
                        result = board(state, args.host_slots, args.reserve_review)
                    elif args.work_command == "claim":
                        result = claim(args, state, repo, trees, tasks)
                        if args.briefing:
                            result = briefing(result)
                    elif args.work_command == "submit":
                        result = submit(args, state, repo, trees, tasks)
                    elif args.work_command in {"review-start", "review"}:
                        result = review(args, state, trees, tasks)
                    elif args.work_command == "integrate":
                        result = integrate(args, state, trees, tasks)
                    elif args.work_command == "retry":
                        result = retry(args, state, tasks)
                    elif args.work_command == "repair":
                        result = repair(args, state, trees, tasks)
                    elif args.work_command == "note":
                        result = note(args, state)
                    elif args.work_command == "check":
                        result = run_checks(state, repo, trees, tasks)
                    elif args.work_command == "finish":
                        result = finish(args, state, repo, trees, tasks)
                    else:
                        raise TeamError("Unknown native work command")
    if getattr(args, "compact", False):
        print(encode(dispatch_summary(result)))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if args.work_command == "check" and not result["passed"] else 0
