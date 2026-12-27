from argparse import ArgumentParser
from pathlib import Path
import asyncio
import json
import subprocess
import sys
import shutil

from . import TeamError, VERSION
from .git import Worktrees, dirty_paths, head, repo_root
from .guide import root_guide, sync_guide
from .install import install, package
from . import architecture, capabilities, evaluation, native, release_check, research, verify
from .native_install import codex_role_routes, install_native, native_project_settings
from .project import add_sources, guide_health, project_context, refresh_context
from .quality import retry_epoch
from .runner import Runner
from .settings import (
    MODEL_PROFILES, ROLES, STREAMS, allowed_streams, apply_limits, codex_binary, load_settings, model_routes,
    parallel_options, project_settings,
)
from .state import RunBusy, State, list_runs, new_id, state_root
from .viewer import serve, trace


def print_json(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def print_status(state):
    data = state.summary()
    print(f"{data['id']}  {data['status']}  [{data['phase'] or 'queued'}]")
    if mission := data.get("mission"):
        print(f"Areas     {len(mission['areas'])}  Waves {mission['integrated']}/{mission['waves']}  "
              f"Open {len(mission['open'])}  Goal review {mission['goal_review']}  Audit {mission['audit']}")
        for task in mission["open"]:
            print(f"  {task['priority']}  {task['id']}  {task['role']}  {task['brief'][:100]}")
    if data["streams"]:
        print("Streams   " + ", ".join(data["streams"]))
    if data["branch"]:
        print("Branch    " + data["branch"])
    if data["head"]:
        print("Commit    " + data["head"])
    if guide := data["project_guide"]:
        print(f"Guide     {guide['path']}  {guide['sha256'][:12]}")
    if data["tasks"]:
        for name, status in data["tasks"].items():
            print(f"  {status:<10} {name}")
    for agent in data["agents"]:
        if agent["agent"]:
            print(f"Agent     {agent['agent']}  {agent['role']}  {agent['task']}  {agent['status']}")
    if data["usage"]:
        print(f"Tokens    {data['usage'].get('totalTokens', 0):,} "
              f"({data['usage'].get('cachedInputTokens', 0):,} cached input)")
    if data["summary"]:
        print("\n" + data["summary"])
    if data["status"] == "failed":
        print("\n" + (state.get("error") or "Run stopped; see its trace."))
    for index, question in enumerate(data["pending"], 1):
        print(f"\n{index}. {question['prompt']}  [{question['actor']}]")
        if question["why"]:
            print("   " + question["why"])
        if question["options"]:
            print("   Options   " + " | ".join(question["options"]))
    if report := state.get("report"):
        print(f"Report    {report}")
    if data["quality"] == "max" and (verification := data["verification"]):
        print(f"Checks    {verification['passed']}/{verification['total']} QA probes "
              f"on {verification['head'][:12]}")
        if verification["report"]:
            print(f"Evidence  {verification['report']}")
    for artifact in data["artifacts"]:
        print("Artifact  " + artifact["path"])
    print("State     " + data["state"])


def event_line(event):
    kind, actor, data = event["kind"], event["actor"], event["data"]
    if kind == "phase":
        return f"Phase  {data['phase']}"
    if kind == "turn_start":
        effort = f"/{data['effort']}" if data.get("effort") else ""
        return f"Agent  {actor}  {data['model']}{effort}"
    if kind == "writer_overlap":
        return "Warning  " + data["message"]
    if kind == "model_rerouted":
        return f"Model rerouted  {actor}  {data['from_model']} → {data['to_model']}"
    if kind in {"task_integrated", "revision_requested", "merge_conflict", "task_failed"}:
        return f"{kind.replace('_', ' ').capitalize()}  {actor}"
    if kind == "command_end":
        return f"Check  {actor} {data['index']}  exit {data['exit_code']}"
    if kind == "qa_probe_end":
        outcome = data.get("verdict") or data["status"]
        if data.get("expectation") == "regression" and data["phase"] == "baseline" and outcome == "pass":
            outcome = "regression reproduced"
        return f"QA  {actor} {data['phase']}/{data['check']}  {outcome} (exit {data['exit_code']})"
    if kind == "qa_audit":
        return f"QA audit  {data['verdict']}  {data['head'][:12]}"
    if kind == "repair_dispatched":
        return "Repair  " + ", ".join(data["targets"])
    return None


async def drive(state, repo):
    events = state.events()
    cursor = events[-1]["seq"] if events else 0
    runner = asyncio.create_task(Runner(state, repo).run())
    while True:
        done, _ = await asyncio.wait({runner}, timeout=0.5)
        for event in state.events(cursor):
            cursor = event["seq"]
            if line := event_line(event):
                print(line, flush=True)
        if done:
            await runner
            return


def continuation(state, overrides, retry_qa):
    settings = state.get("settings")
    epoch = None
    if retry_qa:
        if (state.get("kind") == "native" or state.get("status") not in {"failed", "paused"}
                or settings["run"].get("quality") != "max"):
            raise TeamError("--retry-qa requires a failed or paused max-quality controller run")
        epoch = retry_epoch(state) + 1
    if overrides:
        apply_limits(settings["run"], overrides)
    return settings, epoch


def run_loop(state, repo, non_interactive, limit_overrides=None, binary=None, *, retry_qa=False):
    with state.lock():
        settings, epoch = continuation(state, limit_overrides, retry_qa)
        if limit_overrides:
            state.set("settings", settings)
        if binary:
            state.set("binary", binary)
        if retry_qa:
            state.set("qa_retry_epoch", epoch)
            state.event("qa_retry_requested", retry_epoch=epoch)
        while True:
            if state.get("status") != "complete":
                if state.get("project_guide") is None:
                    state.set("project_guide", root_guide(repo))
                state.set("pending", [])
                state.set("error", None)
                asyncio.run(drive(state, repo))
            print_status(state)
            status = state.get("status")
            if status == "complete":
                return 0
            if status != "waiting":
                return 1
            if non_interactive or not sys.stdin.isatty():
                print(f"Continue this run with: team answer {state.run_id} 'your answer'")
                return 20
            try:
                answer = input("\nAnswer or press Enter to leave this run waiting.\n> ").strip()
            except EOFError:
                return 20
            if not answer:
                return 20
            state.input(answer, answer=True)


def doctor(args, directory):
    from .antigravity import antigravity_binary
    from .catalog import auto_routes

    provider = args.provider or "codex"
    profile = args.model_profile
    if provider == "antigravity" or args.catalog:
        if profile not in ("auto", None):
            raise TeamError("Use the auto model profile with Antigravity or a model inventory")
        if provider == "antigravity":
            profile = "auto"
    settings = load_settings(directory, model_profile=profile, catalog=bool(args.catalog))
    models, source = native.inventory(directory, provider, args.codex, args.catalog)
    if settings.get("model_profile") == "auto":
        routes = auto_routes(settings, models, provider, native=args.native or provider == "antigravity")
    else:
        routes = model_routes(settings, models)
    info = {}
    if args.catalog is None:
        binary = antigravity_binary() if provider == "antigravity" else codex_binary(args.codex)
        try:
            version = subprocess.check_output([binary, "--version"], text=True, timeout=10).strip()
        except subprocess.SubprocessError as exc:
            raise TeamError(f"Could not read {provider} version: {exc}") from exc
        info.update(binary=binary, version=version)
    print_json({**info, "provider": provider, "source": source, "model_profile": settings.get("model_profile"),
                "parallel": settings["run"]["parallel"], "auto_parallel": settings["run"].get("auto_parallel", False),
                "routes": routes, "catalog": [item["model"] for item in models],
                "models": [{key: item[key] for key in ("model", "displayName", "supportedReasoningEfforts",
                            "defaultReasoningEffort", "inputModalities", "hidden", "isHidden", "isDefault") if key in item}
                           for item in models]})


def native_doctor(directory):
    from .antigravity import antigravity_binary
    from .native_install import antigravity_role_routes, default_provider

    runtimes = {}
    for name, resolve in (("codex", codex_binary), ("claude", lambda: shutil.which("claude")),
                          ("antigravity", antigravity_binary)):
        try:
            binary = resolve()
            version = subprocess.check_output([binary, "--version"], text=True, timeout=15).strip() if binary else None
            runtimes[name] = {"binary": binary, "version": version}
        except (TeamError, OSError, subprocess.SubprocessError) as exc:
            runtimes[name] = {"error": str(exc)}
    roles = {provider: sorted(path.name for path in (directory / f".{provider}" / "agents").glob("team*"))
             for provider in ("codex", "claude")}
    roles["antigravity"] = sorted(path.name for path in (directory / ".agents/agents").glob("team*.md"))
    settings, _, _ = native_project_settings(directory)
    print_json({"runtimes": runtimes, "definitions": roles, "default_provider": default_provider(directory),
                "models": settings.get("native", {}), "model_profile": settings.get("model_profile"),
                "parallel": settings["run"]["parallel"], "auto_parallel": settings["run"].get("auto_parallel", False),
                "codex_routes": codex_role_routes(directory, settings=settings),
                "antigravity_routes": antigravity_role_routes(settings),
                "visibility": "Native agents appear when the host spawns them in the current session.",
                "next": "Start a fresh trusted project session. Check Codex /subagents or Claude or Antigravity /agents."})


def options(parser):
    parallel_options(parser)
    parser.add_argument("--max-waves", type=int, help="SOTA limit on successive rounds of execution")
    parser.add_argument("--max-tasks", type=int, help="Total task budget, independent of concurrent workers")
    parser.add_argument("--max-turns", type=int, help="Turn budget for the run")
    parser.add_argument("--max-tokens", type=int, help="Token budget for the run")
    parser.add_argument("--max-revisions", type=int)
    parser.add_argument("--non-interactive", action="store_true")


def limits(args):
    result = {}
    for name in ("parallel", "max_parallel", "max_waves", "max_tasks", "max_turns", "max_tokens", "max_revisions"):
        value = getattr(args, name)
        if value is not None:
            minimum = 0 if name == "max_revisions" else 1
            if value != "auto" and value < minimum:
                raise TeamError(f"Invalid --{name.replace('_', '-')}: {value}")
            result[name] = value
    return result


def read_text(value, file=None):
    if file is not None and value is not None:
        raise TeamError("Provide text or --file")
    if file is not None:
        result = Path(file).read_text(encoding="utf-8")
    elif value == "-":
        result = sys.stdin.read()
    else:
        result = value or ""
    if not result.strip() or len(result) > 50_000:
        raise TeamError("Provide 1 to 50,000 characters of input")
    return result.strip()


def parser():
    top = ArgumentParser(prog="team", description="Run a local Codex team against a Git snapshot.")
    top.add_argument("--version", action="version", version=VERSION)
    top.add_argument("-C", "--repo", type=Path, default=Path.cwd(), help="Repository directory")
    top.add_argument("--codex", help="Explicit Codex executable")
    subs = top.add_subparsers(dest="command", required=True)
    start = subs.add_parser("run", help="Route, staff, execute, and verify a task")
    start.add_argument("brief", nargs="?")
    start.add_argument("--file", help="Read the brief from a UTF-8 file")
    start.add_argument("--sota", action="store_true", help="Run a persistent product team for each goal area")
    start.add_argument("--teams", type=int, help="Number of product areas in SOTA mode (1–32, automatic up to 10)")
    start.add_argument("--background", action="store_true", help="Detach a SOTA run and log locally")
    start.add_argument("--batch", type=Path, help="Run explicit assignments from a batch manifest")
    start.add_argument("--profile", help="Use a configured stream allowlist")
    start.add_argument("--model-profile", choices=MODEL_PROFILES, help="Override the project model strategy for this run")
    start.add_argument("--quality", choices=("standard", "max"),
                       help="Add independent executable QA and an adversarial acceptance review")
    start.add_argument("--streams", help="Use exactly these comma-separated streams")
    start.add_argument("--plan", action="store_true", help="Produce a read-only plan or research")
    start.add_argument("--council", choices=("auto", "always", "never"), default="auto")
    start.add_argument("--review-design", action="store_true", help="Ask for feedback on the design artifacts")
    start.add_argument("--release", action="store_true", help="Run configured release commands after acceptance")
    start.add_argument("--trace-content", action="store_true", help="Capture bounded tool content locally")
    options(start)
    resume = subs.add_parser("resume", help="Continue the same run and saved agent threads")
    resume.add_argument("run_id")
    resume.add_argument("--background", action="store_true", help="Detach a saved SOTA run and log locally")
    resume.add_argument("--retry-qa", action="store_true",
                        help="After repairing the environment, retry unavailable independent QA checks")
    options(resume)
    answer = subs.add_parser("answer", help="Answer a checkpoint and continue the same run")
    answer.add_argument("run_id")
    answer.add_argument("text", nargs="?")
    answer.add_argument("--file")
    answer.add_argument("--queue", action="store_true", help="Save the answer for a later resume")
    answer.add_argument("--non-interactive", action="store_true")
    steer = subs.add_parser("steer", help="Queue context for subsequent turns in an active run")
    steer.add_argument("run_id")
    steer.add_argument("text", nargs="?")
    steer.add_argument("--file")
    pause = subs.add_parser("pause", help="Ask a SOTA run to pause at a safe boundary")
    pause.add_argument("run_id")
    status = subs.add_parser("status", help="Inspect a run")
    status.add_argument("run_id", nargs="?")
    status.add_argument("--json", action="store_true")
    subs.add_parser("list", help="List runs for this Git working tree")
    health = subs.add_parser("doctor", help="Discover runtime and model availability")
    health.add_argument("--native", action="store_true", help="Inspect native runtimes or include native auto overrides")
    health.add_argument("--provider", choices=("codex", "antigravity"))
    health.add_argument("--model-profile", choices=MODEL_PROFILES)
    health.add_argument("--catalog", type=Path, help="Preview automatic routing from a provider-tagged inventory")
    native.add_parser(subs)
    evaluation.add_parser(subs)
    release_check.add_parser(subs)
    verify.add_parser(subs)
    architecture.add_parser(subs)
    research.add_parser(subs)
    capabilities.add_parser(subs)
    context = subs.add_parser("context", help="Discover project references, check commands and source drift")
    context.add_argument("--refresh", action="store_true", help="Save the current project context fingerprint")
    sources = subs.add_parser("sources", help="Record attributed web research in a saved run")
    source_modes = sources.add_subparsers(dest="sources_command", required=True)
    source_add = source_modes.add_parser("add")
    source_add.add_argument("run_id")
    source_add.add_argument("--file", required=True)
    source_add.add_argument("--agent", default="coordinator")
    source_show = source_modes.add_parser("show")
    source_show.add_argument("run_id")
    roles = subs.add_parser("roster", help="List team streams, leads and specialists")
    roles.add_argument("--json", action="store_true")
    guide = subs.add_parser("guide", help="Inspect or sync the repository's AGENTS.md")
    guide_mode = guide.add_mutually_exclusive_group()
    guide_mode.add_argument("--run", help="Show the guide pinned to a saved run")
    guide_mode.add_argument("--sync", action="store_true", help="Refresh the Codex Team section in the active guide")
    guide_mode.add_argument("--check", action="store_true", help="Check guide links and changed context sources")
    guide.add_argument("--json", action="store_true")
    apply = subs.add_parser("apply", help="Fast-forward the original checkout to a completed result")
    apply.add_argument("run_id")
    show_trace = subs.add_parser("trace", help="Print a local metadata trace")
    show_trace.add_argument("run_id")
    show_trace.add_argument("--format", choices=("jsonl", "chrome"), default="jsonl")
    show_trace.add_argument("--details", action="store_true", help="Include captured tool content")
    viewer = subs.add_parser("dashboard", help="Serve the live local run dashboard")
    viewer.add_argument("--port", type=int, default=8765)
    viewer.add_argument("--details", action="store_true", help="Show captured tool content")
    installer = subs.add_parser("install", help="Install the launcher, native roles and workflow")
    installer.add_argument("directory", type=Path, nargs="?")
    installer.add_argument("--upgrade", action="store_true", help="Replace the managed local launcher and preserve project settings")
    installer.add_argument("--host", choices=("both", "all", "codex", "claude", "antigravity"), default="both",
                           help="both installs Codex and Claude, all includes Antigravity")
    installer.add_argument("--model-profile", choices=MODEL_PROFILES,
                           help="Save a project model profile for native Codex and the controller")
    installer.add_argument("--json", action="store_true")
    pack = subs.add_parser("package", help="Build a portable local archive")
    pack.add_argument("--output", type=Path, required=True)
    return top


def detach(state, repo, *, binary=None, overrides=None, retry_qa=False):
    if not (state.get("request") or {}).get("sota") or state.get("status") == "complete":
        raise TeamError("Background execution requires an unfinished SOTA run")
    cmd = [sys.executable, "-u", str(Path(__file__).resolve().parents[1] / "team"), "-C", str(repo)]
    if binary:
        cmd.extend(["--codex", binary])
    cmd.extend(["resume", state.run_id, "--non-interactive"])
    if retry_qa:
        cmd.append("--retry-qa")
    for field, value in (overrides or {}).items():
        cmd.extend(["--" + field.replace("_", "-"), str(value)])
    log = state.path / "controller.log"
    with state.lock(), log.open("ab") as output:
        continuation(state, overrides, retry_qa)
        child = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                                 start_new_session=True)
    state.event("background", pid=child.pid)
    print(f"Started controller {child.pid}  {log}")
    return 0


def start_run(args, repo, root):
    brief = read_text(args.brief, args.file)
    overrides = limits(args)
    if args.quality:
        overrides["quality"] = args.quality
    project = project_settings(repo)
    if args.sota:
        if args.batch is not None or args.council != "auto":
            raise TeamError("SOTA defines its own rolling plan and coordination. Omit --batch and --council.")
        if args.teams is not None and not 1 <= args.teams <= 32:
            raise TeamError("--teams requires 1 to 32 product areas")
        custom = project.get("run", {})
        if not isinstance(custom, dict):
            raise TeamError("Project configuration [run] must be a table")
        for field, value in (("max_waves", 8), ("max_tasks", 80), ("max_turns", 320), ("max_tokens", 4000000)):
            if field not in custom:
                overrides.setdefault(field, value)
        if not any(k in overrides or k in custom for k in ("parallel", "max_parallel")):
            overrides["max_parallel"] = 48
    elif args.teams is not None or args.background or args.max_waves is not None:
        raise TeamError("--teams, --background and --max-waves require --sota")
    settings = load_settings(repo, overrides, project=project, model_profile=args.model_profile)
    if args.sota:
        waves = settings["run"]["max_waves"]
        if type(waves) is not int or waves < 1:
            raise TeamError("run.max_waves must be a positive integer")
        if args.release and not settings["run"]["checks"] and settings["run"]["quality"] != "max":
            raise TeamError("SOTA releases need configured run.checks or --quality max")
    if args.trace_content:
        settings["run"]["trace_content"] = True
    profile = args.profile or settings["run"]["profile"]
    explicit = [name.strip() for name in args.streams.split(",")] if args.streams is not None else []
    allowed = allowed_streams(settings, profile, explicit)
    request = {
        "brief": brief, "profile": profile, "allowed": allowed, "explicit": explicit, "plan": args.plan,
        "council": args.council, "design_review": args.review_design, "release": args.release,
    }
    if args.sota:
        request["sota"] = {"teams": args.teams}
    if args.batch is not None:
        if args.council == "always" or args.review_design:
            raise TeamError("--batch cannot be combined with --council always or --review-design")
        from .batch import load_batch

        batch = load_batch(args.batch, brief=brief, allowed=allowed, planning=args.plan, options=settings["run"],
                           auto_models=settings.get("model_profile") == "auto")
        if explicit and set(explicit) != {stream["name"] for stream in batch["terms"]["streams"]}:
            raise TeamError("--streams must match the stream in the batch manifest")
        request["batch"] = batch
    if args.review_design and (args.plan or "design" not in allowed):
        raise TeamError("Design review needs an eligible design stream and writable delivery mode")
    if args.release and (args.plan or not settings["run"]["release"]):
        raise TeamError("--release requires a delivery run with configured run.release commands")
    try:
        base = head(repo)
    except TeamError as exc:
        raise TeamError("Create an initial Git commit so the team can work from a reproducible snapshot") from exc
    binary = codex_binary(args.codex)
    guide = root_guide(repo)
    with State(root, new_id(), create=True) as state:
        state.set("base", base)
        state.set("status", "queued")
        state.set("binary", binary)
        state.set("settings", settings)
        state.set("project_guide", guide)
        state.set("request", request)
        state.event("created", base=base, profile=profile, quality=settings["run"]["quality"])
        print(f"Run    {state.run_id}  from {base[:12]}", flush=True)
        dirty = [name for name in dirty_paths(repo) if not name.startswith((".codex-team/", ".agents/skills/product-team/"))]
        if dirty:
            print("The worktrees start from committed HEAD. Current working-tree changes stay in your checkout.", flush=True)
        if args.background:
            return detach(state, repo)
        return run_loop(state, repo, args.non_interactive)


def command(args):
    directory = args.repo.expanduser().resolve()
    if args.command == "install":
        destination = (args.directory or directory).expanduser().resolve()
        native_project_settings(destination, args.model_profile)
        launcher = install(destination, upgrade=args.upgrade, codex_skill=args.host != "claude")
        hosts = {"both": ("codex", "claude"), "all": ("codex", "claude", "antigravity")}.get(args.host, (args.host,))
        adapters = install_native(destination, providers=hosts, upgrade=args.upgrade,
                                  model_profile=args.model_profile)
        refresh_context(destination)
        if args.json:
            print_json({"launcher": str(launcher), "native": adapters})
        else:
            print(launcher)
            for warning in adapters["warnings"]:
                print(warning, file=sys.stderr)
        return 0
    if args.command == "package":
        print(package(args.output.expanduser().resolve()))
        return 0
    if args.command == "capabilities":
        return capabilities.command(args)
    if args.command == "doctor":
        if args.native and not (args.provider or args.model_profile or args.catalog):
            native_doctor(directory)
        else:
            doctor(args, directory)
        return 0
    if args.command == "roster":
        if args.json:
            print_json({"streams": STREAMS, "roles": ROLES})
        else:
            for name, stream in STREAMS.items():
                print(f"{name:<14} {stream['lead']}  |  {', '.join(stream['specialists'])}")
        return 0
    repo = repo_root(directory)
    root = state_root(repo)
    if args.command == "work":
        return native.command(args, repo)
    if args.command == "benchmark":
        return evaluation.command(args, repo)
    if args.command == "release-check":
        return release_check.command(args, repo)
    if args.command == "verify":
        return verify.command(args, repo)
    if args.command == "architecture":
        return architecture.command(args, repo)
    if args.command == "research":
        return research.command(args, repo)
    if args.command == "context":
        print_json(refresh_context(repo) if args.refresh else project_context(repo))
        return 0
    if args.command == "sources":
        if args.sources_command == "add":
            try:
                raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
                if len(raw) > 1_000_000:
                    raise TeamError("Source packet exceeds 1 MB")
                value = json.loads(raw)
            except ValueError as exc:
                raise TeamError(f"Could not read source packet: {exc}") from exc
            print_json(add_sources(repo, args.run_id, value, args.agent))
        else:
            with State(root, args.run_id) as state:
                print_json(state.get("source_packets", []))
        return 0
    if args.command == "guide":
        if args.check:
            result = guide_health(repo)
            print_json(result)
            return 0 if result["ok"] else 1
        if args.run:
            with State(root, args.run) as state:
                guide = state.get("project_guide")
            if guide is None:
                raise TeamError("This run predates guide capture")
        elif args.sync:
            guide = sync_guide(repo, load_settings(repo)["run"])
        else:
            guide = root_guide(repo)
        if args.json:
            print_json(guide or None)
        elif guide:
            print(f"{repo / guide['path']}  ({guide['sha256'][:12]})\n")
            print(guide["text"].rstrip())
        else:
            print("No project guide. Use 'team guide --sync' to create one.")
        return 0
    if args.command == "run":
        return start_run(args, repo, root)
    if args.command == "dashboard":
        serve(root, args.port, args.details)
        return 0
    if args.command == "list":
        for run_id in list_runs(root):
            with State(root, run_id) as state:
                print(f"{run_id}  {state.get('status') or 'queued':<9}  {', '.join(state.get('active_streams', []))}")
        return 0
    limit_overrides = limits(args) if args.command == "resume" else None
    run_id = args.run_id
    if not run_id:
        runs = list_runs(root)
        if not runs:
            raise TeamError("No runs for this repository")
        run_id = runs[0]
    with State(root, run_id) as state:
        if args.command == "pause":
            state.request_pause()
            print(f"Requested a pause for {run_id}. In-flight work may still finish.")
        elif args.command == "status":
            if args.json:
                print_json({**state.summary(), "error": state.get("error"), "report": state.get("report"),
                            "models": state.get("model_routes", {})})
            else:
                print_status(state)
        elif args.command == "trace":
            trace(state, args.format, args.details)
        elif args.command == "resume":
            if args.background:
                return detach(state, repo, binary=codex_binary(args.codex) if args.codex else None,
                              overrides=limit_overrides, retry_qa=args.retry_qa)
            if args.max_waves is not None and not (state.get("request") or {}).get("sota"):
                raise TeamError("--max-waves only applies to SOTA runs")
            if state.get("kind") == "native":
                if args.retry_qa:
                    raise TeamError("--retry-qa is only available to the max-quality controller")
                if limit_overrides:
                    raise TeamError("Native run limits are fixed at start. Use team work start to set them.")
                print_json(native.board(state))
                return 0
            return run_loop(state, repo, args.non_interactive, limit_overrides,
                            codex_binary(args.codex) if args.codex else None, retry_qa=args.retry_qa)
        elif args.command in {"answer", "steer"}:
            if state.get("status") == "complete":
                raise TeamError("This run is complete. Start a new run for follow-up work.")
            answer = args.command == "answer"
            body = read_text(args.text, args.file)
            if state.get("kind") == "native":
                with state.lock():
                    if state.get("status") == "complete":
                        raise TeamError("This run is complete. Start a new run for follow-up work.")
                    state.input(body, answer=answer, resolve_questions=answer)
                print_json(native.board(state))
                return 0
            state.input(body, answer=answer)
            if answer and not args.queue:
                try:
                    return run_loop(state, repo, args.non_interactive)
                except RunBusy:
                    pass
            print(f"Saved input for {run_id}")
        elif args.command == "apply":
            with state.lock():
                print(Worktrees(repo, state).apply())
    return 0


def main():
    args = parser().parse_args()
    try:
        return command(args)
    except KeyboardInterrupt:
        print("\nInterrupted. Saved runs can be resumed.", file=sys.stderr)
        return 130
    except (TeamError, OSError) as exc:
        print(f"team: {exc}", file=sys.stderr)
        return 1
