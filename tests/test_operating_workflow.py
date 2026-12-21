import unittest

from codex_team.cli import event_line
from codex_team.metrics import replay


class OperatingTest(unittest.TestCase):
    def test_overlap_message_is_visible_in_the_live_cli(self):
        message = "Overlapping writers own shared/schema.json"
        event = {"kind": "writer_overlap", "actor": "director", "data": {"message": message}}
        self.assertIn(message, event_line(event))

    def test_eligibility_excludes_resources_held_during_review(self):
        tasks = {key: {"status": "integrated", "depends_on": [], "resources": ["phone"]} for key in "ab"}
        tasks["c"] = {"status": "integrated", "depends_on": ["a"]}
        events = []

        def emit(time, kind, key=None, **data):
            if key:
                data["task"] = key
            events.append({"kind": "native_" + kind, "time": time, "data": data})

        emit(0, "started")
        emit(1, "planned", tasks=3)
        emit(2, "claimed", "a")
        emit(3, "submitted", "a", revision=1)
        emit(6, "reviewed", "a", revision=1, verdict="pass")
        emit(7, "integrated", "a")
        emit(8, "claimed", "b")
        emit(10, "submitted", "b", revision=1)
        emit(11, "claimed", "c")
        emit(12, "reviewed", "b", revision=1, verdict="pass")
        emit(13, "integrated", "b")
        emit(14, "submitted", "c", revision=1)
        emit(15, "reviewed", "c", revision=1, verdict="pass")
        emit(16, "integrated", "c")
        result = replay(tasks, events, parallel=1)
        self.assertEqual(result["gaps"], [])
        self.assertEqual(result["seconds"]["dependency_ready_at_capacity"], 3)
        self.assertEqual(result["availability"], {"resource_blocked_seconds": 5,
                                                  "eligible_at_capacity_seconds": 2,
                                                  "eligible_with_open_slots_seconds": 3})
        self.assertEqual(result["longest_integrated_chain"], {"tasks": ["a", "c"],
                                                               "claim_to_integration_seconds": 10})
        tasks["c"]["resources"] = ["phone"]
        invalid = replay(tasks, events, parallel=1)
        self.assertIn("claim_without_availability", invalid["gaps"])
        self.assertIsNone(invalid["longest_integrated_chain"])
