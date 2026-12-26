"""Reopen the same SQLite run between attempts, including after cancellation."""

import asyncio
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from codex_team import TeamError
from codex_team.quality import QualityGate, digest
from codex_team.state import State, new_id
from codex_team.verification import REGRESSION_MARKER, baseline_evidence, candidate_evidence


CHECK = {"id": "test", "criterion": "accept input", "targets": ["core/parse"],
         "criterion_ids": ["core/parse#1"], "expectation": "regression", "argv": ["python3", "test.py"]}


def result(kind="completed", code=0, **extra):
    return {"head": "base", "kind": kind, "exit": code, "tail": "", "log": "probe.log",
            "regression_marker": False, **extra}


TIMEOUT = result("timeout", 124)
RED = result(code=1, regression_marker=True)


class ReceiptTest(unittest.TestCase):
    def test_strict_verdicts_and_legacy_evidence(self):
        invariant = dict(CHECK, expectation="invariant")
        for bad in (-1, 256, True, 0.0, None, "0"):
            self.assertEqual(baseline_evidence(invariant, {"exit": bad})["verdict"], "revise")
        for bad in (1, 0, "true", None, [], {}):
            for fn, expectation in ((candidate_evidence, CHECK), (baseline_evidence, invariant)):
                self.assertEqual(fn(expectation, result(regression_marker=bad))["verdict"], "revise")
        self.assertEqual(candidate_evidence(CHECK, {"exit": 0, "tail": None})["verdict"], "revise")
        self.assertEqual(baseline_evidence(invariant, {"exit": 255})["verdict"], "pass")
        self.assertEqual(baseline_evidence(CHECK, {"exit": 1, "tail": REGRESSION_MARKER})["verdict"], "pass")
        self.assertEqual(candidate_evidence(CHECK, {"exit": 0})["verdict"], "pass")


class ReplayTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.run_id = new_id()
        with State(self.root, self.run_id, create=True) as state:
            state.set("binary", "codex")
        self.worker = self.enterContext(patch("codex_team.quality.run_probe"))

    def open(self):
        return State(self.root, self.run_id)

    def gate(self, state):
        trees = SimpleNamespace(base="base", snapshot=lambda commit, label="read": self.root / label)
        return QualityGate(SimpleNamespace(state=state, trees=trees, route={},
                                           tasks={"core/parse": {"mode": "write", "acceptance": ["accept input"]}},
                                           options={"check_timeout": 10}))

    async def probe(self, phase="candidate", check=CHECK, head="base"):
        with self.open() as state:
            return await self.gate(state).probe("behavior", head, check, phase)

    async def test_terminal_success_and_failure_reuse_on_both_sides(self):
        self.worker.side_effect = [RED.copy(), result(), result(), RED.copy()]
        for phase in ("candidate", "baseline"):
            for name in ("yes", "no"):
                check = dict(CHECK, id=name)
                first = await self.probe(phase, check)
                self.assertEqual(first, await self.probe(phase, check))
        self.assertEqual(self.worker.await_count, 4)
        with self.open() as state:
            kinds = [e["kind"] for e in state.events()]
            self.assertEqual(kinds.count("qa_probe_start"), 4)
            self.assertEqual(kinds.count("qa_probe_end"), 4)

    async def test_transient_exhaustion_and_new_commit(self):
        self.worker.side_effect = [TIMEOUT.copy(), result("sandbox_error", 125), result(head="new")]
        last = await self.probe()
        self.assertEqual((last["kind"], last["attempt"]), ("sandbox_error", 2))
        self.assertEqual(await self.probe(), last)
        self.assertEqual(self.worker.await_count, 2)
        self.assertEqual((await self.probe(head="new"))["attempt"], 1)

    async def test_interruption_charges_the_attempt_before_reopen(self):
        self.worker.side_effect = [asyncio.CancelledError(), TIMEOUT.copy(), result()]
        with self.assertRaises(asyncio.CancelledError):
            await self.probe()
        last = await self.probe()
        self.assertEqual((last["attempt"], last["kind"]), (2, "timeout"))
        self.assertEqual(await self.probe(), last)
        self.assertEqual(self.worker.await_count, 2)

    async def test_full_check_identity_and_isolated_scratch(self):
        self.worker.side_effect = [RED.copy(), result(), result()]
        first = await self.probe()
        other = await self.probe(check=dict(CHECK, criterion="different"))
        self.assertEqual(other["attempt"], 1)
        self.assertEqual(first, await self.probe())
        self.assertEqual(self.worker.await_count, 2)
        a, b = [call.args for call in self.worker.await_args_list]
        self.assertNotEqual(a[3], b[3])
        self.assertNotEqual(a[4], b[4])

    async def test_malformed_cache_fails_closed(self):
        for changes in ({"attempt": True}, {"attempt": 0}, {"attempt": 3}, {"attempt": None},
                        {"regression_marker": 1}, {"tail": 4}, {"kind": "unknown"}, {"exit": -1}):
            with self.open() as state:
                key = self.gate(state).probe_key("behavior", "base", CHECK, "candidate")
                state.set(key, {**result(attempt=1, check_digest=digest(CHECK)), **changes})
            with self.subTest(changes=changes), self.assertRaises(TeamError):
                await self.probe()
        self.worker.assert_not_awaited()

    async def test_stale_and_wrong_head_cannot_mask_failure(self):
        with self.open() as state:
            key = self.gate(state).probe_key("behavior", "base", CHECK, "candidate")
            state.set(key, result(head="other", attempt="bad", check_digest=digest(CHECK)))
        self.worker.side_effect = [result(head="other"), RED.copy()]
        with self.assertRaisesRegex(TeamError, "different commit"):
            await self.probe()
        self.assertEqual((await self.probe())["exit"], 1)

    async def test_unavailable_baseline_does_not_spend_qa_plan_revisions(self):
        from unittest.mock import AsyncMock

        self.worker.side_effect = [TIMEOUT.copy(), TIMEOUT.copy()]
        with self.open() as state:
            gate = self.gate(state)
            gate.runner.options["max_revisions"] = 3
            gate.runner.ask = AsyncMock(return_value={"summary": "plan", "checks": [CHECK], "questions": []})
            with self.assertRaisesRegex(TeamError, "exhausted"):
                await gate.plan_lane("behavior", "check inputs")
            gate.runner.ask.assert_awaited_once()
            self.assertEqual(self.worker.await_count, 2)
            self.assertIsNone(state.get(f"qa/{gate.identity}/plans/behavior"))

    async def test_only_unavailable_receipts_can_be_reopened(self):
        other = dict(CHECK, id="other")
        self.worker.side_effect = [TIMEOUT.copy(), TIMEOUT.copy(), RED.copy(), result()]
        await self.probe()
        failed = await self.probe(check=other)
        with self.open() as state:
            state.set("qa_retry_epoch", 1)
        self.assertEqual(await self.probe(check=other), failed)
        fresh = await self.probe()
        self.assertEqual((fresh["attempt"], fresh["exit"], fresh["retry_epoch"]), (1, 0, 1))
        self.assertEqual(await self.probe(), fresh)
        self.assertEqual(self.worker.await_count, 4)

    async def test_legacy_receipt_picks_up_the_last_slot_and_keeps_exhausted_results(self):
        other = dict(CHECK, id="old")
        with self.open() as state:
            gate = self.gate(state)
            for check, attempts in ((CHECK, 1), (other, 4)):
                key = gate.legacy_probe_key("behavior", "base", check, "candidate")
                state.set(key, {**TIMEOUT, "attempt": attempts, "check_digest": digest(check)})
        self.worker.return_value = result()
        self.assertEqual((await self.probe())["attempt"], 2)
        self.assertEqual((await self.probe(check=other))["attempt"], 4)
        self.worker.assert_awaited_once()

    async def test_concurrent_calls_share_one_receipt(self):
        async def complete(*args, **kwargs):
            await asyncio.sleep(0)
            return result()

        self.worker.side_effect = complete
        with self.open() as state:
            gate = self.gate(state)
            a, b = await asyncio.gather(*(gate.probe("behavior", "base", CHECK, "candidate") for _ in range(2)))
        self.assertEqual(a, b)
        self.worker.assert_awaited_once()

    async def test_invalid_frozen_diagnostic_cannot_be_credited(self):
        invariant = dict(CHECK, expectation="invariant")
        receipt = result(check_digest=digest(invariant), attempt=1, retry_epoch=0)
        evidence = baseline_evidence(invariant, receipt)
        frozen = dict(lane="adversarial", summary="check", checks=[invariant], baseline=[evidence])
        with self.open() as state:
            gate = self.gate(state)
            self.assertEqual(gate.validate_frozen(frozen, "adversarial"), frozen)
            del receipt["regression_marker"]
            with self.assertRaises(TeamError):
                gate.validate_frozen(frozen, "adversarial")
            receipt["regression_marker"] = 0
            with self.assertRaises(TeamError):
                gate.validate_frozen(frozen, "adversarial")

    async def test_unbound_legacy_and_conflicting_live_evidence_fail_closed(self):
        with self.open() as state:
            gate = self.gate(state)
            key = gate.legacy_probe_key("behavior", "base", CHECK, "candidate")
            old = result(attempt=1, check_digest=digest(CHECK))
            del old["regression_marker"]
            state.set(key, old)
        with self.assertRaises(TeamError):
            await self.probe()
        self.worker.assert_not_awaited()
        self.worker.return_value = result(head="new", check_digest=digest(dict(CHECK, criterion="other")))
        with self.assertRaises(TeamError):
            await self.probe(head="new")

    async def test_frozen_plan_rejects_future_epoch_or_conflicting_legacy_digest(self):
        with self.open() as state:
            gate = self.gate(state)
            fresh = {**RED, "attempt": 1, "retry_epoch": 2, "check_digest": digest(CHECK)}
            frozen = dict(lane="behavior", summary="check", checks=[CHECK], baseline=[baseline_evidence(CHECK, fresh)])
            with self.assertRaises(TeamError):
                gate.validate_frozen(frozen, "behavior")
            old = {k: v for k, v in CHECK.items() if k != "criterion_ids"}
            legacy = {**RED, "attempt": 1, "check_digest": digest(dict(old, criterion="other"))}
            state.set(gate.legacy_probe_key("behavior", "base", old, "baseline"), legacy)
            expected = baseline_evidence(CHECK, {**legacy, "check_digest": digest(CHECK)})
            frozen.update(checks=[old], baseline=[{**expected, "receipt": legacy}])
            with self.assertRaises(TeamError):
                gate.validate_frozen(frozen, "behavior")

    async def test_complete_lines_override_a_contradictory_false_marker(self):
        for tail in (f"intro\n{REGRESSION_MARKER}\r\nend", f"intro\n{REGRESSION_MARKER}", REGRESSION_MARKER):
            bad = result(tail=tail, attempt=1, check_digest=digest(CHECK))
            self.assertEqual(candidate_evidence(CHECK, bad)["verdict"], "revise")
            self.assertEqual(baseline_evidence(dict(CHECK, expectation="invariant"), bad)["verdict"], "revise")
            with self.open() as state:
                key = self.gate(state).probe_key("behavior", "base", CHECK, "candidate")
                state.set(key, bad)
            with self.assertRaises(TeamError):
                await self.probe()
        self.worker.assert_not_awaited()

    async def test_first_truncated_line_and_non_lf_separators_are_not_markers(self):
        for tail in ((REGRESSION_MARKER + "\n").ljust(4000), f"prefix\r{REGRESSION_MARKER}\n",
                     f"prefix\u2028{REGRESSION_MARKER}\n", f"prefix\n{REGRESSION_MARKER} suffix"):
            self.assertEqual(candidate_evidence(CHECK, result(tail=tail))["verdict"], "pass")
        self.assertEqual(candidate_evidence(CHECK, result(regression_marker=True, tail="after"))["verdict"],
                         "revise")

    async def test_unavailable_baseline_has_bounded_planning_and_a_recovery_path(self):
        from unittest.mock import AsyncMock

        for kind, code, asks in (("signal", -9, 1), ("modified_snapshot", 125, 1), ("launch_error", 127, 2)):
            with self.subTest(kind=kind), self.open() as state:
                gate = self.gate(state)
                gate.runner.options["max_revisions"] = 3
                check = dict(CHECK, id=kind.replace("_", "-"))
                gate.runner.ask = AsyncMock(return_value={"summary": "plan", "checks": [check], "questions": []})
                self.worker.return_value = result(kind, code)
                self.worker.reset_mock()
                with self.assertRaisesRegex(TeamError, r"--retry-qa.*probe\.log"):
                    await gate.plan_lane("behavior", "check inputs")
                self.assertEqual(gate.runner.ask.await_count, asks)
                self.worker.assert_awaited_once()
                self.assertIsNone(state.get(f"qa/{gate.identity}/plans/behavior"))

    async def test_unlaunchable_command_can_be_corrected_in_baseline_plan(self):
        from unittest.mock import AsyncMock

        with self.open() as state:
            gate = self.gate(state)
            gate.runner.options["max_revisions"] = 3
            corrected = dict(CHECK, argv=["python3", "fixed.py"])
            gate.runner.ask = AsyncMock(side_effect=[{"summary": "plan", "checks": [check], "questions": []}
                                                     for check in (CHECK, corrected)])
            self.worker.side_effect = [result("launch_error", 127), RED.copy()]
            frozen = await gate.plan_lane("behavior", "check inputs")
            self.assertEqual(frozen["checks"], [corrected])
            self.assertEqual(self.worker.await_count, 2)
