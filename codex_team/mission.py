from graphlib import TopologicalSorter

from . import TeamError
from .contracts import BOOL, QUESTIONS, TASK, TEXT, TEXTS, array, assert_acyclic, enum, record, validate_path, writer_overlaps
from .git import dirty_paths, head
from .routing import COMPLEXITIES, infer_purpose
from .settings import SLUG, STREAMS


AREA = record(id=TEXT, objective=TEXT, paths=TEXTS, acceptance=TEXTS)
ITEM = record(**TASK["properties"], priority=enum("p0", "p1", "p2"), reason=TEXT, complexity=enum(*COMPLEXITIES))
SCHEMAS = {
    "charter": record(objective=TEXT, acceptance=TEXTS, assumptions=TEXTS, requires_regression=BOOL,
                      areas=array(AREA), questions=QUESTIONS),
    "backlog": record(evidence=TEXTS, tasks=array(ITEM), questions=QUESTIONS),
    "goal_review": record(verdict=enum("pass", "revise"), findings=TEXTS, evidence=TEXTS, questions=QUESTIONS),
    "coordination": record(decisions=TEXTS, links=array(record(before=TEXT, after=TEXT)), questions=QUESTIONS),
}
INSTRUCTIONS = {
    "charter": (
        "Own the product goal. Inspect the repository, define measurable end-to-end acceptance and divide the "
        "goal by product surface or customer journey, not by profession. Each area gets its own product manager "
        "and can draw on the eligible specialists. Use exactly team_count areas when given, otherwise the smallest "
        "useful number up to max_teams. Give each a distinct lowercase slug, objective, acceptance, and the "
        "repo-relative file or directory paths it may change, including new files. Assign shared interfaces an "
        "owner. Empty paths mean read-only. Do not invent extra scope. Set requires_regression=true "
        "when adding or changing observable behavior, including bug fixes."
    ),
    "backlog": (
        "You are this area's product manager. Inspect the current integrated product, earlier work and mail. "
        "Compare each area criterion with actual evidence. Propose the next useful increment toward the goal "
        "including missing features, integration, recovery paths or verification. Give concrete evidence. Return "
        "only current tasks. Empty tasks certify the entire area is satisfied, with evidence for every criterion. "
        "In wave one assign at least one task, using a read-only check for an already complete area. "
        "Break independent outcomes into scoped tasks for the appropriate specialists. Prioritize p0 blockers, "
        "p1 core work and p2 finishing work. Give each a user-facing reason and observable acceptance. Keep "
        "tasks lean. Use unique local lowercase id slugs never reused across waves, a role from specialists, "
        "and only paths under this area's paths for writes. In planning_only use read tasks. Reference local "
        "ids or previously integrated area/id in depends_on. Tell other managers about interfaces via team_send. "
        "Describe cross-area needs in the brief so the director can order new peer tasks. Use $skill-name when needed. "
        "When design_review is true, ensure a design writer creates and reports an inspectable artifact. "
        "Do not repeat completed work, invent busywork, outsource planning or defer required work to the user."
    ),
    "goal_review": (
        "Independently inspect the exact integrated product against the original goal and every area criterion. "
        "Check whether the managers missed required features or left disconnected work. Reproduce key journeys. "
        "For planning_only assess the requested plan. Return pass with concrete evidence only if nothing required "
        "is missing. Otherwise return revise with specific findings to return to the product managers. "
        "Configured checks and final release audit follow this completeness review."
    ),
    "coordination": (
        "Coordinate the area backlogs. Set concrete cross-team interface decisions for this wave. Use exact "
        "area/id from the backlog in links. before must finish before after starts. Add only necessary edges, "
        "especially across teams. Align data shapes and user flows. Leave independent work parallel. "
        "All proposed work will execute. Duplicate responsibilities need specific instructions separating scope. "
        "Do not change the goal, authorize external actions, or declare completion."
    ),
}


def meaningful(values):
    return bool(values) and all(value.strip() for value in values)


def validate_charter(result, count):
    areas = result["areas"]
    if not 1 <= len(areas) <= (count or 10) or (count and len(areas) != count):
        raise TeamError("Use the requested team count or between one and ten areas in automatic mode")
    if not result["objective"].strip() or not meaningful(result["acceptance"]):
        raise TeamError("State a concrete objective and acceptance")
    seen = set()
    for area in areas:
        name = area["id"]
        if not SLUG.fullmatch(name) or name in seen or name in {"pm", "lead", "qa", "review", "repair"}:
            raise TeamError(f"Use a distinct area slug, not {name!r}")
        seen.add(name)
        if not area["objective"].strip() or not meaningful(area["acceptance"]):
            raise TeamError(f"Specify the outcome and acceptance for {name}")
        for path in area["paths"]:
            validate_path(path)


def backlog(result, area, roles, prior, planning, wave):
    name = area["id"]
    if not meaningful(result["evidence"]) or (wave == 1 and not result["tasks"]):
        raise TeamError(f"{name} needs evidence and an initial assignment")
    tasks = {}
    for raw in result["tasks"]:
        local = raw["id"]
        key = f"{name}/{local}"
        if not SLUG.fullmatch(local) or key in tasks or key in prior:
            raise TeamError(f"Use a fresh task slug for {key}")
        role = raw["role"]
        if role not in roles or not raw["brief"].strip() or not raw["reason"].strip() or not meaningful(raw["acceptance"]):
            raise TeamError(f"{key} needs an eligible specialist, reason, brief and concrete acceptance")
        if raw["mode"] == "write" and (planning or not raw["paths"]):
            raise TeamError(f"{key} requires writable scope and owned paths")
        for path in raw["paths"]:
            validate_path(path)
            if raw["mode"] == "write" and not any(
                path == root or path.startswith(root + "/") for root in area["paths"]
            ):
                raise TeamError(f"{key} cannot write {path} outside {name}")
        deps = [dep if "/" in dep else f"{name}/{dep}" for dep in raw["depends_on"]]
        tasks[key] = dict(raw, id=key, area=name, stream=roles[role], depends_on=list(dict.fromkeys(deps)),
                          purpose=infer_purpose(role, {**raw, "title": raw["brief"]}), wave=wave)
    assert_acyclic({key: [dep for dep in task["depends_on"] if dep not in prior] for key, task in tasks.items()})
    return tasks


def ordered(tasks, links, prior):
    current = {key: dict(task, depends_on=list(task["depends_on"])) for key, task in tasks.items()}
    for link in links:
        before, after = link["before"], link["after"]
        if after not in current or before not in current:
            raise TeamError("Each link must connect two task IDs in the current wave")
        deps = current[after]["depends_on"]
        if before not in deps:
            deps.append(before)
    graph = {key: [dep for dep in task["depends_on"] if dep not in prior] for key, task in current.items()}
    assert_acyclic(graph)
    index = {key: i for i, key in enumerate(current)}
    sorter = TopologicalSorter(graph)
    sorter.prepare()
    ready = []
    order = {}
    while sorter.is_active():
        ready.extend(sorter.get_ready())
        key = min(ready, key=lambda k: (current[k]["priority"], index[k]))
        ready.remove(key)
        order[key] = current[key]
        sorter.done(key)
    for (first, second), _ in writer_overlaps({**prior, **order}):
        if second in order and first not in order[second]["depends_on"]:
            order[second]["depends_on"].append(first)
    return order

class Mission:
    def __init__(self, runner):
        self.runner = runner
        self.state = runner.state
        self.cwd = runner.trees.integration
        self.options = runner.options
        self.request = runner.request
        self.roles = {role: stream for stream in self.request["allowed"]
                      for role in STREAMS[stream]["specialists"]}
        self.board = self.state.get("mission")

    def save(self):
        self.state.set("mission", self.board)

    def restore(self):
        runner = self.runner
        charter = self.board["charter"]
        runner.tasks = self.board["graph"]
        streams = list(dict.fromkeys(t["stream"] for t in runner.tasks.values()))
        runner.route = {**charter, "streams": [
            {"name": stream, "brief": STREAMS[stream]["description"], "after": []} for stream in streams
        ], "council": True}
        runner.decisions = {"decisions": [decision for w in self.board["waves"] for decision in w["decisions"]],
                            "unresolved_risks": []}
        runner.addresses = ["director", *["pm/" + area["id"] for area in charter["areas"]]]
        self.state.set("active_streams", streams)
        self.state.set("terms", runner.route)
        self.state.set("decisions", runner.decisions)
        runner.assign_skills()

    async def open(self):
        runner = self.runner
        runner.phase("product areas")
        count = self.request["sota"]["teams"]
        result = await runner.ask("charter", "mission/charter", "director", "director", self.cwd, {
            "team_count": count, "max_teams": count or 10, "specialists": self.roles,
            "planning_only": self.request["plan"], "max_tasks": self.options["max_tasks"],
            "required_streams": self.request["explicit"],
            "checks": self.options["checks"], "design_review": self.request["design_review"],
        }, tier="deep", validator=lambda data: validate_charter(data, count))
        self.board = {"charter": result, "waves": [], "graph": {}, "gaps": [], "ready": None}
        self.save()
        self.state.event("mission_open", "director", teams=[area["id"] for area in result["areas"]])

    def history(self, area=None):
        items = []
        for key, task in self.board["graph"].items():
            packet = self.state.get("done/" + key)
            if not packet:
                raise TeamError(f"Missing completed assignment {key}")
            item = {"id": key, "commit": packet["commit"], "brief": task["brief"][:350]}
            if area is None or area == task["area"]:
                item.update(summary=packet["result"]["summary"][:600],
                            evidence=[text[:300] for text in packet["result"]["evidence"][:3]])
            items.append(item)
        return items

    async def proposals(self, wave, key):
        runner = self.runner
        runner.phase("product backlogs")
        charter = self.board["charter"]
        areas = charter["areas"]
        graph = self.board["graph"]
        remaining = self.options["max_tasks"] - len(graph)

        async def manager(area):
            name = area["id"]
            return await runner.ask("backlog", f"{key}/pm/{name}", f"pm/{name}", "product_lead", self.cwd, {
                "area": area, "wave": wave, "charter": charter, "specialists": self.roles,
                "planning_only": self.request["plan"], "completed": self.history(name),
                "design_review": self.request["design_review"], "required_streams": self.request["explicit"],
                "coordination": runner.decisions["decisions"][-12:],
                "gaps": self.board["gaps"][-1:], "remaining_task_budget": remaining,
                "shared_team_count": len(areas),
            }, validator=lambda data: backlog(data, area, self.roles, graph, self.request["plan"], wave))

        results = await runner.collect_managers([lambda area=area: manager(area) for area in areas])
        tasks, evidence = {}, {}
        for area, result in zip(areas, results):
            tasks.update(backlog(result, area, self.roles, graph, self.request["plan"], wave))
            evidence[area["id"]] = result["evidence"]
        return tasks, evidence

    async def close(self, key, revision, evidence):
        runner = self.runner
        runner.phase("goal review")
        gaps = []
        missing = set(self.request["explicit"]) - set(self.state.get("active_streams", []))
        if missing:
            gaps.append("The requested streams still need work: " + ", ".join(sorted(missing)))
        if self.request["design_review"] and (not runner.artifacts("design") or not any(
                task["stream"] == "design" and task["mode"] == "write" for task in runner.tasks.values())):
            gaps.append("Design review needs a design writer to produce and report an inspectable artifact.")
        if not gaps:
            result = await runner.ask("goal_review", f"{key}/goal", f"goal/{revision}/{len(self.board['gaps'])}",
                                      "quality_lead", runner.trees.snapshot(revision), {
                "charter": self.board["charter"], "candidate_commit": revision,
                "area_evidence": evidence, "completed": self.history(),
                "planning_only": self.request["plan"], "previous_gaps": self.board["gaps"][-1:],
            }, tier="deep", validator=runner.verify_review)
            gaps = result["findings"]
        if gaps:
            if len(self.board["gaps"]) >= self.options["max_revisions"]:
                raise TeamError("Goal review still has open findings. " + " ".join(gaps)[:800])
            self.board["gaps"].append({"head": revision, "findings": gaps})
            self.state.event("mission_gaps", count=len(gaps), head=revision)
        else:
            self.board["ready"] = {"head": revision, "areas": evidence, "evidence": result["evidence"]}
            self.state.event("mission_ready", head=revision)
        self.save()

    async def plan(self):
        runner = self.runner
        wave = len(self.board["waves"]) + 1
        revision = head(self.cwd)
        key = f"mission/{wave}/{revision}/g{len(self.board['gaps'])}"
        tasks, evidence = await self.proposals(wave, key)
        if not tasks:
            await self.close(key, revision, evidence)
            return
        runner.phase("team coordination")
        graph = self.board["graph"]
        result = await runner.ask("coordination", f"{key}/coordination", "director", "director", self.cwd, {
            "wave": wave, "charter": self.board["charter"], "backlog": tasks,
            "area_evidence": evidence, "previous_decisions": runner.decisions["decisions"][-12:],
        }, tier="deep", validator=lambda data: ordered(tasks, data["links"], graph))
        batch = ordered(tasks, result["links"], graph)
        if head(self.cwd) != revision or dirty_paths(self.cwd):
            raise TeamError("Delivery tree changed during product planning")
        graph.update(batch)
        self.board["waves"].append({"number": wave, "base": revision, "tasks": list(batch),
                                    "assessments": evidence, "decisions": result["decisions"],
                                    "links": result["links"], "integrated": None})
        self.save()
        self.state.event("mission_wave", "director", wave=wave, tasks=list(batch), head=revision)
        self.restore()

    async def run(self):
        if not self.board:
            await self.open()
        self.restore()
        while not self.board["ready"]:
            self.runner.check_pause()
            waves = self.board["waves"]
            if not waves or waves[-1]["integrated"]:
                await self.plan()
                continue
            wave = waves[-1]
            for name, count in (("max_waves", wave["number"]), ("max_tasks", len(self.board["graph"]))):
                if count > self.options[name]:
                    flag = name.replace("_", "-")
                    raise TeamError(f"Open work requires --{flag} {count} or more. Resume with a larger limit.")
            await self.runner.execute()
            wave["integrated"] = head(self.cwd)
            self.save()
            self.state.event("mission_integrated", wave=wave["number"], head=wave["integrated"])
        if any(not self.state.get(f"done/{key}") for key in self.board["graph"]):
            raise TeamError("Unfinished assignments cannot enter delivery")
