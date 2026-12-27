import asyncio
import contextlib
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import time

from . import TeamError, mission
from .batch import validate_batch_budget
from .capabilities import catalog
from .selection import select_skills, skill_guidance
from .codex import Codex, TransportError
from .contracts import (
    ADAPTIVE_LEAD, SCHEMAS, SPLIT_LEAD, join_plan, task_ancestors, upgrade_lead, validate, validate_lead,
    validate_path, validate_route, writer_overlaps,
)
from .git import Worktrees, dirty_paths, git_text, head, safe_scope
from .guide import scoped_guides
from .quality import QualityGate, compact_evidence
from .routing import adaptive_tier
from .scheduler import run_graph, task_pressure
from .settings import ROLES, STREAMS, model_routes
from .state import State, encode
from .verification import QA_PLAN, upgrade_qa_plan

PHASE_SCHEMAS = {**SCHEMAS, **mission.SCHEMAS, "qa_plan": QA_PLAN}
DEEP_PHASES = {"challenge", "council", "review", "qa_plan", "audit", "repair", "delivery"}
RESEARCH_ROLES = {"market_researcher", "ux_researcher", "legal_researcher"}
SPLIT_LEAD_INSTRUCTIONS = (
    "Set purpose on every task. Use research for evidence-seeking work in any stream, including technical research "
    "and experiments. Use diagnosis for difficult failures requiring root-cause analysis. Use review for independent "
    "review or acceptance evaluation. Use implementation for building or fixing functionality. Use routine for "
    "mechanical work such as filtering, normalizing or formatting logs, or lightweight coordination. "
    "Use specialist for other role-specific work. Task mode still controls writable scope."
)

ADAPTIVE_LEAD_INSTRUCTIONS = (
    "Set purpose and complexity on every task. Use research for gathering or evaluating evidence, diagnosis "
    "for root-cause analysis, review for independent evaluation, implementation for building or fixing functionality, "
    "routine for mechanical work, visual for tasks that require inspecting screenshots or using a computer interface, "
    "and specialist for other role-specific work. Use normal for straightforward work. Reserve complex research "
    "for difficult questions with conflicting evidence. Use complex for other difficult tasks with substantial "
    "uncertainty. Reserve critical for high-consequence tasks. Task mode still controls writable scope."
)

PHASES = {
    **mission.INSTRUCTIONS,
    "route": (
        "Inspect the repository. Route the requested outcome into the minimum eligible streams. Set the top-level "
        "terms of reference: observable acceptance, reversible assumptions and stream briefs. Use after only for real "
        "stream dependencies. If explicit_streams is set, include exactly those streams. Include design when design_review is true. "
        "Set council=true for material architectural, cross-functional, financial or product tradeoffs that benefit from dissent. "
        "Set requires_regression=true when the request adds or changes observable behavior, including a bug fix. "
        "When requested changes make durable project guidance obsolete and the brief allows documentation edits, "
        "include a focused AGENTS.md update in the appropriate stream. "
        "A narrow task should use one stream and skip council. Use max_tasks as the total planning budget and "
        "parallel as the concurrent turn limit. Use only as many slots as the work needs."
    ),
    "lead": (
        "Turn the assigned brief into concrete tasks for the listed specialists in your stream. Write each task's acceptance "
        "and repo-relative file/directory ownership. A read task can research, run read-only inspections, or report evidence. "
        "A write task must create or change deliverables. Use stable lowercase task IDs. Use local IDs or known stream/task "
        "IDs for precise dependencies. A stream-level after relationship already gates all tasks in that stream. "
        "Split independent interfaces, experiments or modules into tasks with one owner each. Keep a narrow task together. "
        "Assign explicit ownership for any in-scope AGENTS.md update. Preserve existing guidance that remains accurate. "
        "Keep all stream tasks within the shared max_tasks limit and use parallel to assess simultaneous work. "
        "Use only as many slots as the work needs. When revising a plan, preserve valid IDs and follow the "
        "specified graph or council corrections."
    ),
    "challenge": (
        "Inspect the peer proposals independently. Identify the strongest specific objection or untested assumption, the cost "
        "of accepting it, and what evidence would change your recommendation. Consider interfaces, financial consequences, "
        "failure cases and execution risk where relevant. You may defend a dissenting position."
    ),
    "council": (
        "Adjudicate the proposals and challenges as the accountable principal. Record each material decision with the "
        "alternative considered and the reason for choosing. Preserve unresolved dissent. Give implementable constraints."
    ),
    "work": (
        "Carry out the task in the assigned workspace. Use the terms of reference, peer evidence and latest user input. "
        "For a write task, leave the finished files in the worktree and exercise the relevant checks. "
        "For a read task, return the research or validation result in summary and evidence. In artifacts list actual "
        "repo-relative output files for the user to inspect. Use blocked only for an obstacle you could not resolve."
    ),
    "review": (
        "Independently inspect the sealed candidate commit and compare it to acceptance. Read the diff from baseline to "
        "candidate_commit and exercise the highest-risk behavior. Return revise only for actionable blocking findings, with "
        "locations and reproduction evidence. Return pass when acceptance is satisfied with the evidence available."
    ),
    "qa_plan": (
        "Design independent executable acceptance probes from the brief and task contracts. Your checkout is the original "
        "baseline. Do not seek implementation drafts or use worktrees outside this checkout. Supply 1–4 focused checks as "
        "argument vectors with stable IDs and concrete assertions. For each check list 1–8 distinct criterion_ids "
        "from acceptance_criteria (stream/task#1, #2 and so on) that its command actually exercises. Set targets "
        "to exactly the owning stream/task IDs. Cover all required_criterion_ids across this lane's checks. "
        "Use tools available in the "
        "repository and language runtime. The controller will run each argv with a read-only checkout, scratch TMPDIR "
        "and no network. Avoid installation, cache writes in the checkout and copying project code into the check. "
        "For an expected behavior change, use a regression probe. Only after observing the specified old behavior or "
        "absence of the requested feature print the exact standalone line CODEX_TEAM_REGRESSION and exit 1. Infrastructure, "
        "syntax, dependency and sandbox errors must retain their own failure without that marker. Return exit 0 without "
        "the marker on success. For behavior that should be preserved, use an invariant probe which exits 0 on success. "
        "Use assertion cases and exercise real entry points. When baseline_feedback is present, fix only the probe "
        "design in response to that original-baseline evidence."
    ),
    "audit": (
        "Act as an independent skeptical release evaluator. Inspect the exact candidate commit and brief. Challenge coverage, "
        "normal entry points, failure modes, evidence quality and any mismatch between the sealed QA probes and acceptance. "
        "Verify each criterion_id against the command's actual assertions and the recorded result. Flag nominal "
        "coverage when an assertion misses the requested behavior. Report reproducible blockers with locations and "
        "the affected task or criterion. Return pass only when the evidence "
        "supports delivery. The writer's self-assessment is intentionally absent."
    ),
    "repair": (
        "Diagnose failed verification using the actual receipts and candidate diff. Assign corrections to the smallest "
        "necessary set of existing writable task owners. Give each one a precise change to make within its existing paths "
        "and the scenario to recheck. Leave frozen QA checks unchanged."
    ),
    "delivery": (
        "Inspect the integrated branch and acceptance evidence against the original request. Base your decision on "
        "observable results, review outcomes and actual checks. Use incomplete for missing required outcomes. "
        "Report specific remaining work and point to artifacts. Do not claim configured checks ran if the list is empty."
    ),
}


class PauseRequested(Exception):
    pass


class NeedsInput(Exception):
    def __init__(self, actor, questions):
        self.questions = [{"actor": actor, **question} for question in questions]


def require_ready(results):
    questions = [question for result in results if isinstance(result, NeedsInput) for question in result.questions]
    if questions:
        raise NeedsInputBatch(questions)
    for result in results:
        if isinstance(result, BaseException):
            raise result
    return results


class NeedsInputBatch(NeedsInput):
    def __init__(self, questions):
        self.questions = questions


def compact(result):
    return {k: v for k, v in result.items() if k not in {"questions", "tasks"}}


def runtime_digest(cwd):
    def failed(error):
        raise error

    entries = []
    for directory, folders, files in os.walk(cwd, followlinks=False, onerror=failed):
        folders[:] = sorted(name for name in folders if name != ".git")
        for name in sorted(set(folders + files) - {".git"}):
            path = Path(directory) / name
            if path.is_symlink():
                value = ["symlink", os.readlink(path)]
            elif path.is_file():
                value_hash = sha256()
                with path.open("rb") as source:
                    while block := source.read(131072):
                        value_hash.update(block)
                value = [path.stat().st_mode, value_hash.hexdigest()]
            elif path.is_dir():
                value = ["directory", path.stat().st_mode]
            else:
                raise TeamError(f"Unsupported file in verification snapshot: {path}")
            entries.append([path.relative_to(cwd).as_posix(), value])
    return sha256(encode(entries).encode("utf-8")).hexdigest()


class Runner:
    def __init__(self, state, repo):
        self.state = state
        self.repo = repo
        self.settings = state.get("settings")
        self.options = self.settings["run"]
        self.request = state.get("request") or {}
        self.trees = Worktrees(repo, state)
        self.addresses = ["director"]
        self.tasks = {}
        self.route = {}
        self.decisions = {}
        self.client = None
        self.quality = self.options.get("quality", "standard")
        self.auto_parallel = self.options.get("auto_parallel", False)
        self.adaptive_models = self.settings.get("model_profile") in {"adaptive", "auto"}
        self.turn_slots = asyncio.Semaphore(self.options["parallel"])
        self.turn_capacity = asyncio.Condition()
        self.turn_pressure = 0
        self.integration_lock = asyncio.Lock()

    def resolve_routes(self, catalog):
        if self.settings.get("model_profile") == "auto":
            from .catalog import auto_routes, validate_saved_routes

            saved = self.state.get("model_routes")
            if saved is not None:
                return validate_saved_routes(saved, catalog)
            routes = auto_routes(self.settings, catalog)
        else:
            routes = model_routes(self.settings, catalog)
        self.state.set("model_routes", routes)
        return routes

    @contextlib.asynccontextmanager
    async def turn_slot(self, task):
        if not self.auto_parallel:
            async with self.turn_slots:
                yield
            return
        ceiling = self.options["parallel"]
        pressure = task_pressure(task, ceiling)
        async with self.turn_capacity:
            await self.turn_capacity.wait_for(lambda: self.turn_pressure + pressure <= ceiling)
            self.turn_pressure += pressure
        try:
            yield
        finally:
            async with self.turn_capacity:
                self.turn_pressure -= pressure
                self.turn_capacity.notify_all()

    def phase(self, name):
        if self.state.get("phase") != name:
            self.state.set("phase", name)
            self.state.event("phase", phase=name)

    def check_pause(self):
        if self.request.get("sota") and self.state.get("pause_requested"):
            raise PauseRequested()

    async def run(self):
        retry_blockers = self.state.get("status") == "failed"
        self.retry_blockers = retry_blockers
        self.state.set("status", "running")
        self.state.event("run_started", binary=self.state.get("binary").rsplit("/", 1)[-1])
        try:
            self.check_pause()
            if batch := self.request.get("batch"):
                validate_batch_budget(batch["tasks"].values(), self.options)
            for attempt in range(2):
                try:
                    self.trees.start()
                    async with Codex(self.state.get("binary"), self.repo, self.state, self.options) as client:
                        self.client = client
                        client.routes = self.resolve_routes(await client.catalog())
                        await self.deliver()
                    break
                except TransportError:
                    if attempt:
                        raise
                    self.state.event("transport_retry")
                    self.addresses = ["director"]
        except PauseRequested:
            self.state.set("pause_requested", False)
            self.state.set("status", "paused")
            self.state.event("run_paused")
            return
        except NeedsInput as exc:
            self.state.set("pending", exc.questions)
            self.state.set("status", "waiting")
            self.state.event("waiting", questions=len(exc.questions))
            return
        except (TeamError, TimeoutError, OSError) as exc:
            reason = str(exc) or "A Codex turn exceeded the configured timeout."
            self.state.set("status", "failed")
            self.state.set("error", reason)
            self.state.event("run_failed", reason=type(exc).__name__)
            return
        except asyncio.CancelledError:
            self.state.set("status", "paused")
            self.state.event("run_paused")
            raise
        self.state.set("pending", [])
        self.state.set("status", "complete")
        self.state.event("run_complete", head=self.state.get("head"))

    async def ask(self, phase, key, actor, role, cwd, context, *, writable=False, tier=None, validator=None, attempt=0):
        clarification = 0
        followup = {}
        while True:
            step = f"{key}@{clarification}"
            result = await self.call(phase, step, actor, role, cwd, {**context, **followup},
                                     writable, tier, validator, attempt=attempt)
            if not result["questions"]:
                return result
            checkpoint = self.state.step(step)
            replies = self.state.inputs(checkpoint["input_cursor"])
            if not any(reply["kind"] == "answer" for reply in replies):
                raise NeedsInput(actor, result["questions"][:3])
            followup = {"previous_questions": result["questions"], "answers_to_checkpoint": replies}
            attempt += checkpoint.get("adaptive_rejections", 0)
            clarification += 1

    def model_tier(self, phase, role, tier, task, *, attempt=0):
        profile = self.settings.get("model_profile")
        if self.adaptive_models:
            return adaptive_tier(phase, role, task, attempt=attempt, fallback=tier or ROLES[role]["tier"])
        if profile == "split":
            if phase in DEEP_PHASES:
                return "deep"
            if phase == "work":
                purpose = task.get("purpose")
                if purpose in {"research", "diagnosis", "review"}:
                    return "deep"
                if purpose == "implementation":
                    return "code"
                if purpose == "routine":
                    return "fast"
                return "deep" if role in RESEARCH_ROLES else ROLES[role]["tier"]
        return tier or ROLES[role]["tier"]

    async def call(self, phase, step, actor, role, cwd, context, writable, tier, validator, *, attempt=0):
        profile = self.settings.get("model_profile")
        adaptive = self.adaptive_models
        schema = PHASE_SCHEMAS[phase]
        phase_instruction = PHASES[phase]
        if phase == "lead":
            if adaptive:
                schema = ADAPTIVE_LEAD
                phase_instruction += "\n" + ADAPTIVE_LEAD_INSTRUCTIONS
            elif profile == "split":
                schema = SPLIT_LEAD
                phase_instruction += "\n" + SPLIT_LEAD_INSTRUCTIONS
            phase_instruction += (
                "\nSelect only the domain methods needed for each task. Include a $skill-name in its brief "
                "when the method is implicit. Use only names from domain_methods. Keep unrelated work separate."
            )
            context = {**context, "domain_methods": {
                entry["name"]: entry["focus"] or entry["description"]
                for entry in catalog() if entry["name"] != "product-team"
            }}
        if phase in {"work", "review"} and context.get("task", {}).get("skills"):
            phase_instruction += (
                "\nApply the selected skill_guidance to this task. Read each entrypoint at path, resolving "
                "conditional resources under root. Keep the assigned phase, role, permissions, scope and output "
                "contract. Report any unavailable resource and never start a second agent loop."
            )
            context = {**context, "skill_guidance": skill_guidance(context["task"]["skills"])}

        def checked_result(data):
            if phase == "qa_plan":
                data = upgrade_qa_plan(data, context["tasks"])
            elif phase == "lead" and profile == "auto":
                data = upgrade_lead(data)
            validate(data, schema)
            if validator and not data["questions"]:
                validator(data)
            return data

        checkpoint = self.state.step(step)
        rejections = checkpoint.get("adaptive_rejections", 0)
        if checkpoint.get("status") == "complete":
            try:
                result = checked_result(checkpoint["result"])
            except TeamError as exc:
                checkpoint = {**checkpoint, "status": "invalid", "validation_error": str(exc)[:600]}
            else:
                blocked = result.get("status") == "blocked" or result.get("verdict") == "blocked"
                if not self.retry_blockers or not blocked or result["questions"]:
                    return result
                checkpoint = {"status": "retrying"}
            if adaptive:
                rejections += 1
                checkpoint["adaptive_rejections"] = rejections
            if checkpoint["status"] == "invalid":
                self.state.save_step(step, checkpoint)
                self.state.event("contract_retry", actor, step=step)
        updates = self.state.inputs()
        if "input_cursor" not in checkpoint:
            checkpoint["input_cursor"] = updates[-1]["seq"] if updates else 0
            self.state.save_step(step, checkpoint)
        error = checkpoint.get("validation_error")
        task = context.get("task", {})
        if adaptive and phase == "delivery" and any(item.get("complexity") == "critical" for item in self.tasks.values()):
            task = {"complexity": "critical"}
        if adaptive and phase == "qa_plan" and context.get("baseline_feedback"):
            attempt = max(attempt, 1)
        for _ in range(2):
            addresses = [] if phase in {"qa_plan", "audit", "goal_review"} else self.addresses
            inputs = {
                "request": self.request["brief"],
                "user_updates": updates[-16:],
                "assigned_phase": phase,
                "team_address": actor,
                "team_addresses": addresses,
                "mail": self.state.inbox(actor) if addresses else [],
                **{key: value for key, value in context.items() if key != "scoped_guides"},
            }
            instruction = (
                f"{phase_instruction}\nUse only necessary context and cite sources or exact local evidence. "
                "When you can proceed on a reversible assumption, record it and continue. A question must "
                "name the decision, why it blocks and meaningful options where possible. "
                "If you must ask, include your best partial output in the other fields. "
                "Return only the requested JSON object.\n"
            )
            if error:
                instruction += f"Correct the previous contract error: {error}\n"
            load = {**task, "mode": "write"} if writable else task
            if phase in DEEP_PHASES or phase == "lead":
                load = {**load, "complexity": "complex"}
            async with self.turn_slot(load):
                self.check_pause()
                raw = await self.client.turn(
                    actor=actor, role=role, cwd=cwd,
                    tier=self.model_tier(phase, role, tier, task, attempt=attempt + rejections),
                    step=step, prompt=instruction + encode(inputs), schema=schema,
                    writable=writable, addresses=addresses, scoped_guides=context.get("scoped_guides", ()),
                )
            try:
                data = checked_result(json.loads(raw))
            except (ValueError, TeamError) as exc:
                error = str(exc)[:600]
                checkpoint = dict(self.state.step(step), status="invalid", validation_error=error)
                if adaptive:
                    rejections += 1
                    checkpoint["adaptive_rejections"] = rejections
                self.state.save_step(step, checkpoint)
                self.state.event("contract_retry", actor, step=step)
            else:
                self.state.save_step(step, dict(self.state.step(step), status="complete", result=data))
                self.state.event("handoff", actor, step=step, phase=phase, questions=len(data["questions"]))
                return data
        raise TeamError(f"{actor} could not satisfy the {phase} contract: {error}")

    async def parallel(self, calls):
        if self.auto_parallel:
            tasks = {i: {"depends_on": (), "complexity": "complex", "call": call}
                     for i, call in enumerate(calls)}

            async def run_call(task):
                return await task["call"]()

            outcomes = await run_graph(tasks, (), self.options["parallel"], run_call, auto=True)
            return list(outcomes.values())
        semaphore = asyncio.Semaphore(self.options["parallel"])

        async def bounded(call):
            async with semaphore:
                return await call()

        return await asyncio.gather(*(bounded(call) for call in calls), return_exceptions=True)

    async def collect_managers(self, calls):
        return require_ready(await self.parallel(calls))

    async def plan(self):
        if batch := self.request.get("batch"):
            self.phase("batch plan")
            self.route = batch["terms"]
            self.tasks = {key: dict(task) for key, task in batch["tasks"].items()}
            self.state.set("active_streams", [stream["name"] for stream in self.route["streams"]])
            self.state.set("terms", self.route)
        else:
            await self.plan_from_brief()
        self.assign_skills()

    async def plan_from_brief(self):
        self.phase("routing")
        cwd = self.trees.integration
        allowed = self.request["allowed"]
        explicit = self.request["explicit"]
        design_review = self.request["design_review"]
        catalog = {name: STREAMS[name]["description"] for name in allowed}
        capacity = {name: self.options[name] for name in ("max_tasks", "parallel")}

        def route_check(result):
            validate_route(result, allowed, explicit)
            if design_review and "design" not in {stream["name"] for stream in result["streams"]}:
                raise TeamError("Include the design stream for requested artifact review")

        self.route = await self.ask("route", "route", "director", "director", cwd, {
            "suggested_skills": select_skills(self.request["brief"]),
            "eligible_streams": catalog, "explicit_streams": explicit,
            "planning_only": self.request["plan"], "design_review": design_review,
            "quality": self.quality, "configured_checks": self.options["checks"], **capacity,
        }, tier="fast" if 0 < len(explicit) <= 2 or len(allowed) == 1 else "standard", validator=route_check)
        by_name = {entry["name"]: entry for entry in self.route["streams"]}
        names = list(by_name)
        self.state.set("active_streams", names)
        self.state.set("terms", self.route)
        self.addresses += [f"lead/{name}" for name in names]
        self.phase("stream briefs")

        async def lead(name, revised=False, correction=None):
            def lead_check(result):
                validate_lead(result, name, self.request["plan"])
                if name == "design" and design_review and all(task["mode"] != "write" for task in result["tasks"]):
                    raise TeamError("Design review requires a task that produces a reviewable artifact")

            suffix = "/graph-repair" if correction else "/revised" if revised else ""
            return await self.ask("lead", f"lead/{name}{suffix}",
                                  f"lead/{name}", STREAMS[name]["lead"], cwd, {
                "terms": self.route, "stream": by_name[name], "planning_only": self.request["plan"],
                "specialists": {role: ROLES[role]["brief"] for role in STREAMS[name]["specialists"]},
                "design_review": design_review and name == "design",
                "council_decision": self.decisions if revised else {},
                "graph_correction": correction, **capacity,
            }, validator=lead_check, attempt=int(correction is not None))

        proposals = dict(zip(names, require_ready(await self.parallel(
            [lambda name=name: lead(name) for name in names]))))
        if self.request["council"] == "always" or (self.request["council"] == "auto" and self.route["council"]):
            self.phase("council")
            self.addresses.append("council")

            async def challenge(name):
                return await self.ask("challenge", f"challenge/{name}", f"lead/{name}",
                                      STREAMS[name]["lead"], cwd, {"terms": self.route, "proposals": proposals})

            challenges = dict(zip(names, require_ready(await self.parallel(
                [lambda name=name: challenge(name) for name in names]))))
            if len(names) == 1:
                independent = await self.ask("challenge", "challenge/independent", "council",
                                             "director", cwd, {"terms": self.route, "proposals": proposals},
                                             tier="deep")
                challenges["independent"] = independent
            self.decisions = await self.ask("council", "council", "director", "director", cwd, {
                "terms": self.route, "proposals": proposals, "challenges": challenges,
            }, tier="deep")
            self.state.set("decisions", self.decisions)
            self.state.set("consultation", {"proposals": proposals, "challenges": challenges})
            proposals = dict(zip(names, require_ready(await self.parallel(
                [lambda name=name: lead(name, revised=True) for name in names]))))
        try:
            self.tasks = join_plan(self.route, proposals, self.options["max_tasks"])
        except TeamError as exc:
            if not str(exc).startswith(("Unknown dependency", "Cyclic dependencies")):
                raise
            correction = {"error": str(exc), "proposed_tasks": {
                name: [{"id": item["id"], "depends_on": item["depends_on"]} for item in plans["tasks"]]
                for name, plans in proposals.items()
            }}
            proposals = dict(zip(names, require_ready(await self.parallel([
                lambda name=name: lead(name, revised=bool(self.decisions), correction=correction) for name in names
            ]))))
            self.tasks = join_plan(self.route, proposals, self.options["max_tasks"])

    def assign_skills(self):
        previous = self.state.get("plan") or {}
        for key, task in self.tasks.items():
            # The frozen QA identity includes the original assignments. An upgrade
            # must not silently reroute an unchanged task, even from an empty list.
            saved = previous.get(key, {})
            if "skills" in saved and saved == {**task, "skills": saved["skills"]}:
                task["skills"] = saved["skills"]
                continue
            names = select_skills(task["brief"], acceptance=task["acceptance"])
            if not names and len(self.tasks) == 1:
                names = select_skills(self.request["brief"])
            task["skills"] = names
        if previous != self.tasks:
            for tasks, paths in writer_overlaps(self.tasks):
                message = (f"Overlapping writers {' and '.join(tasks)} own {', '.join(paths)}. "
                           "Use one owner or add a depends_on edge to avoid merge conflicts.")
                self.state.event("writer_overlap", "director", tasks=tasks, paths=paths, message=message)
        self.state.set("plan", self.tasks)
        self.addresses += list(self.tasks)

    def work_context(self, task, extra):
        return {
            "terms": compact(self.route),
            "council": compact(self.decisions),
            "task": task,
            "dependency_handoffs": {dep: self.state.get(f"done/{dep}") for dep in task["depends_on"]},
            **extra,
        }

    def verify_work(self, cwd, data):
        if not data["summary"].strip():
            raise TeamError("Summarize the work or blocker")
        safe_scope(cwd, data["artifacts"])
        for artifact in data["artifacts"]:
            if not (cwd / artifact).is_file():
                raise TeamError(f"Reported artifact does not exist: {artifact}")

    @staticmethod
    def verify_review(result):
        field = "evidence" if result["verdict"] == "pass" else "findings"
        if not any(item.strip() for item in result[field]):
            raise TeamError(f"Independent review needs concrete {field} for its verdict")

    async def workspace_call(self, operation, *args):
        async with self.integration_lock:
            job = asyncio.get_running_loop().run_in_executor(None, operation, *args)
            try:
                return await asyncio.shield(job)
            except asyncio.CancelledError:
                finished = asyncio.gather(job, return_exceptions=True)
                while not finished.done():
                    with contextlib.suppress(asyncio.CancelledError):
                        await asyncio.shield(finished)
                raise

    def prepare_workspace(self, task, base, suffix):
        guides = scoped_guides(self.repo, base, task["paths"])
        if task["mode"] == "read":
            return self.trees.snapshot(base), guides
        cwd = self.trees.worker(task["id"], base, suffix)
        safe_scope(cwd, task["paths"])
        return cwd, guides

    def prepare_review(self, base, sealed):
        cwd = self.trees.snapshot(sealed)
        return cwd, git_text(cwd, "diff", "--name-only", base, sealed).splitlines()

    async def candidate(self, task, integration_base, suffix="main", extra=None, *, attempt=0):
        task_id = task["id"]
        extra = extra or {}
        actor = task_id if suffix == "main" else f"{suffix}/{task_id}"
        prefix = f"candidate/{task_id}/{suffix}"
        if packet := self.state.get(prefix):
            return packet
        base = self.state.get(prefix + "/base")
        if not base:
            base = integration_base
            self.state.set(prefix + "/base", base)
        cwd, guides = await self.workspace_call(self.prepare_workspace, task, base, suffix)
        context = {**self.work_context(task, extra), "scoped_guides": guides}
        if task["mode"] == "read":
            result = await self.ask("work", f"{prefix}/work", actor, task["role"], cwd,
                                    context, validator=lambda data: self.verify_work(cwd, data), attempt=attempt)
            self.check_done(task_id, result)
            packet = {"result": result, "commit": None, "review": None, "observed_head": base}
            self.state.set(prefix, packet)
            return packet

        self.addresses = list(dict.fromkeys([*self.addresses, actor]))
        accepted_key = prefix + "/accepted"
        accepted = self.state.get(accepted_key)
        feedback = []
        if not accepted or "sealed" not in accepted:
            adaptive = self.adaptive_models
            for revision in range(self.options["max_revisions"] + 1):
                deep_retry = not adaptive and self.quality == "max" and revision >= 2
                tier = "deep" if deep_retry else "standard" if revision and not adaptive else None
                result = await self.ask("work", f"{prefix}/work/{revision}", actor, task["role"], cwd,
                                        {**context, "review_feedback": feedback}, writable=True,
                                        tier=tier, validator=lambda data: self.verify_work(cwd, data),
                                        attempt=attempt + revision)
                self.check_done(task_id, result)
                sealed_key = f"{prefix}/sealed/{revision}"
                sealed = self.state.get(sealed_key)
                if not sealed:
                    try:
                        message = f"Team {self.state.run_id} {task_id} {suffix}"
                        seal = self.trees.seal
                        if accepted and "sealed" not in accepted and await self.workspace_call(head, cwd) != base:
                            seal = self.trees.recover_legacy_commit
                        sealed = await self.workspace_call(seal, cwd, task["paths"], base, message)
                    except TeamError as exc:
                        if await self.workspace_call(head, cwd) != base:
                            raise
                        feedback = [str(exc)]
                        continue
                    self.state.set(sealed_key, sealed)
                    self.state.event("candidate_sealed", actor, head=sealed, base=base)
                review_cwd, changed = await self.workspace_call(self.prepare_review, base, sealed)
                reviewer = f"review/{actor}/{sealed[:12]}"
                self.addresses = list(dict.fromkeys([*self.addresses, reviewer]))
                review = await self.ask("review", f"{prefix}/review/{revision}/{sealed}", reviewer,
                                        STREAMS[task["stream"]]["lead"], review_cwd, {
                    **context, "changed_paths": changed, "baseline": base, "candidate_commit": sealed,
                }, tier="deep" if deep_retry else None, attempt=attempt + revision,
                    validator=self.verify_review if self.quality == "max" else None)
                if review["verdict"] == "pass":
                    accepted = {"result": result, "review": review, "sealed": sealed}
                    self.state.set(accepted_key, accepted)
                    break
                feedback = review["findings"] or ["Review could not establish the required acceptance evidence."]
                if review["verdict"] == "blocked":
                    break
                self.state.event("revision_requested", reviewer, task=task_id, revision=revision + 1)
        if not accepted:
            raise TeamError(f"{task_id} did not pass review. " + " ".join(feedback)[:900])
        packet = {**accepted, "commit": accepted["sealed"] if accepted["sealed"] != base else None}
        self.state.set(prefix, packet)
        return packet

    @staticmethod
    def check_done(task_id, result):
        if result["status"] == "blocked":
            raise TeamError(f"{task_id} is blocked: {result['summary'][:600]}")

    def merge_candidate(self, commit):
        if not commit:
            return True, head(self.trees.integration)
        with State(self.state.path.parent, self.state.run_id) as journal:
            merged = self.trees.integrate(commit, journal=journal)
        return merged, head(self.trees.integration)

    async def integrate(self, task, packet, suffix="reconcile", *, attempt=0, intent_key=None):
        prior = packet
        reconciliation = f"reconciled/{task['id']}/{suffix}/{prior['commit']}"
        if not intent_key and prior["commit"]:
            saved = self.state.get(reconciliation)
            if saved and await self.workspace_call(self.trees.has_integration, saved["commit"]):
                self.state.event("integration_recovered", task["id"], commit=saved["commit"])
                return saved
        for retry in range(3):
            commit = packet["commit"]
            if commit and (intent_key or retry):
                self.state.set(intent_key or reconciliation, packet)
            merged, current = await self.workspace_call(self.merge_candidate, commit)
            if merged:
                self.state.event("task_integrated", task["id"], commit=commit, head=current)
                return packet
            self.state.event("merge_conflict", task["id"], commit=commit, head=current)
            if retry < 2:
                packet = await self.candidate(task, current, f"{suffix}-{current[:12]}", {
                    "reconcile_commit": prior["commit"],
                    "reconcile_instructions": "Inspect the prior commit with git show and reapply its intent on the current base.",
                }, attempt=attempt + retry + 1)
        raise TeamError(f"Unable to integrate {task['id']} after two reconciliations")

    async def execute(self):
        self.phase("execution")
        statuses = self.state.get("task_status", {})
        completed = {key for key in self.tasks if self.state.get(f"done/{key}")}
        if self.request.get("sota"):
            statuses.update(dict.fromkeys(completed, "complete"))
            self.state.set("task_status", statuses)

        async def run_task(task):
            task_id = task["id"]
            base = await self.workspace_call(head, self.trees.integration)
            statuses[task_id] = "running"
            self.state.event("task_start", task_id, role=task["role"], mode=task["mode"], base=base,
                             skills=task.get("skills", []))
            self.state.set("task_status", statuses)
            try:
                packet = await self.integrate(task, await self.candidate(task, base))
            except PauseRequested:
                statuses[task_id] = "paused"
                raise
            except NeedsInput:
                statuses[task_id] = "waiting"
                raise
            except Exception as exc:
                statuses[task_id] = "failed"
                self.state.event("task_failed", task_id, reason=type(exc).__name__)
                raise
            else:
                self.state.set(f"done/{task_id}", packet)
                statuses[task_id] = "complete"
                return packet
            finally:
                self.state.set("task_status", statuses)

        outcomes = await run_graph(self.tasks, completed, self.options["parallel"], run_task, auto=self.auto_parallel)
        require_ready(list(outcomes.values()))
        if any(not self.state.get(f"done/{task_id}") for task_id in self.tasks):
            raise TeamError("Task graph still has incomplete dependencies")

    def artifacts(self, stream=None):
        workspace = self.trees.integration
        paths = set()
        for task_id, task in self.tasks.items():
            if stream and task["stream"] != stream:
                continue
            packet = self.state.get(f"done/{task_id}") or {}
            paths.update(packet.get("result", {}).get("artifacts", []))
        found = []
        for name in sorted(paths):
            validate_path(name)
            path = (workspace / name).resolve()
            if path.is_relative_to(workspace) and path.is_file():
                found.append({"name": name, "path": str(path)})
        if not stream:
            self.state.set("artifacts", found)
        return found

    async def design_gate(self):
        if not self.request["design_review"]:
            return
        self.phase("design review")
        writers = [task for task in self.tasks.values() if task["stream"] == "design" and task["mode"] == "write"]
        gate = self.state.get("design_gate")
        if gate is None:
            inputs = self.state.inputs()
            gate = {"cursor": inputs[-1]["seq"] if inputs else 0, "revision": 0, "approved": False}
            self.state.set("design_gate", gate)
        while not gate["approved"]:
            self.artifacts()
            files = self.artifacts("design")
            answers = [item for item in self.state.inputs(gate["cursor"]) if item["kind"] == "answer"]
            if not answers:
                if not files:
                    raise TeamError("The design stream did not produce an inspectable file for the requested review.")
                previews = ", ".join(item["path"] for item in files)
                raise NeedsInput("lead/design", [{
                    "prompt": "Review the design deliverables. Reply 'approve' or give the changes you want.",
                    "why": previews, "options": ["approve"],
                }])
            response = answers[-1]
            if response["body"].strip().casefold() == "approve":
                gate["approved"] = True
                gate["head"] = head(self.trees.integration)
                self.state.set("design_gate", gate)
                self.state.event("design_approved", "human")
                return
            revision = gate["revision"] + 1
            for task in writers:
                packet = await self.candidate(task, head(self.trees.integration), f"design-{revision}", {
                    "design_feedback": response["body"],
                }, attempt=revision)
                packet = await self.integrate(task, packet, f"design-reconcile-{revision}", attempt=revision)
                self.state.set(f"done/{task['id']}", packet)
            gate = {"cursor": response["seq"], "revision": revision, "approved": False}
            self.state.set("design_gate", gate)
            self.state.event("design_revised", "lead/design", revision=revision)

    async def commands(self, kind, revision):
        if kind == "release" and not self.request["plan"]:
            candidate = head(self.trees.integration)
            runtime = self.state.get("release_runtime")
            commands_digest = sha256(encode(self.options["release"]).encode("utf-8")).hexdigest()
            if not runtime:
                runtime = {**self.accepted_runtime(candidate), "release_commands_digest": commands_digest}
                self.state.set("release_runtime", runtime)
            cwd = Path(runtime["cwd"])
            if (runtime["head"] != candidate or head(cwd) != candidate or dirty_paths(cwd)
                    or runtime.get("release_commands_digest") != commands_digest
                    or runtime_digest(cwd) != runtime["working_tree_digest"]):
                raise TeamError("The release workspace or commands changed. Inspect its external effects before continuing.")
            return await self.command_batch(kind, revision, cwd)
        return await self.command_batch(kind, revision, self.trees.integration)

    def accepted_runtime(self, candidate):
        runtime = self.state.get("checked_runtime") or {}
        if (runtime.get("head") != candidate or not runtime.get("passed")
                or runtime.get("commands_digest") != sha256(encode(self.options["checks"]).encode("utf-8")).hexdigest()
                or not runtime.get("cwd") or head(Path(runtime["cwd"])) != candidate
                or runtime_digest(Path(runtime["cwd"])) != runtime.get("working_tree_digest")):
            raise TeamError("The tested runtime files changed after verification. Resume to run fresh checks.")
        return runtime

    @staticmethod
    def acceptance_key(candidate, frozen, runtime):
        key = candidate + ("/" + frozen["digest"] if frozen else "")
        if runtime:
            identity = {name: runtime[name] for name in ("cwd", "commands_digest", "working_tree_digest")}
            key += "/" + sha256(encode(identity).encode("utf-8")).hexdigest()
        return key

    async def command_batch(self, kind, revision, cwd):
        baseline = head(cwd)
        commands = self.options[kind]
        if kind == "checks":
            self.state.set("checked_runtime", None)
            attempt = time.time_ns()
            cwd = self.trees.snapshot(baseline, f"checks-{revision}-{attempt}")
        results = []
        for index, argv in enumerate(commands, 1):
            if kind == "checks":
                self.check_pause()
            key = f"{kind}/{revision}/{index}"
            checkpoint = self.state.get(key)
            if kind == "release" and checkpoint and checkpoint["status"] == "done":
                if kind == "release" and checkpoint.get("head") != baseline:
                    raise TeamError("Saved release receipt belongs to a different commit")
                results.append(checkpoint)
                if kind == "release" and checkpoint["exit"]:
                    break
                continue
            if kind == "release" and checkpoint:
                raise TeamError("A release command was interrupted. Inspect its external effects before starting another release.")
            name = f"{kind}-{revision}-{index}-{baseline[:12]}"
            if kind == "checks":
                name += f"-{attempt}"
            log = self.state.path / "logs" / (name + ".log")
            log.parent.mkdir(exist_ok=True)
            self.state.set(key, {"status": "running"})
            self.state.event("command_start", kind, index=index, revision=revision)
            command = argv
            if kind == "checks":
                command = self.check_command(cwd, argv)
            try:
                with log.open("wb") as output:
                    environment = None
                    if kind == "release":
                        environment = dict(os.environ, CODEX_TEAM_DELIVERY_BRANCH=self.trees.branch,
                                           CODEX_TEAM_DELIVERY_COMMIT=baseline)
                    process = await asyncio.create_subprocess_exec(
                        *command, cwd=cwd, env=environment, stdout=output,
                        stderr=asyncio.subprocess.STDOUT, start_new_session=True,
                    )
                    try:
                        code = await asyncio.wait_for(process.wait(), self.options["check_timeout"])
                    except (TimeoutError, asyncio.CancelledError) as exc:
                        with contextlib.suppress(ProcessLookupError):
                            os.killpg(process.pid, signal.SIGKILL)
                        await process.wait()
                        if isinstance(exc, asyncio.CancelledError):
                            raise
                        code = 124
            except OSError as exc:
                log.write_text(str(exc), encoding="utf-8")
                code = 127
            with log.open("rb") as output:
                output.seek(max(0, log.stat().st_size - 4000))
                tail = output.read().decode("utf-8", errors="replace")
            checkpoint = {"status": "done", "exit": code, "argv": argv, "log": str(log), "tail": tail, "head": baseline}
            checkpoint["cwd"] = str(cwd)
            runtime = self.state.get("release_runtime") if kind == "release" else None
            if runtime:
                checkpoint["working_tree_digest"] = runtime_digest(cwd)
                with self.state.db:
                    self.state._set("data", key, checkpoint)
                    self.state._set("data", "release_runtime", {
                        **runtime, "working_tree_digest": checkpoint["working_tree_digest"]})
            else:
                self.state.set(key, checkpoint)
            self.state.event("command_end", kind, index=index, revision=revision, exit_code=code)
            results.append(checkpoint)
            if kind == "release" and code:
                break
        if head(cwd) != baseline or head(self.trees.integration) != baseline:
            raise TeamError("Configured commands moved the delivery branch")
        if changes := dirty_paths(cwd):
            raise TeamError(f"Configured commands left changes in the delivery worktree: {', '.join(changes[:10])}")
        if kind == "checks":
            self.state.set("checked_runtime", {"head": baseline, "cwd": str(cwd),
                "commands_digest": sha256(encode(commands).encode("utf-8")).hexdigest(),
                "working_tree_digest": runtime_digest(cwd), "passed": all(result["exit"] == 0 for result in results),
                **({"receipts": results} if self.request.get("sota") else {})})
        return results

    def check_command(self, cwd, argv):
        sandbox = [self.state.get("binary"), "sandbox", "--include-managed-config", "-C", str(cwd)]
        if self.options["shell_network"]:
            sandbox.extend(["-P", "codex-team-check",
                            "-c", 'permissions.codex-team-check.extends=":workspace"',
                            "-c", "permissions.codex-team-check.network.enabled=true"])
        else:
            sandbox.extend(["-P", ":workspace"])
        return [*sandbox, "--", *argv]

    async def repair_delivery(self, rejected, feedback, targets):
        writers = {key: task for key, task in self.tasks.items() if task["mode"] == "write"}
        if not writers:
            raise TeamError("Acceptance failed in a read-only run. See the result and check logs.")
        rejected_candidates = self.state.get("rejected_candidates", [])
        attempt = rejected_candidates.index(rejected) + 1 if rejected in rejected_candidates else 1
        exact_target = (len(targets) == 1
                        and all(isinstance(item, dict) and item.get("targets") == targets for item in feedback))
        if len(writers) == 1 or exact_target:
            owner = next(iter(writers)) if len(writers) == 1 else targets[0]
            selected = {owner: "Resolve the reported verification failures."}
        else:
            def validate(result):
                ids = [item["task"] for item in result["targets"]]
                if not ids or len(ids) != len(set(ids)) or set(ids) - writers.keys():
                    raise TeamError("Name distinct existing writable tasks as repair targets")
                if any(not item["instruction"].strip() for item in result["targets"]):
                    raise TeamError("Each repair target needs a specific instruction")

            result = await self.ask(
                "repair", f"repair-plan/{rejected}", f"repair/triage/{rejected[:12]}", "quality_lead",
                self.trees.snapshot(rejected),
                {"terms": self.route, "failures": feedback, "probe_targets": targets, "writable_tasks": writers},
                tier="deep" if self.quality == "max" else None, validator=validate, attempt=attempt,
            )
            selected = {item["task"]: item["instruction"] for item in result["targets"]}
        self.state.event("repair_dispatched", head=rejected, targets=[key for key in writers if key in selected])

        def publish(key, packet):
            receipt = f"repair/{rejected}/{key}"
            with self.state.db:
                self.state._set("data", receipt, packet)
                self.state._set("data", f"done/{key}", packet)
                self.state._set("data", receipt + "/intent", None)

        pending = set()
        for key in selected:
            receipt = f"repair/{rejected}/{key}"
            if saved := self.state.get(receipt):
                self.state.set(f"done/{key}", saved)
                continue
            # A crash can land after cherry-pick but before publication. Recover before refreshing reads.
            if intent := self.state.get(receipt + "/intent"):
                if self.trees.has_integration(intent["commit"], rejected):
                    publish(key, intent)
                    continue
            pending.add(key)

        # Project the original DAG through untouched writers without changing task handoffs.
        ancestors = task_ancestors(self.tasks)
        reads = {key for key, task in self.tasks.items()
                 if task["mode"] == "read" and selected.keys() & ancestors[key]}

        async def repair(entry):
            key = entry["id"]
            task = self.tasks[key]
            commit = await self.workspace_call(head, self.trees.integration)
            # A paused candidate may have been prepared with superseded dependency evidence.
            inputs = [(dep, self.state.get(f"done/{dep}")) for dep in sorted(ancestors[key])]
            suffix = "-" + sha256(encode(inputs).encode()).hexdigest()[:12] if inputs else ""
            if task["mode"] == "read":
                packet = await self.candidate(task, commit, f"read-{commit[:12]}{suffix}", {
                    "recheck_after_repair": rejected,
                }, attempt=attempt)
                self.state.set(f"done/{key}", packet)
                return packet

            version = rejected[:12] + suffix
            packet = await self.candidate(task, commit, f"fix-{version}", {
                "failures": feedback, "repair_instruction": selected[key], "rejected_commit": rejected,
            }, attempt=attempt)
            packet = await self.integrate(task, packet, f"fix-reconcile-{version}", attempt=attempt,
                                          intent_key=f"repair/{rejected}/{key}/intent")
            publish(key, packet)
            return packet

        async def run(keys):
            tasks = {key: {**task, "depends_on": ancestors[key] & keys, "complexity": "complex"}
                     for key, task in self.tasks.items() if key in keys}
            outcomes = await run_graph(tasks, (), self.options["parallel"], repair, auto=self.auto_parallel)
            require_ready(list(outcomes.values()))

        prerequisites = set().union(*(ancestors[key] for key in pending))
        await run(pending | (reads & prerequisites))
        current = git_text(self.trees.integration, "rev-parse", "HEAD^{tree}")
        if current == git_text(self.trees.integration, "rev-parse", f"{rejected}^{{tree}}"):
            raise TeamError("The repair did not change the rejected tree. See verification findings and logs.")
        await run(reads)

    async def delivery_checks(self, candidate, revision, continuous):
        if continuous and self.state.get("checked_runtime"):
            try:
                runtime = self.accepted_runtime(candidate)
            except (OSError, TeamError):
                pass
            else:
                if "receipts" in runtime:
                    return runtime["receipts"]
        return await self.commands("checks", revision)

    async def deliver(self):
        continuous = self.request.get("sota")
        quality = None
        if continuous:
            await mission.Mission(self).run()
        else:
            await self.plan()
        if continuous and self.quality == "max":
            quality = QualityGate(self)
            await quality.freeze(require_ready(await quality.plan_lanes()))
        elif self.quality == "max":
            quality = QualityGate(self)
            lanes, execution = await asyncio.gather(
                quality.plan_lanes(), self.execute(), return_exceptions=True,
            )
            lane_results = lanes if isinstance(lanes, list) else [lanes]
            require_ready([*lane_results, execution])
            await quality.freeze(lane_results)
        elif not continuous:
            await self.execute()
        if pending := self.state.get("pending_repair"):
            self.phase("delivery repair")
            await self.repair_delivery(**pending)
            self.state.set("pending_repair", None)
        await self.design_gate()
        rejected = self.state.get("rejected_candidates", [])
        while True:
            gate = self.state.get("design_gate") or {}
            if gate.get("approved") and gate.get("head") and self.design_changed(gate["head"]):
                inputs = self.state.inputs()
                self.state.set("design_gate", {**gate, "approved": False,
                                               "cursor": inputs[-1]["seq"] if inputs else 0})
                await self.design_gate()
            self.check_pause()
            self.phase("verification")
            candidate = head(self.trees.integration)
            release_head = self.state.get("release_head")
            if release_head and release_head != candidate:
                raise TeamError("The delivery commit changed after release was started")
            revision = rejected.index(candidate) if candidate in rejected else len(rejected)
            checks = []
            if not self.request["plan"]:
                checks = await self.delivery_checks(candidate, revision, continuous)
            feedback = [check for check in checks if check["exit"]]
            qa_results = require_ready(await quality.test(candidate)) if quality else []
            qa_failures = [compact_evidence(check, output=True) for lane in qa_results for check in lane["checks"]
                           if check["verdict"] != "pass"]
            feedback.extend(qa_failures)
            targets = sorted({target for failure in qa_failures for target in failure["targets"]})
            frozen = self.state.get("qa_frozen") or {}
            runtime = self.state.get("checked_runtime") if not self.request["plan"] else None
            proof = {"head": candidate, "digest": frozen.get("digest"), "lanes": qa_results,
                     "configured_checks": checks, "runtime": runtime, "audit": None}
            self.save_verification(proof, frozen)
            unavailable = [failure for failure in qa_failures if failure["status"] != "completed"]
            if unavailable:
                logs = ", ".join(item["log"] for item in unavailable[:3])
                raise TeamError(f"Independent QA could not execute its checks. Inspect the receipts at {logs}. "
                                f"After fixing the environment, run team resume {self.state.run_id} --retry-qa.")
            key = self.acceptance_key(candidate, frozen, runtime)
            snapshot = Path(runtime["cwd"]) if runtime else self.trees.snapshot(candidate)
            if (quality or continuous) and not feedback:
                audit = await self.ask("audit", f"audit/{key}", f"qa/audit/{candidate[:12]}", "quality_lead",
                                       snapshot, {
                    "terms": self.route, "tasks": self.tasks, "candidate_commit": candidate,
                    **({"goal_review_head": self.state.get("mission")["ready"]["head"],
                        "requirement": "Verify every charter and product area criterion on candidate_commit. "
                                       "Preliminary reviews may precede repairs. Do not rely on an older verdict."}
                       if continuous else {}),
                    "base_commit": self.trees.base, "configured_checks": checks,
                    "read_handoffs": {task_id: self.state.get(f"done/{task_id}")
                                      for task_id, task in self.tasks.items() if task["mode"] == "read"},
                    "acceptance_criteria": frozen.get("acceptance_criteria", {}),
                    "qa_plan": [{"lane": lane["lane"], "checks": lane["checks"]} for lane in frozen.get("lanes", [])],
                    "qa_evidence": [{**lane, "checks": [compact_evidence(c) for c in lane["checks"]]}
                                    for lane in qa_results],
                }, tier="deep", validator=self.verify_review, attempt=revision)
                proof["audit"] = audit
                if continuous:
                    self.state.set("mission_audit", {"head": candidate, **audit})
                self.save_verification(proof, frozen)
                self.state.event("qa_audit", "qa/audit", head=candidate, verdict=audit["verdict"])
                if audit["verdict"] != "pass":
                    feedback.extend(audit["findings"] or ["Independent audit did not confirm acceptance."])
            if not feedback:
                result = await self.ask("delivery", f"delivery/{key}", "director", "director", snapshot, {
                    "terms": self.route, "council": self.decisions,
                    "tasks": {task_id: self.state.get(f"done/{task_id}") for task_id in self.tasks},
                    "artifacts": self.artifacts(), "configured_checks": checks,
                    "diff_stat": git_text(snapshot, "diff", "--stat", self.trees.base, candidate),
                    "candidate_commit": candidate, "verification_audit": proof["audit"],
                    "qa_checks_passed": sum(len(lane["checks"]) for lane in qa_results),
                    "planning_only": self.request["plan"],
                }, tier="fast" if checks and len(self.tasks) == 1 and not self.decisions else None, attempt=revision)
                self.state.set("result", result)
                if result["verdict"] == "pass":
                    break
                feedback = result["remaining"] or [result["summary"]]
            if revision >= self.options["max_revisions"]:
                raise TeamError("Delivery acceptance failed after the configured revisions. See the worktrees and logs.")
            if candidate not in rejected:
                rejected.append(candidate)
                self.state.set("rejected_candidates", rejected)
            self.state.event("verification_rejected", head=candidate, failures=len(feedback))
            self.phase("delivery repair")
            pending = {"rejected": candidate, "feedback": feedback, "targets": targets}
            self.state.set("pending_repair", pending)
            await self.repair_delivery(**pending)
            self.state.set("pending_repair", None)
        if head(self.trees.integration) != candidate or dirty_paths(self.trees.integration):
            raise TeamError("The worktree changed after verification. Inspect it before delivery or release.")
        if not self.request["plan"]:
            self.accepted_runtime(candidate)
        self.state.set("head", candidate)
        if self.request["release"]:
            self.check_pause()
            if continuous and not checks and not qa_results:
                raise TeamError("No executable checks ran for the SOTA release")
            if continuous:
                with self.state.db:
                    self.state.db.execute("BEGIN IMMEDIATE")
                    self.check_pause()
                    self.state._set("data", "release_head", candidate)
            else:
                self.state.set("release_head", candidate)
            self.phase("release")
            results = await self.commands("release", 0)
            if any(command["exit"] for command in results):
                raise TeamError("Release command failed. Inspect its log and external effects before starting another release.")
        self.phase("complete")
        self.write_report()

    def save_verification(self, proof, frozen):
        if self.quality == "max":
            directory = self.state.path / "verification"
            directory.mkdir(exist_ok=True)
            report = directory / (proof["head"] + ".json")
            pending = report.with_suffix(".tmp")
            pending.write_text(json.dumps({**proof, "frozen_plan": frozen}, indent=2, ensure_ascii=False) + "\n",
                               encoding="utf-8")
            pending.replace(report)
            proof["report"] = str(report)
        self.state.set("verification", proof)

    def design_changed(self, baseline):
        paths = {path for task in self.tasks.values() if task["stream"] == "design" for path in task["paths"]}
        if not paths:
            return False
        return bool(git_text(self.trees.integration, "--literal-pathspecs", "diff", "--name-only", baseline,
                             "HEAD", "--", *sorted(paths)))

    def write_report(self):
        result = self.state.get("result")
        lines = [
            "# Delivery", "", result["summary"], "",
            f"Branch: `{self.trees.branch}`  ",
            f"Commit: `{self.state.get('head')}`", "",
            "## Acceptance", "", *[f"- {item}" for item in self.route["acceptance"]], "",
        ]
        if board := self.state.get("mission"):
            lines.extend(["## Product areas", "", f"Manager evidence before final checks on `{board['ready']['head']}`.", ""])
            for area in board["charter"]["areas"]:
                lines.extend([f"### {area['id']}", "", area["objective"], "",
                              *[f"- {text}" for text in board["ready"]["areas"][area["id"]]], ""])
            for wave in board["waves"]:
                lines.extend([f"### Wave {wave['number']}", ""])
                for key in wave["tasks"]:
                    task = self.tasks[key]
                    lines.append(f"- {task['priority'].upper()} {key} · {task['role']} · {task['reason']}")
                lines.append("")
            audit = self.state.get("mission_audit")
            lines.extend(["## Final audit", "", f"Audited commit {audit['head']}.", "",
                          *[f"- {item}" for item in audit["evidence"]], ""])
        if guide := self.state.get("project_guide"):
            lines.extend([f"Project guide `{guide['path']}` at SHA-256 `{guide['sha256']}`.", ""])
        if self.quality == "max":
            proof = self.state.get("verification") or {}
            lines.extend(["## Independent verification", "", f"Verified commit `{proof['head']}`.", ""])
            for lane in proof["lanes"]:
                for check in lane["checks"]:
                    refs = ", ".join(check["criterion_ids"])
                    lines.append(f"- {lane['lane']}/{check['id']} · {refs} · {check['verdict']} · {check['criterion']}")
            audit = proof.get("audit") or {}
            lines.extend(["", *[f"- {item}" for item in audit.get("evidence", [])], ""])
            if report := proof.get("report"):
                lines.extend([f"Verification record `{report}`.", ""])
        for title, items in (
            ("Evidence", result["evidence"]), ("Assumptions", self.route["assumptions"]),
            ("Decisions", self.decisions.get("decisions", [])),
            ("Open risks", self.decisions.get("unresolved_risks", []) + result["remaining"]),
            ("Artifacts", [item["name"] for item in self.artifacts()]),
        ):
            if items:
                lines.extend([f"## {title}", "", *[f"- {item}" for item in items], ""])
        for task_id in self.tasks:
            packet = self.state.get(f"done/{task_id}")
            lines.extend([f"## {task_id}", "", packet["result"]["summary"], "",
                          *[f"- {item}" for item in packet["result"]["evidence"]], ""])
            if packet["review"]:
                lines.extend(["Review evidence", "", *[f"- {item}" for item in packet["review"]["evidence"]], ""])
        if consultation := self.state.get("consultation"):
            lines.extend(["## Consultation", ""])
            for actor, challenge in consultation["challenges"].items():
                lines.extend([f"### {actor}", "", challenge["recommendation"], "",
                              *[f"- {item}" for item in challenge["objections"]], "",
                              *[f"- {item}" for item in challenge["evidence"]], ""])
        report = self.state.path / "delivery.md"
        report.write_text("\n".join(lines), encoding="utf-8")
        self.state.set("report", str(report))
