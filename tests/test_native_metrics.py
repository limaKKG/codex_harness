from pathlib import Path
import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from codex_team.git import git
from codex_team.metrics import replay
from codex_team.state import State, state_root

TEAM = Path(__file__).resolve().parents[1] / "team"


def event(time, kind, task=None, **data):
    if task:
        data["task"] = task
    return {"time": time, "kind": "native_" + kind, "data": data}


class ReplayTest(unittest.TestCase):
    def test_overlap_extensions_retry_and_revision_after_refill(self):
        tasks = {key: {"status": "integrated", "depends_on": ["a"] if key == "c" else []} for key in "abc"}
        events = [
            event(0, "started"), event(1, "planned", tasks=2), event(2, "claimed", "a"),
            event(3, "submitted", "a", revision=1), event(4, "review_started", "a", revision=1),
            event(5, "claimed", "b"), event(6, "reviewed", "a", revision=1, verdict="revise"),
            event(7, "planned", tasks=3, extended=True), event(8, "submitted", "a", revision=2),
            event(9, "review_started", "a", revision=2), event(10, "submitted", "b", revision=1),
            event(11, "review_started", "b", revision=1), event(12, "review_started", "b", revision=1),
            event(13, "question"), event(14, "reviewed", "a", revision=2, verdict="pass"),
            event(15, "reviewed", "b", revision=1, verdict="pass"), event(16, "integrated", "b"),
            event(17, "integrated", "a"), event(18, "claimed", "c"), event(19, "retried", "c", attempt=1),
            event(20, "claimed", "c"), event(21, "submitted", "c", revision=1),
            event(24, "reviewed", "c", revision=1, verdict="pass"), event(25, "integrated", "c"),
            event(26, "check_started", index=1), event(29, "check_completed", index=1, exit_code=1),
            event(31, "check_started", index=1), event(34, "check_completed", index=1, exit_code=0),
            event(36, "finished"),
        ]
        result = replay(tasks, events, parallel=1)
        self.assertEqual(result["gaps"], [])
        self.assertEqual(result["elapsed_seconds"], 36)
        self.assertEqual(result["peak_occupied"], 2)
        self.assertEqual(result["peak_dependency_ready_at_capacity"], 1)
        self.assertEqual(result["seconds"], {
            "at_capacity": 8, "dependency_ready_at_capacity": 1, "dependency_ready_with_open_slots": 5,
            "pending_verdict": 13, "review_started": 8, "pending_integration": 4,
        })
        self.assertEqual(result["checks"], {"started": 2, "completed": 2, "failed": 1, "timed": 2, "seconds": 6})
        self.assertEqual(result["counts"]["extensions"], 1)
        self.assertEqual(result["counts"]["retries"], 1)
        a, b, c = result["tasks"].values()
        self.assertEqual(a["claimed_seconds"], 3)
        self.assertEqual(a["submissions"][1]["pending_integration_seconds"], 3)
        self.assertEqual(b["dependency_ready_seconds"], 4)
        self.assertEqual(b["dependency_ready_with_open_slots_seconds"], 3)
        self.assertEqual(b["submissions"][0]["review_queue_seconds"], 1)
        self.assertEqual(b["submissions"][0]["review_started_seconds"], 4)
        self.assertEqual(c["dependency_ready_seconds"], 2)
        legacy, = c["submissions"]
        self.assertEqual((legacy["attempt"], legacy["pending_verdict_seconds"]), (1, 3))
        self.assertIsNone(legacy["review_queue_seconds"])
        self.assertIsNone(legacy["review_started_seconds"])

    def test_replacement_plan_does_not_backdate_new_tasks_or_credit_stale_review(self):
        tasks = {"new": {"status": "submitted", "depends_on": []}}
        events = [event(1, "planned", tasks=3), event(5, "planned", tasks=1), event(7, "claimed", "new"),
                  event(9, "submitted", "new", revision=2), event(10, "review_started", "new", revision=1),
                  event(13, "note")]
        result = replay(tasks, events, parallel=2)
        self.assertEqual(result["gaps"], ["superseded_plan", "unmatched_review"])
        self.assertEqual(result["tasks"]["new"]["dependency_ready_seconds"], 2)
        self.assertEqual(result["seconds"]["pending_verdict"], 4)
        self.assertIsNone(result["seconds"]["review_started"])

    def test_conflict_retry_and_repair_create_distinct_waits(self):
        tasks = {"a": {"status": "integrated", "depends_on": []},
                 "repair": {"status": "queued", "depends_on": ["a"]}}
        events = [event(0, "planned", tasks=1), event(1, "claimed", "a"), event(2, "submitted", "a", revision=1),
                  event(3, "reviewed", "a", revision=1, verdict="pass"), event(4, "conflict", "a"),
                  event(8, "retried", "a", attempt=1), event(9, "claimed", "a"), event(10, "submitted", "a", revision=2),
                  event(11, "reviewed", "a", revision=2, verdict="pass"), event(12, "integrated", "a"),
                  event(16, "repair_planned", "repair"), event(19, "note")]
        result = replay(tasks, events, parallel=1)
        self.assertEqual(result["gaps"], [])
        self.assertEqual(result["counts"]["conflicts"], 1)
        self.assertEqual(result["counts"]["repairs"], 1)
        self.assertEqual(result["tasks"]["a"]["dependency_ready_seconds"], 2)
        self.assertEqual(result["tasks"]["repair"]["dependency_ready_seconds"], 3)

    def test_incomplete_check_or_broken_clock_does_not_invent_durations(self):
        events = [event(1, "started"), event(2, "check_started", index=1)]
        result = replay({}, events, parallel=2)
        self.assertIsNone(result["checks"]["seconds"])
        self.assertIn("incomplete_check_timing", result["gaps"])
        for invalid in ([], events[::-1]):
            result = replay({}, invalid, parallel=2)
            self.assertIsNone(result["elapsed_seconds"])
            self.assertIsNone(result["seconds"]["at_capacity"])
            self.assertIn("insufficient_or_invalid_timestamps", result["gaps"])

    def test_partial_history_keeps_observed_attempt_without_fabricating_review_time(self):
        tasks = {"a": {"status": "integrated", "depends_on": []}}
        events = [event(1, "claimed", "a"), event(2, "retried", "a", attempt=2),
                  event(3, "submitted", "a", revision=3), event(4, "integrated", "a")]
        result = replay(tasks, events, parallel=1)
        self.assertCountEqual(result["gaps"], ["claim_without_availability", "missing_retry",
                                                "submission_without_claim", "integration_without_review"])
        submission, = result["tasks"]["a"]["submissions"]
        self.assertEqual(submission["attempt"], 2)
        self.assertIsNone(submission["review_queue_seconds"])
        self.assertIsNone(submission["review_started_seconds"])


class MetricsCliTest(unittest.TestCase):
    def test_review_start_signals_only_current_submission_and_metrics_are_read_only(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, CODEX_TEAM_STATE=str(root / "state")))
        repo = root / "repo"
        (repo / ".codex-team").mkdir(parents=True)
        (repo / ".codex-team/team.toml").write_text('[run]\nchecks = [["python3", "-c", "print(6789)"]]\n')
        git(repo, "init", "-b", "main")
        git(repo, "commit", "--allow-empty", "-m", "fixture")

        def work(command, *args, payload=None, expected=0):
            cmd = [str(TEAM), "work", command]
            if command != "start":
                cmd.append(run)
            result = subprocess.run([*cmd, *args], cwd=repo, capture_output=True, text=True, timeout=30, input=payload)
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
            return result.stderr if expected else json.loads(result.stdout)

        run = work("start", "--provider", "codex", "--brief", "private-brief")["id"]
        task = {"id": "item", "title": "private-title", "role": "team_analyst", "mode": "read",
                "paths": [], "depends_on": [], "acceptance": ["private-criterion"], "skills": []}
        work("plan", "--file", "-", payload=json.dumps({"tasks": [task]}))
        work("claim", "item", "--agent", "private-author")
        first = work("submit", "item", "--agent", "private-author", "--summary", "private-summary")["submission"]
        start = ("review-start", "item", "--submission", first, "--agent")
        self.assertIn("different", work(*start, "private-author", expected=1))
        self.assertEqual(work(*start, "private-first"), work(*start, "private-first"))
        work(*start, "private-next")
        current = work("show", "--compact")["board"]["item"]
        self.assertEqual(current["review_start"], {"agent": "private-next", "revision": 1})
        self.assertEqual(current["status"], "submitted")
        self.assertIn("approval", work("integrate", "item", expected=1))
        with State(state_root(repo), run) as state, state.lock():
            before = state.db.execute("PRAGMA data_version").fetchone()[0]
            metrics = work("metrics")
            self.assertEqual(metrics, work("metrics"))
            self.assertEqual(before, state.db.execute("PRAGMA data_version").fetchone()[0])
        self.assertEqual(metrics["counts"]["review_starts"], 2)
        self.assertNotIn("private-", json.dumps(metrics))
        self.assertNotIn(first, json.dumps(metrics))
        self.assertIsNone(metrics["usage"])

        final = work("submit", "item", "--agent", "private-author", "--summary", "private-final")["submission"]
        self.assertNotIn("review_start", work("show")["board"]["item"])
        self.assertIn("token", work(*start, "private-next", expected=1))
        work("review", "item", "--submission", final, "--agent", "private-reviewer",
             "--verdict", "pass", "--evidence", "private-proof")
        self.assertIn("pending", work("review-start", "item", "--agent", "new", "--submission", final, expected=1))
        head = work("integrate", "item")["head"]
        work("check")
        finish = ("finish", "--head", head, "--evidence", "private-audit", "--agent")
        self.assertIn("independent", work(*finish, "private-first", expected=1))
        work(*finish, "private-auditor")
        report = work("metrics")
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["gaps"], [])
        self.assertEqual(report["checks"]["timed"], 1)
        self.assertNotIn("private-", json.dumps(report))
        superseded, accepted = report["tasks"]["item"]["submissions"]
        self.assertIsNone(superseded["verdict"])
        self.assertEqual(accepted["verdict"], "pass")
        self.assertIsNone(accepted["review_started_seconds"])
