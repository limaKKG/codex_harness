from copy import deepcopy
import unittest

from codex_team import TeamError
from codex_team.verification import (
    MAX_ARGUMENT_BYTES,
    MAX_CHECKS,
    REGRESSION_MARKER,
    baseline_evidence,
    candidate_evidence,
    validate_qa_plan,
)


def check(expectation="regression", **changes):
    return {
        "id": "empty-input",
        "criterion": "Reject an empty identifier with a validation error",
        "argv": ["python3", "-c", "probe()", ""],
        "expectation": expectation,
        "targets": ["backend/input-validation"],
        **changes,
    }


def plan(*checks):
    return {"summary": "Test the public CLI validation contract", "checks": list(checks), "questions": []}


class VerificationTest(unittest.TestCase):
    def test_plan_preserves_empty_test_input(self):
        supplied = plan(check())
        before = deepcopy(supplied)
        validate_qa_plan(supplied)
        self.assertEqual(supplied, before)

    def test_plan_requires_distinct_bounded_checks(self):
        cases = (
            (plan(), "executable checks"),
            (plan(*(check(id=f"check-{n}") for n in range(MAX_CHECKS + 1))), "executable checks"),
            (plan(check(id="../escape")), "lowercase slug"),
            (plan(check(), check(argv=["pytest"])), "lowercase slug"),
            (plan(check(), check(id="duplicate")), "repeats a command"),
            (plan(check(criterion="  ")), "observable criterion"),
            (plan(check(argv=["  "])), "executable"),
            (plan(check(argv=["/usr/bin/true"])), "assertion"),
            (plan(check(argv=["python3", "\x00"])), "invalid or oversized"),
            (plan(check(argv=["python3", "ж" * MAX_ARGUMENT_BYTES])), "invalid or oversized"),
            (plan(check(targets=[])), "distinct task IDs"),
            (plan(check(targets=["backend/check", "backend/check"])), "distinct task IDs"),
            (plan(check(targets=["../other"])), "stream/task ID"),
            (plan(check(targets=["backend/nested/task"])), "stream/task ID"),
        )
        for supplied, error in cases:
            with self.subTest(error=error), self.assertRaisesRegex(TeamError, error):
                validate_qa_plan(supplied)

    def test_plan_checks_targets_against_owning_tasks(self):
        supplied = plan(check(targets=["backend/input-validation", "web/error-feedback"]))
        with self.assertRaisesRegex(TeamError, "unknown task web/error-feedback"):
            validate_qa_plan(supplied, {"backend/input-validation"})
        validate_qa_plan(supplied, {"backend/input-validation", "web/error-feedback"})

    def test_regression_baseline_requires_explicit_observed_failure(self):
        for receipt in (
            {"exit": 0, "tail": "green"},
            {"exit": 1, "tail": "ImportError: setup failed"},
            {"exit": 1, "tail": f"prefix {REGRESSION_MARKER}"},
            {"exit": 1, "tail": REGRESSION_MARKER, "regression_marker": False},
            {"exit": 1, "regression_marker": True, "kind": "sandbox_error"},
            {"exit": 71, "regression_marker": True},
            {"exit": 124, "regression_marker": True, "kind": "timeout"},
            {"exit": -9, "regression_marker": True},
        ):
            with self.subTest(receipt=receipt):
                self.assertEqual(baseline_evidence(check(), receipt)["verdict"], "revise")
        for receipt in (
            {"exit": 1, "tail": f"bad identifier accepted\n{REGRESSION_MARKER}\n"},
            {"exit": 1, "tail": "last unrelated line", "regression_marker": True},
        ):
            with self.subTest(receipt=receipt):
                self.assertEqual(baseline_evidence(check(), receipt)["verdict"], "pass")

    def test_invariant_baseline_is_diagnostic_only(self):
        result = baseline_evidence(check("invariant"), {"exit": 1, "kind": "completed"})
        self.assertEqual(result["verdict"], "pass")
        self.assertEqual(result["phase"], "baseline")
        self.assertIn("exit 1", result["reason"])
        failed = baseline_evidence(check("invariant"), {"exit": 127, "kind": "launch_error"})
        self.assertEqual(failed["verdict"], "revise")
        self.assertIn("launch_error", failed["reason"])

    def test_candidate_rejects_swallowed_failure_and_infrastructure_error(self):
        for receipt in (
            {"exit": 0, "regression_marker": True},
            {"exit": 0, "kind": "sandbox_error"},
            {"exit": 124, "kind": "timeout"},
            {"exit": 127, "kind": "launch_error"},
            {"exit": False},
        ):
            with self.subTest(receipt=receipt):
                self.assertEqual(candidate_evidence(check(), receipt)["verdict"], "revise")
        receipt = {"exit": 0, "kind": "completed", "head": "candidate"}
        for expectation in ("regression", "invariant"):
            with self.subTest(expectation=expectation):
                result = candidate_evidence(check(expectation), receipt)
                self.assertEqual(result["verdict"], "pass")
                self.assertEqual(result["receipt"], receipt)
                self.assertEqual(result["targets"], ["backend/input-validation"])
