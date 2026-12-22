import asyncio
from graphlib import TopologicalSorter
from itertools import islice


def native_active(tasks, *, auto=False):
    states = {"claimed", "revise", "submitted", "reviewed"} if auto else {"claimed", "revise"}
    return [key for key, task in tasks.items() if task["status"] in states]


def native_open_slots(tasks, parallel):
    return max(0, parallel - len(native_active(tasks)))


def task_pressure(task, parallel):
    weight = 1 + (task.get("mode") == "write")
    if task.get("complexity") in {"complex", "critical"} or task.get("purpose") in {"research", "diagnosis"}:
        weight += 1
    return min(weight, parallel)


def admit(tasks, ready, limit, owners, pressure, budget):
    selected, conflicts = [], {}
    for key in ready:
        resources = tasks[key].get("resources", ())
        blocked = {name: owners[name] for name in resources if name in owners}
        if blocked:
            conflicts[key] = blocked
            continue
        weight = task_pressure(tasks[key], budget) if budget else 0
        if len(selected) < limit and (not budget or pressure + weight <= budget):
            selected.append(key)
            owners.update(dict.fromkeys(resources, key))
            pressure += weight
    return selected, conflicts, pressure


def held_resources(tasks, *, states=None):
    """Keep resources through review. A historical replay supplies its own statuses."""
    items = states.items() if states is not None else ((key, task["status"]) for key, task in tasks.items())
    return {resource: key for key, status in items
            if status in {"claimed", "submitted", "revise", "reviewed", "conflict"}
            for resource in tasks[key].get("resources", ())}


def native_can_claim(tasks, key, parallel, *, auto=False):
    task = tasks[key]
    if task["status"] != "queued" or any(tasks[dep]["status"] != "integrated" for dep in task["depends_on"]):
        return False
    active = native_active(tasks, auto=auto)
    pressure = sum(task_pressure(tasks[item], parallel) for item in active) if auto else 0
    selected, _, _ = admit(tasks, [key], parallel - len(active), held_resources(tasks), pressure,
                           parallel if auto else None)
    return bool(selected)


def native_dispatch(tasks, ready, parallel, host_slots=None, reserve_review=0, *, auto=False):
    """Prefer the longest remaining chains, preserving plan order on ties."""
    active = native_active(tasks, auto=auto)
    slots = max(0, parallel - len(active))
    pending = [key for key, task in tasks.items() if task["status"] == "submitted"]
    integrate = [key for key, task in tasks.items() if task["status"] == "reviewed"]
    reviewing = [key for key in pending if tasks[key].get("review_start")]
    review = [key for key in pending if key not in reviewing]
    reserved = min(reserve_review, len(review), host_slots or 0)
    limit = slots if host_slots is None else min(slots, host_slots - reserved)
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

    # Do not let a contended device hide a lower-ranked, independent assignment.
    held = pending + integrate if auto else []
    held_pressure = sum(task_pressure(tasks[key], parallel) for key in held)
    pressure = sum(task_pressure(tasks[key], parallel) for key in active) if auto else 0
    recommend, contention, projected = admit(
        tasks, sorted(ready, key=depth.__getitem__, reverse=True), limit,
        held_resources(tasks), pressure, parallel if auto else None,
    )

    return {
        "open_slots": slots,
        "host_slots": host_slots,
        "recommend": recommend,
        "review": review,
        "integrate": integrate,
        **({"capacity": {"mode": "auto", "ceiling": parallel, "active": len(active) - len(held),
                         "held_for_verdict_or_integration": len(held), "ready": len(ready),
                         "active_pressure": pressure - held_pressure, "held_pressure": held_pressure,
                         "projected_pressure": projected,
                         "available": len(recommend)}} if auto else {}),
        **({"reviewing": reviewing} if reviewing else {}),
        **({"reserved_for_review": reserved} if reserve_review else {}),
        **({"resource_conflicts": contention} if contention else {}),
    }


async def run_graph(tasks, completed, parallel, run_task, *, auto=False):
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
            if auto:
                owners = {resource: key for key in active for resource in tasks[key].get("resources", ())}
                pressure = sum(task_pressure(tasks[key], parallel) for key in active)
                selected, _, _ = admit(tasks, ready, available, owners, pressure, parallel)
            else:
                selected = list(islice(ready, available))
            for key in selected:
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
