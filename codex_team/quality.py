from hashlib import sha256

from . import TeamError
from .probes import run_probe
from .state import encode
from .verification import LANES, baseline_evidence, candidate_evidence, validate_qa_plan


def digest(value):
    return sha256(encode(value).encode("utf-8")).hexdigest()


class QualityGate:
    """Collect blinded QA plans and replay them against exact Git snapshots."""

    def __init__(self, runner):
        self.runner = runner
        self.state = runner.state
        self.trees = runner.trees
        self.writers = {key: task for key, task in runner.tasks.items() if task["mode"] == "write"}
        self.identity = digest({"base": self.trees.base, "terms": runner.route, "tasks": runner.tasks})
        self.regression = runner.route.get("requires_regression", False)
        self.lanes = {}

    async def plan_lanes(self):
        if not self.writers:
            return []
        return await self.runner.parallel([
            lambda lane=lane, remit=remit: self.plan_lane(lane, remit) for lane, remit in LANES.items()
        ])

    async def plan_lane(self, lane, remit, required=()):
        key = f"qa/{self.identity}/plans/{lane}"
        if frozen := self.state.get(key):
            return frozen

        def validate(result):
            validate_qa_plan(result, self.writers)
            probes = result["checks"]
            coverage = {task_id for check in probes for task_id in check["targets"]}
            if missing := set(required) - coverage:
                raise TeamError("Add executable checks covering: " + ", ".join(sorted(missing)))
            if lane == "behavior" and self.regression and all(c["expectation"] != "regression" for c in probes):
                raise TeamError("The requested behavior change needs at least one regression probe")

        base = self.trees.base
        feedback = []
        for revision in range(self.runner.options["max_revisions"] + 1):
            result = await self.runner.ask(
                "qa_plan", f"{key}/{revision}", f"qa/{lane}", "qa_engineer", self.trees.snapshot(base),
                {"lane": lane, "remit": remit, "terms": self.runner.route, "tasks": self.writers,
                 "required_targets": list(required), "requires_regression": self.regression,
                 "original_commit": base, "baseline_feedback": feedback},
                validator=validate,
            )
            checks = result["checks"]
            evidence = []
            for check in checks:
                receipt = await self.probe(lane, base, check, "baseline")
                evidence.append(baseline_evidence(check, receipt))
            rejected = [entry for entry in evidence if entry["verdict"] != "pass"]
            if not rejected:
                frozen = {"lane": lane, "summary": result["summary"], "checks": checks, "baseline": evidence}
                self.state.set(key, frozen)
                self.state.event("qa_plan_frozen", f"qa/{lane}", head=base, checks=len(checks))
                return frozen
            feedback = [compact_evidence(entry, output=True) for entry in rejected]
            self.state.event("qa_plan_revision", f"qa/{lane}", head=base, failures=len(feedback))
        reasons = " ".join(entry["reason"] for entry in feedback)
        raise TeamError(f"QA lane {lane} could not calibrate against the baseline. {reasons}")

    async def freeze(self, lanes):
        self.lanes = {lane["lane"]: lane for lane in lanes}
        coverage = {target for lane in lanes for check in lane["checks"] for target in check["targets"]}
        missing = sorted(self.writers.keys() - coverage)
        for index, start in enumerate(range(0, len(missing), 8), 1):
            name = f"coverage-{index}"
            self.lanes[name] = await self.plan_lane(
                name, "Close the missing acceptance coverage for the listed tasks.", missing[start:start + 8],
            )
        plan = {name: lane["checks"] for name, lane in self.lanes.items()}
        self.state.set("qa_frozen", {"digest": digest(plan), "lanes": list(self.lanes.values())})

    async def probe(self, lane, commit, check, phase):
        command_id = digest(check["argv"])[:16]
        key = f"qa/{self.identity}/{phase}/{commit}/{lane}/{check['id']}/{command_id}"
        evaluate = baseline_evidence if phase == "baseline" else candidate_evidence
        cached = self.state.get(key)
        if cached and cached.get("head") == commit and evaluate(check, cached)["verdict"] == "pass":
            return cached
        suffix = f"qa-{lane}-{check['id']}-{command_id}"
        number = (cached or {}).get("attempt", 0)
        for number in range(number + 1, number + 3):
            name = f"{suffix}-{number}"
            log = self.state.path / "logs" / phase / commit / (name + ".log")
            scratch = self.state.path / "scratch" / phase / commit / name
            cwd = self.trees.snapshot(commit, name)
            self.state.event("qa_probe_start", f"qa/{lane}", head=commit, phase=phase, check=check["id"])
            receipt = await run_probe(self.state.get("binary"), cwd, check["argv"], log, scratch,
                                      self.runner.options["check_timeout"], expected_head=commit)
            receipt["attempt"] = number
            self.state.set(key, receipt)
            verdict = evaluate(check, receipt)["verdict"]
            self.state.event("qa_probe_end", f"qa/{lane}", head=commit, phase=phase, check=check["id"],
                             exit_code=receipt["exit"], status=receipt["kind"], expectation=check["expectation"],
                             verdict=verdict)
            if receipt["kind"] not in {"sandbox_error", "timeout"}:
                break
        return receipt

    async def test(self, commit):
        async def check_lane(lane):
            results = []
            for check in lane["checks"]:
                receipt = await self.probe(lane["lane"], commit, check, "candidate")
                results.append(candidate_evidence(check, receipt))
            return {"lane": lane["lane"], "checks": results}

        return await self.runner.parallel([
            lambda lane=lane: check_lane(lane) for lane in self.lanes.values()
        ])


def compact_evidence(entry, *, output=False):
    receipt = entry["receipt"]
    detail = {key: entry[key] for key in ("id", "criterion", "expectation", "targets", "verdict", "reason")}
    detail.update(exit=receipt["exit"], status=receipt["kind"], log=receipt["log"])
    if output:
        detail["output"] = receipt["tail"][-1200:]
    return detail
