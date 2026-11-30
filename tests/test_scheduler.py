import asyncio
import unittest

from codex_team import TeamError
from codex_team.contracts import join_plan
from codex_team.scheduler import run_graph


def task_graph(**dependencies):
    return {key: {"id": key, "depends_on": value} for key, value in dependencies.items()}


class WaitingForUser(Exception):
    pass


class SchedulerTest(unittest.IsolatedAsyncioTestCase):
    async def test_releases_dependency_before_unrelated_slow_task_finishes(self):
        tasks = task_graph(fast=[], slow=[], dependent=["fast"])
        slow_started = asyncio.Event()
        release_slow = asyncio.Event()
        dependent_started = asyncio.Event()
        started = []
        active = set()
        peak = 0

        async def run(task):
            nonlocal peak
            name = task["id"]
            started.append(name)
            active.add(name)
            peak = max(peak, len(active))
            try:
                if name == "fast":
                    await slow_started.wait()
                elif name == "slow":
                    slow_started.set()
                    await release_slow.wait()
                else:
                    dependent_started.set()
                return name
            finally:
                active.remove(name)

        graph = asyncio.create_task(run_graph(tasks, [], 2, run))
        try:
            await asyncio.wait_for(dependent_started.wait(), timeout=2)
            self.assertIn("slow", active)
        finally:
            release_slow.set()
            outcomes = await asyncio.wait_for(graph, timeout=2)

        self.assertEqual(started, ["fast", "slow", "dependent"])
        self.assertEqual(peak, 2)
        self.assertEqual(outcomes, {name: name for name in tasks})

    async def test_failure_and_question_keep_unrelated_branch_running(self):
        tasks = task_graph(
            saved=[],
            asks=["saved"],
            breaks=[],
            after_question=["asks"],
            after_failure=["breaks"],
            independent=["saved"],
            final=["independent"],
        )
        question = WaitingForUser("Select a policy")
        failure = RuntimeError("Check failed")
        started = []

        async def run(task):
            name = task["id"]
            started.append(name)
            if name == "asks":
                raise question
            if name == "breaks":
                raise failure
            return name

        outcomes = await run_graph(tasks, ["saved"], 2, run)
        self.assertEqual(started, ["asks", "breaks", "independent", "final"])
        self.assertEqual(outcomes, {"asks": question, "breaks": failure, "independent": "independent", "final": "final"})

    async def test_cancellation_waits_for_active_tasks_to_exit(self):
        tasks = task_graph(one=[], two=[], queued=[])
        both_started = asyncio.Event()
        never = asyncio.Event()
        started = []
        stopped = []

        async def run(task):
            name = task["id"]
            started.append(name)
            if len(started) == 2:
                both_started.set()
            try:
                await never.wait()
            finally:
                stopped.append(name)

        graph = asyncio.create_task(run_graph(tasks, [], 2, run))
        try:
            await asyncio.wait_for(both_started.wait(), timeout=2)
        finally:
            graph.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await graph

        self.assertEqual(started, ["one", "two"])
        self.assertCountEqual(stopped, started)
class CrossStreamGraphTest(unittest.TestCase):
    def test_a_cross_stream_handoff_only_waits_for_the_named_task(self):
        route = {"streams": [{"name": "backend", "after": []}, {"name": "ml", "after": []}]}
        proposals = {
            "backend": {"tasks": [{"id": "contract", "depends_on": []},
                                  {"id": "migration", "depends_on": []}]},
            "ml": {"tasks": [{"id": "scoring", "depends_on": ["backend/contract"]}]},
        }
        graph = join_plan(route, proposals, 4)
        self.assertEqual(graph["ml/scoring"]["depends_on"], ["backend/contract"])
        proposals["backend"]["tasks"][0]["depends_on"] = ["ml/scoring"]
        with self.assertRaisesRegex(TeamError, "Cyclic dependencies"):
            join_plan(route, proposals, 4)

