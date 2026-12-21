"""Run from the checkout with PYTHONPATH=. and LangGraph 1.3.5 in a disposable environment."""
import asyncio
import json
import statistics
import sys
import time
from importlib.metadata import version
from typing import TypedDict

from langgraph.func import entrypoint, task
from langgraph.graph import END, START, StateGraph

from codex_team.scheduler import run_graph

DELAYS = {"fast": 0.02, "slow": 0.10, "child": 0.06}
TASKS = {name: {"id": name, "depends_on": ["fast"] if name == "child" else []} for name in DELAYS}
CONFIG = {"max_concurrency": 2}


class State(TypedDict, total=False):
    fast: bool
    slow: bool
    child: bool


async def run():
    trace = []

    async def work(name):
        trace.append(name + "+")
        await asyncio.sleep(DELAYS[name])
        trace.append(name + "-")
        return True

    async def existing():
        return await run_graph(TASKS, (), 2, lambda item: work(item["id"]))

    def node(name):
        async def do_work(state):
            return {name: await work(name)}
        return do_work

    builder = StateGraph(State)
    for name in DELAYS:
        builder.add_node(name, node(name))
    for src, dst in [(START, "fast"), (START, "slow"), ("fast", "child"), ("slow", END), ("child", END)]:
        builder.add_edge(src, dst)
    graph = builder.compile()

    async def sequence(state):
        return {"fast": await work("fast"), "child": await work("child")}

    grouped = StateGraph(State)
    grouped.add_node("sequence", sequence)
    grouped.add_node("slow", node("slow"))
    for branch in ("sequence", "slow"):
        grouped.add_edge(START, branch)
        grouped.add_edge(branch, END)
    grouped = grouped.compile()

    @task
    async def job(name: str):
        return await work(name)

    @entrypoint()
    async def functional(_):
        fast, slow = job("fast"), job("slow")
        return {"fast": await fast, "child": await job("child"), "slow": await slow}

    variants = {"run_graph": existing, "StateGraph": lambda: graph.ainvoke({}, CONFIG),
                "Grouped": lambda: grouped.ainvoke({}, CONFIG),
                "Functional 2": lambda: functional.ainvoke({}, CONFIG),
                "Functional 3": lambda: functional.ainvoke({}, {"max_concurrency": 3})}
    samples = {key: [] for key in variants}
    names = list(variants)
    for repeat in range(11):
        for key in names:
            trace.clear()
            before = time.monotonic()
            result = await asyncio.wait_for(variants[key](), 3)
            elapsed = (time.monotonic() - before) * 1000
            assert result == {name: True for name in DELAYS}, result
            assert trace.index("fast-") < trace.index("child+")
            if repeat:
                samples[key].append({"ms": round(elapsed, 2), "trace": list(trace),
                                     "early": trace.index("child+") < trace.index("slow-")})
        names = names[1:] + names[:1]
    return {"python": sys.version.split()[0], "langgraph": version("langgraph"),
            "summary": {k: {"median_ms": statistics.median(x["ms"] for x in rows),
                            "child_before_slow_finish": sum(x["early"] for x in rows),
                            "n": len(rows)} for k, rows in samples.items()}, "samples": samples}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run()), indent=2))
