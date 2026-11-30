import asyncio
from itertools import islice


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
