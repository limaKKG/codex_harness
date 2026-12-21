import asyncio
from graphlib import TopologicalSorter
from itertools import islice


def native_open_slots(tasks, parallel):
    occupied = sum(task["status"] in {"claimed", "revise"} for task in tasks.values())
    return max(0, parallel - occupied)


def native_dispatch(tasks, ready, parallel, host_slots=None):
    """Prefer the longest remaining chains, preserving plan order on ties."""
    slots = native_open_slots(tasks, parallel)
    limit = slots if host_slots is None else min(slots, host_slots)
    graph = {key: task["depends_on"] for key, task in tasks.items()}
    order = list(TopologicalSorter(graph).static_order())

    # A branch waiting on a conflict cannot advance until the coordinator retries it.
    blocked = set()
    for key in order:
        if tasks[key]["status"] == "conflict" or blocked.intersection(graph[key]):
            blocked.add(key)
    depth = dict.fromkeys(tasks, 0)
    for key in reversed(order):
        if key not in blocked and tasks[key]["status"] == "queued":
            for dep in graph[key]:
                depth[dep] = max(depth[dep], depth[key] + 1)

    return {
        "open_slots": slots,
        "host_slots": host_slots,
        "recommend": sorted(ready, key=depth.__getitem__, reverse=True)[:limit],
        "review": [key for key, task in tasks.items() if task["status"] == "submitted"],
        "integrate": [key for key, task in tasks.items() if task["status"] == "reviewed"],
    }


async def run_graph(tasks, completed, parallel, run_task):
    """Run ready tasks in input order as slots open.

    The callback completes only after its work is available to dependents.
    Return results and exceptions for attempted tasks. Previously completed
    tasks and tasks whose prerequisites never succeeded are absent.
    """
    if type(parallel) is not int or parallel < 1:
        raise ValueError("parallel must be a positive integer")

    succeeded = set(completed)
    remaining = {key: set(task["depends_on"]) for key, task in tasks.items() if key not in succeeded}
    active = {}
    outcomes = {}
    try:
        while remaining or active:
            available = parallel - len(active)
            ready = (key for key, dependencies in remaining.items() if dependencies <= succeeded)
            for key in list(islice(ready, available)):
                del remaining[key]
                active[key] = asyncio.create_task(run_task(tasks[key]))
            if not active:
                break

            finished, _ = await asyncio.wait(active.values(), return_when=asyncio.FIRST_COMPLETED)
            for key, job in tuple(active.items()):
                if job not in finished:
                    continue
                del active[key]
                try:
                    outcomes[key] = job.result()
                except Exception as exc:
                    outcomes[key] = exc
                else:
                    succeeded.add(key)
    finally:
        if active:
            for job in active.values():
                job.cancel()
            await asyncio.gather(*active.values(), return_exceptions=True)

    return {key: outcomes[key] for key in tasks if key in outcomes}
