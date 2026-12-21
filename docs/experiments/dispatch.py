"""Replay the advisory native policy against input order on synthetic graphs.

Run from the checkout with PYTHONPATH=. No agents, checkouts, disk writes or network.
"""
from collections import Counter
import random

from codex_team.scheduler import native_dispatch


def cases(equal):
    for density in (5, 15, 30):
        for rep in range(256):
            seed = 20261221 + 1_000_000 * 18 + 10_000 * density + rep
            edges = random.Random(seed)
            durations = random.Random(seed + 200_000_000)
            deps = [[p for p in range(i) if edges.randrange(100) < density] for i in range(18)]
            costs = [4 if equal else durations.randint(1, 8) for _ in deps]
            yield seed, deps, costs


def replay(deps, costs, capacity, *, recommend=False, batch=False):
    """Time is in ticks. Each completion includes instantaneous review and integration."""
    tasks = {i: {"depends_on": parents, "status": "queued"} for i, parents in enumerate(deps)}
    active = {}
    done = set()
    now = 0
    while len(done) < len(tasks):
        ready = [i for i in tasks if tasks[i]["status"] == "queued" and done.issuperset(deps[i])]
        if recommend:
            chosen = native_dispatch(tasks, ready, capacity)["recommend"]
        else:
            chosen = ready[:capacity - len(active)]
        assert len(chosen) == min(len(ready), capacity - len(active))
        assert set(chosen).issubset(ready) and len(set(chosen)) == len(chosen)
        for i in chosen:
            tasks[i]["status"] = "claimed"
            active[i] = now + costs[i]
        now = (max if batch else min)(active.values())
        for i, end in list(active.items()):
            if end <= now:
                tasks[i]["status"] = "integrated"
                done.add(i)
                del active[i]
    return now


def compare(equal, capacity):
    totals = Counter()
    worst = (0, None)
    for seed, deps, costs in cases(equal):
        baseline = replay(deps, costs, capacity)
        ranked = replay(deps, costs, capacity, recommend=True)
        barrier = replay(deps, costs, capacity, batch=True)
        totals.update(input=baseline, ranked=ranked, batch=barrier)
        totals["faster" if ranked < baseline else "slower" if ranked > baseline else "tied"] += 1
        if ranked - baseline > worst[0]:
            worst = ranked - baseline, seed
    print("equal" if equal else "unequal", capacity,
          *(totals[key] for key in ("input", "ranked", "batch", "faster", "tied", "slower")), *worst)


if __name__ == "__main__":
    print("costs slots input ranked batch faster tied slower worst_extra_ticks worst_seed")
    for fixed in (True, False):
        for slots in (2, 4, 6, 8):
            compare(fixed, slots)
