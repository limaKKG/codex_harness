from hashlib import sha256

from . import TeamError
from .probes import run_probe
from .state import encode
from .verification import (
    LANES, MAX_TARGETS, acceptance_criteria, baseline_evidence, candidate_evidence, validate_qa_plan,
)


def digest(value):
    return sha256(encode(value).encode("utf-8")).hexdigest()


class QualityGate:
    """Collect blinded QA plans and replay them against exact Git snapshots."""

    def __init__(self, runner):
        self.runner = runner
        self.state = runner.state
        self.trees = runner.trees
        self.writers = {key: task for key, task in runner.tasks.items() if task["mode"] == "write"}
        self.criteria = acceptance_criteria(self.writers)
        self.identity = digest({"base": self.trees.base, "terms": runner.route, "tasks": runner.tasks})
        self.regression = runner.route.get("requires_regression", False)
        self.lanes = {}

    async def plan_lanes(self):
        if not self.writers:
            return []
        return await self.runner.parallel([
            lambda lane=lane, remit=remit: self.plan_lane(lane, remit) for lane, remit in LANES.items()
        ])

    def validate_checks(self, result, lane, required=()):
        checks = validate_qa_plan(result, self.writers)["checks"]
        covered = {ref for check in checks for ref in check["criterion_ids"]}
        if missing := set(required) - covered:
            raise TeamError("Add executable checks covering: " + ", ".join(sorted(missing)))
        if lane == "behavior" and self.regression and all(c["expectation"] != "regression" for c in checks):
            raise TeamError("The requested behavior change needs at least one regression probe")
        return checks

    def validate_frozen(self, frozen, lane, required=()):
        if not isinstance(frozen, dict) or frozen.get("lane") != lane:
            raise TeamError(f"Unexpected frozen QA lane for {lane}")
        plan = {"summary": frozen.get("summary"), "checks": frozen.get("checks"), "questions": []}
        checks = self.validate_checks(plan, lane, required)
        evidence = frozen.get("baseline")
        if not isinstance(evidence, list) or len(checks) != len(evidence):
            raise TeamError(f"Missing baseline evidence for QA lane {lane}")
        baseline = []
        for original, check, entry in zip(plan["checks"], checks, evidence):
            receipt = entry.get("receipt") if isinstance(entry, dict) else None
            if not isinstance(receipt, dict) or receipt.get("head") != self.trees.base:
                raise TeamError(f"QA lane {lane} needs receipts from the original baseline")
            if "criterion_ids" not in original:
                # Legacy receipts were indexed by the exact command, task graph and commit.
                key = self.probe_key(lane, self.trees.base, check, "baseline")
                if self.state.get(key) != receipt:
                    raise TeamError(f"Cannot bind the legacy baseline receipt for {lane}/{check['id']}")
                receipt = {**receipt, "check_digest": digest(check)}
                entry = {**entry, "criterion_ids": check["criterion_ids"], "receipt": receipt}
            result = baseline_evidence(check, receipt)
            if receipt.get("check_digest") != digest(check) or result["verdict"] != "pass" or result != entry:
                raise TeamError(f"Invalid baseline evidence for {lane}/{check['id']}")
            baseline.append(result)
        return {**frozen, "checks": checks, "baseline": baseline}

    async def plan_lane(self, lane, remit, required=()):
        key = f"qa/{self.identity}/plans/{lane}"
        if frozen := self.state.get(key):
            return self.validate_frozen(frozen, lane, required)

        base = self.trees.base
        feedback = []
        for revision in range(self.runner.options["max_revisions"] + 1):
            result = await self.runner.ask(
                "qa_plan", f"{key}/{revision}", f"qa/{lane}", "qa_engineer", self.trees.snapshot(base),
                {"lane": lane, "remit": remit, "terms": self.runner.route, "tasks": self.writers,
                 "acceptance_criteria": self.criteria, "required_criterion_ids": list(required),
                 "required_targets": sorted({ref.partition("#")[0] for ref in required}),
                 "requires_regression": self.regression,
                 "original_commit": base, "baseline_feedback": feedback},
                validator=lambda data: self.validate_checks(data, lane, required),
            )
            checks = self.validate_checks(result, lane, required)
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
        expected = set(LANES) if self.writers else set()
        if len(lanes) != len(expected) or {item["lane"] for item in lanes} != expected:
            raise TeamError("Incomplete independent QA lanes")
        frozen = {item["lane"]: self.validate_frozen(item, item["lane"]) for item in lanes}
        covered = {ref for item in frozen.values() for check in item["checks"] for ref in check["criterion_ids"]}
        missing = sorted(self.criteria.keys() - covered)
        for index, start in enumerate(range(0, len(missing), MAX_TARGETS), 1):
            name = f"coverage-{index}"
            required = missing[start:start + MAX_TARGETS]
            extra = await self.plan_lane(name, "Add executable assertions for each missing criterion.", required)
            frozen[name] = self.validate_frozen(extra, name, required)
        plan = {name: lane["checks"] for name, lane in frozen.items()}
        fingerprint = digest({"identity": self.identity, "criteria": self.criteria, "checks": plan})
        if prior := self.state.get("qa_frozen"):
            expected_digest = fingerprint
            if "acceptance_criteria" not in prior:
                legacy = {key: [{k: v for k, v in check.items() if k != "criterion_ids"} for check in checks]
                          for key, checks in plan.items()}
                expected_digest = digest(legacy)
            if prior.get("digest") != expected_digest:
                raise TeamError("The frozen QA plan changed during this run")
        self.lanes = frozen
        self.state.set("qa_frozen", {"digest": fingerprint, "acceptance_criteria": self.criteria,
                                     "lanes": list(frozen.values())})

    def probe_key(self, lane, commit, check, phase):
        command_id = digest(check["argv"])[:16]
        return f"qa/{self.identity}/{phase}/{commit}/{lane}/{check['id']}/{command_id}"

    async def probe(self, lane, commit, check, phase):
        key = self.probe_key(lane, commit, check, phase)
        evaluate = baseline_evidence if phase == "baseline" else candidate_evidence
        cached = self.state.get(key)
        if (cached and cached.get("head") == commit and cached.get("check_digest") == digest(check)
                and evaluate(check, cached)["verdict"] == "pass"):
            return cached
        suffix = f"qa-{lane}-{check['id']}-{digest(check['argv'])[:16]}"
        number = (cached or {}).get("attempt", 0)
        for number in range(number + 1, number + 3):
            name = f"{suffix}-{number}"
            log = self.state.path / "logs" / phase / commit / (name + ".log")
            scratch = self.state.path / "scratch" / phase / commit / name
            cwd = self.trees.snapshot(commit, name)
            self.state.event("qa_probe_start", f"qa/{lane}", head=commit, phase=phase, check=check["id"],
                             criterion_ids=check["criterion_ids"])
            receipt = await run_probe(self.state.get("binary"), cwd, check["argv"], log, scratch,
                                      self.runner.options["check_timeout"], expected_head=commit)
            if receipt.get("head") != commit:
                raise TeamError(f"QA probe {lane}/{check['id']} returned evidence for a different commit")
            receipt["check_digest"] = digest(check)
            receipt["attempt"] = number
            self.state.set(key, receipt)
            verdict = evaluate(check, receipt)["verdict"]
            self.state.event("qa_probe_end", f"qa/{lane}", head=commit, phase=phase, check=check["id"],
                             exit_code=receipt["exit"], status=receipt["kind"], expectation=check["expectation"],
                             verdict=verdict, criterion_ids=check["criterion_ids"])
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
    fields = ("id", "criterion", "criterion_ids", "expectation", "targets", "verdict", "reason")
    detail = {key: entry[key] for key in fields}
    detail.update(exit=receipt["exit"], status=receipt["kind"], log=receipt["log"], head=receipt["head"])
    if output:
        detail["output"] = receipt["tail"][-1200:]
    return detail
