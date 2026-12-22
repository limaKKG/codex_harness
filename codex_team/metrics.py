"""Native ledger intervals, measured only through the last recorded event."""

from collections import Counter
from graphlib import TopologicalSorter
from math import isfinite

from .scheduler import held_resources, task_pressure


def native_metrics(state):
    # Read the task order, events and usage in one snapshot, without the writer lock.
    with state.db:
        state.db.execute("BEGIN")
        status = state.get("status")
        tasks = state.get("native_tasks", {})
        run = state.get("settings")["run"]
        events = state.events()
        usage = state.totals() or None
    return {"id": state.run_id, "status": status, "usage": usage,
            **replay(tasks, events, run["parallel"], auto=run.get("auto_parallel", False))}


def _checks(events, timed):
    start = None
    durations = []
    started = completed = failed = 0
    for event in events:
        data = event["data"]
        if event["kind"] == "native_check_started":
            started += 1
            start = event
        elif event["kind"] == "native_check_completed":
            completed += 1
            failed += data.get("exit_code", 0) != 0
            if timed and start and all(start["data"].get(k) == data.get(k) for k in ("head", "index")):
                durations.append(event["time"] - start["time"])
            start = None
    return {"started": started, "completed": completed, "failed": failed, "timed": len(durations),
            "seconds": round(sum(durations), 6) if durations else None}


def _add(row, field, elapsed):
    row[field] = round((row[field] or 0) + elapsed, 6)


def _observe(rows, states, ready, full, seconds, elapsed, *, available):
    """Run totals count overlapping work once. Each task also keeps its own time."""
    if full:
        _add(seconds, "at_capacity", elapsed)
    if ready:
        _add(seconds, "dependency_ready_at_capacity" if full else "dependency_ready_with_open_slots", elapsed)
    pending = set()
    for key, status in states.items():
        row = rows[key]
        if key in ready:
            _add(row, "dependency_ready_seconds", elapsed)
            if key in available:
                _add(row, "dependency_ready_with_open_slots_seconds", elapsed)
        elif status in {"claimed", "revise"}:
            _add(row, "claimed_seconds", elapsed)
        elif status in {"submitted", "reviewed"}:
            submission = row["submissions"][-1]
            phase = "pending_verdict" if status == "submitted" else "pending_integration"
            pending.add(phase)
            _add(submission, phase + "_seconds", elapsed)
            if status == "submitted" and submission["review_starts"]:
                pending.add("review_started")
                _add(submission, "review_started_seconds", elapsed)
    for phase in pending:
        _add(seconds, phase, elapsed)


def _transition(states, rows, event, gaps):
    kind, data = event["kind"], event["data"]
    key = data.get("task")
    if key not in rows:
        gaps.add("unknown_task")
        return
    row = rows[key]
    if kind == "native_repair_planned":
        states[key] = "queued"
    elif kind == "native_retried":
        attempt = data.get("attempt", row["retries"] + 1)
        if attempt != row["retries"] + 1:
            gaps.add("missing_retry")
        row["retries"] = attempt
        states[key] = "queued"
    elif kind == "native_claimed":
        states[key] = "claimed"
    elif kind == "native_submitted":
        if states.get(key) not in {"claimed", "revise", "submitted", "reviewed"}:
            gaps.add("submission_without_claim")
        states[key] = "submitted"
        row["submissions"].append({
            "revision": data.get("revision"), "attempt": row["retries"], "verdict": None, "review_starts": 0,
            "pending_verdict_seconds": None, "review_queue_seconds": None, "review_started_seconds": None,
            "pending_integration_seconds": None,
        })
    elif kind in {"native_review_started", "native_reviewed"}:
        submission = row["submissions"][-1] if row["submissions"] else None
        if (not submission or states.get(key) not in {"submitted", "reviewed"}
                or kind == "native_review_started" and states[key] != "submitted"
                or kind == "native_reviewed" and data.get("verdict") not in {"pass", "revise"}
                or data.get("revision") != submission["revision"]):
            gaps.add("unmatched_review")
            return
        if kind == "native_review_started":
            if not submission["review_starts"]:
                submission["review_queue_seconds"] = submission["pending_verdict_seconds"]
            submission["review_starts"] += 1
        else:
            submission["verdict"] = data["verdict"]
            states[key] = "reviewed" if data["verdict"] == "pass" else "revise"
    elif kind in {"native_conflict", "native_integrated"}:
        if states.get(key) != "reviewed":
            gaps.add("integration_without_review")
        states[key] = "conflict" if kind == "native_conflict" else "integrated"


def _longest_chain(tasks, events):
    """Sum first-claim to integration intervals along completed dependency paths."""
    starts, durations = {}, {}
    for event in events:
        key = event["data"].get("task")
        if event["kind"] == "native_claimed":
            starts.setdefault(key, event["time"])
        elif event["kind"] == "native_integrated" and key in starts:
            durations[key] = event["time"] - starts[key]
    if not durations:
        return None
    graph = {key: task["depends_on"] for key, task in tasks.items()}
    weights, previous = {}, {}
    for key in TopologicalSorter(graph).static_order():
        if key in durations:
            if not all(dep in weights for dep in graph[key]):
                return None
            previous[key] = max(graph[key], key=weights.get, default=None)
            weights[key] = durations[key] + weights.get(previous[key], 0)
    end = max(weights, key=weights.get)
    path, key = [], end
    while key is not None:
        path.append(key)
        key = previous[key]
    return {"tasks": path[::-1], "claim_to_integration_seconds": round(weights[end], 6)}


def replay(tasks, events, parallel, *, auto=False):
    """Reconstruct dependency readiness using the append order of the saved plan."""
    gaps = set()
    times = [event.get("time") for event in events]
    timed = (len(times) >= 2 and all(isinstance(t, (int, float)) and isfinite(t) for t in times)
             and all(a <= b for a, b in zip(times, times[1:])))
    if not timed:
        gaps.add("insufficient_or_invalid_timestamps")
    checks = _checks(events, timed)
    if checks["started"] != checks["timed"] or checks["completed"] != checks["timed"]:
        gaps.add("incomplete_check_timing")

    # Before the first claim a replacement can discard the earlier dependency graph.
    plans = [i for i, e in enumerate(events) if e["kind"] == "native_planned" and not e["data"].get("extended")]
    if len(plans) > 1:
        gaps.add("superseded_plan")
    begin = plans[-1] if plans else 0
    rows = {key: {"status": task["status"], "retries": 0, "submissions": [],
                  "dependency_ready_seconds": None, "dependency_ready_with_open_slots_seconds": None,
                  "claimed_seconds": None} for key, task in tasks.items()}
    seconds = dict.fromkeys(("at_capacity", "dependency_ready_at_capacity", "dependency_ready_with_open_slots",
                             "pending_verdict", "pending_integration"), 0.0 if timed else None)
    seconds["review_started"] = None
    availability = dict.fromkeys(("resource_blocked_seconds", "eligible_at_capacity_seconds",
                                  "eligible_with_open_slots_seconds"), 0.0 if timed else None)
    states = {}
    eligible = set()
    weights = {key: task_pressure(task, parallel) for key, task in tasks.items()} if auto else {}
    pressure = peak_pressure = 0
    occupied = peak = peak_ready = 0
    for i in range(begin, len(events)):
        event = events[i]
        if event["kind"] == "native_planned":
            count = event["data"].get("tasks")
            if type(count) is not int or not len(states) <= count <= len(tasks):
                gaps.add("plan_count_mismatch")
                continue
            for key in list(tasks)[:count]:
                states.setdefault(key, "queued")
        elif "task" in event["data"]:
            key = event["data"]["task"]
            if event["kind"] == "native_claimed" and (key not in eligible or occupied >= parallel
                                                       or pressure + weights.get(key, 0) > parallel):
                gaps.add("claim_without_availability")
            _transition(states, rows, event, gaps)

        occupied = sum(status in {"claimed", "revise"} for status in states.values())
        ready = {key for key, status in states.items() if status == "queued"
                 and all(states.get(dep) == "integrated" for dep in tasks[key]["depends_on"])}
        held = held_resources(tasks, states=states)
        eligible = {key for key in ready if held.keys().isdisjoint(tasks[key].get("resources", ()))}
        peak = max(peak, occupied)
        full = occupied >= parallel
        available = set() if full else ready
        if auto:
            pressure = sum(weights[key] for key, status in states.items()
                           if status in {"claimed", "revise", "submitted", "reviewed"})
            peak_pressure = max(peak_pressure, pressure)
            available = {key for key in ready if pressure + weights[key] <= parallel}
            full = not (available & eligible) if eligible else pressure >= parallel
        if full:
            peak_ready = max(peak_ready, len(ready))
        if timed and i + 1 < len(events):
            elapsed = times[i + 1] - times[i]
            _observe(rows, states, ready, full, seconds, elapsed, available=available)
            if eligible:
                field = "eligible_at_capacity_seconds" if full else "eligible_with_open_slots_seconds"
                _add(availability, field, elapsed)
            if ready - eligible:
                _add(availability, "resource_blocked_seconds", elapsed)
    if states != {key: task["status"] for key, task in tasks.items()}:
        gaps.add("board_mismatch")
    counts = Counter(event["kind"] for event in events)
    return {
        "window": "first_to_last_event", "elapsed_seconds": round(times[-1] - times[0], 6) if timed else None,
        "parallel": parallel, "peak_occupied": peak, "peak_dependency_ready_at_capacity": peak_ready,
        **({"auto_parallel": True, "peak_pressure": peak_pressure} if auto else {}),
        "seconds": seconds, "availability": availability,
        "longest_integrated_chain": _longest_chain(tasks, events) if not gaps else None,
        "counts": {"extensions": sum(e["kind"] == "native_planned" and e["data"].get("extended", False)
                                     for e in events),
                   "retries": counts["native_retried"], "repairs": counts["native_repair_planned"],
                   "conflicts": counts["native_conflict"], "submissions": counts["native_submitted"],
                   "review_starts": counts["native_review_started"]},
        "checks": checks, "tasks": rows, "gaps": sorted(gaps),
    }
