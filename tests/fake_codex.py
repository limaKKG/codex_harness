#!/usr/bin/env python3
"""Deterministic app-server stand-in for offline integration tests."""
import json
import os
from pathlib import Path
import sys
from threading import Lock, Timer
import uuid

ROOT = Path(os.environ.get("FAKE_CODEX_STATE", "/tmp"))
LOCK = Lock()
MODELS = ["gpt-6-luna", "gpt-6.1-sol", "gpt-6.1-terra", "gpt-6-astra"]


def emit(**event):
    with LOCK:
        print(json.dumps(event), flush=True)


def notify(method, **params):
    emit(method=method, params=params)


def storage(thread_id):
    return ROOT / f"{thread_id}.json"


def route(data):
    selected = data["explicit_streams"] or ["backend"]
    questions = []
    if "question" in data["request"] and not data["user_updates"]:
        questions.append({"prompt": "Which case?", "why": "The outcome depends on casing", "options": ["lower", "upper"]})
    return {"objective": "Deliver fixture", "acceptance": ["Fixture passes"], "assumptions": [],
            "streams": [{"name": name, "brief": f"Deliver {name}", "after": []} for name in selected],
            "council": False, "requires_regression": any(q in data["request"] for q in ("qa-regression", "qa-criteria")),
            "questions": questions}


def lead(data):
    stream = data["stream"]["name"]
    name = {"backend": "label.txt", "ml": "score.txt", "design": "preview.html"}[stream]
    if "project guide" in data["request"] and stream == "backend":
        name = "src/label.txt"
    if "conflict" in data["request"]:
        name = "shared.txt"
    role = "ui_designer" if stream == "design" else next(iter(data["specialists"]))
    acceptance = [f"Inspect {name}"]
    if "qa-criteria" in data["request"]:
        acceptance = [f"{name} contains lowercase text", f"{name} contains exactly the verified label"]
    return {"brief": f"Deliver {stream}", "approach": "One file", "risks": [],
            "tasks": [{"id": "fixture", "role": role, "mode": "read" if data["planning_only"] else "write",
                       "brief": f"Write {name}", "acceptance": acceptance, "depends_on": [],
                       "paths": [name]}], "questions": []}


def work(data, cwd):
    task = data["task"]
    artifacts = []
    if task["mode"] == "write":
        name = task["paths"][0]
        target = Path(cwd, name)
        value = "fixture\n"
        if name == "shared.txt":
            value = (target.read_text() if target.exists() else "base\n") + task["stream"] + "\n"
        elif data.get("design_feedback"):
            value = data["design_feedback"] + "\n"
        elif data.get("repair_instruction"):
            value = "verified\n"
        elif "qa-regression" in data["request"] and task["stream"] == "backend":
            value = "accepted-but-wrong\n"
        elif "revision" in data["request"] and task["stream"] == "backend" and not data["review_feedback"]:
            value = "broken\n"
        elif any(item["body"] == "upper" for item in data["user_updates"]):
            value = value.upper()
        target.write_text(value, encoding="utf-8")
        artifacts.append(name)
    return {"status": "done", "summary": "Delivered fixture", "evidence": ["Observed local file"],
            "artifacts": artifacts, "questions": []}


def qa_plan(data):
    lane = data["lane"]
    tasks = data["tasks"]
    primary = "backend/fixture" if "backend/fixture" in tasks else next(iter(tasks))
    name = tasks[primary]["paths"][0]
    header = "from pathlib import Path\n"
    targets = [primary]
    expectation = "invariant"
    if "qa-criteria" in data["request"] and (lane == "behavior" or lane.startswith("coverage-")):
        expectation = "regression"
        criterion = tasks[primary]["acceptance"][0 if lane == "behavior" else 1]
        assertion = "value.islower()" if lane == "behavior" else "value == 'verified\\n'"
        code = (f"p = Path({name!r})\n"
                "value = p.read_text(encoding='utf-8') if p.is_file() else ''\n"
                f"if not ({assertion}):\n"
                "    print('CODEX_TEAM_REGRESSION')\n"
                "    raise SystemExit(1)\n")
    elif lane == "behavior":
        criterion = f"{name} has the expected value"
        if data["requires_regression"]:
            expectation = "regression"
            mismatch = "value != 'verified\\n'" if data["baseline_feedback"] else "value is None"
            code = (f"p = Path({name!r})\n"
                    "value = p.read_text(encoding='utf-8') if p.is_file() else None\n"
                    f"if {mismatch}:\n"
                    "    print('Unexpected fixture value', repr(value))\n"
                    "    print('CODEX_TEAM_REGRESSION')\n"
                    "    raise SystemExit(1)\n")
        else:
            code = f"assert Path({name!r}).read_text(encoding='utf-8') == 'fixture\\n'\n"
    elif lane == "adversarial":
        criterion = f"{name} contains bounded text without a NUL character"
        code = (f"p = Path({name!r})\n"
                "value = p.read_bytes() if p.is_file() else b''\n"
                "assert b'\\x00' not in value and len(value) <= 64\n")
        if "qa-mutating" in data["request"]:
            code += "if p.is_file(): Path('README.md').write_text('unexpected mutation\\n', encoding='utf-8')\n"
    else:
        targets = list(data["required_targets"] or tasks)
        names = [tasks[target]["paths"][0] for target in targets]
        criterion = "All contracted files exist and the original readme remains intact"
        code = (f"assert all(Path(name).is_file() for name in {names!r})\n"
                "assert Path('README.md').read_text(encoding='utf-8') == '# Test project\\n'\n"
                "import os\n"
                "Path(os.environ['TMPDIR'], 'qa-scratch-proof').write_text('observed')\n")
    return {"summary": f"Executable {lane} acceptance probe", "questions": [],
            "checks": [{"id": f"{lane}-fixture", "criterion": criterion, "argv": ["python3", "-c", header + code],
                        "expectation": expectation, "targets": targets,
                        "criterion_ids": data["required_criterion_ids"] or [f"{t}#1" for t in targets]}]}


def response(data, cwd):
    phase = data["assigned_phase"]
    if phase == "route":
        return route(data)
    if phase == "lead":
        return lead(data)
    if phase == "work":
        return work(data, cwd)
    if phase == "challenge":
        return {"objections": ["Confirm the fixture is inspectable"], "recommendation": "Proceed",
                "evidence": ["Read peer proposal"], "questions": []}
    if phase == "council":
        return {"decisions": ["Keep outputs independently inspectable"], "unresolved_risks": [], "questions": []}
    if phase == "review":
        paths = data["changed_paths"]
        broken = any(Path(cwd, path).read_text() == "broken\n" for path in paths)
        return {"verdict": "revise" if broken else "pass", "findings": ["Correct the fixture value"] if broken else [],
                "evidence": ["Inspected changed file"], "questions": []}
    if phase == "qa_plan":
        return qa_plan(data)
    if phase == "audit":
        return {"verdict": "pass", "findings": [], "evidence": ["Read the sealed fixture and command receipts"],
                "questions": []}
    if phase == "repair":
        selected = data["probe_targets"] or list(data["writable_tasks"])[:1]
        return {"targets": [{"task": task, "instruction": "Correct the fixture value"} for task in selected],
                "questions": []}
    return {"verdict": "pass", "summary": "All fixture outcomes present", "evidence": ["Read integrated tree"],
            "remaining": [], "questions": []}


def finish(thread_id, turn_id, data, cwd):
    path = storage(thread_id)
    try:
        result = response(data, cwd)
        turns = json.loads(path.read_text(encoding="utf-8"))
        actor = data["team_address"]
        if actor == "ml/fixture" and "lead/backend" in data["team_addresses"]:
            emit(id=f"mail-{turn_id}", method="item/tool/call",
                 params={"threadId": thread_id, "turnId": turn_id, "callId": f"call-{turn_id}",
                         "tool": "team_send", "arguments": {"to": "lead/backend", "text": "Independent fixture ready"}})
        item = {"type": "agentMessage", "id": str(uuid.uuid4()), "phase": "final_answer", "text": json.dumps(result)}
        turn = {"id": turn_id, "status": "completed", "items": [item]}
        turns.append(turn)
        path.write_text(json.dumps(turns), encoding="utf-8")
        interrupted = ROOT / "transport-interrupted"
        if data["assigned_phase"] == "route" and "disconnect" in data["request"] and not interrupted.exists():
            interrupted.touch()
            os._exit(91)
        if data["assigned_phase"] == "work":
            notify("item/completed", threadId=thread_id, turnId=turn_id,
                   item={"type": "commandExecution", "id": "fake-check", "command": "synthetic verification",
                         "status": "completed", "exitCode": 0, "aggregatedOutput": "bounded trace fixture"})
        notify("thread/tokenUsage/updated", threadId=thread_id, turnId=turn_id,
               tokenUsage={"total": {"totalTokens": len(turns) * 10, "inputTokens": len(turns) * 8,
                                     "outputTokens": len(turns) * 2}})
        notify("item/completed", threadId=thread_id, turnId=turn_id, item=item)
        notify("turn/completed", threadId=thread_id, turn=turn)
    except Exception as exc:
        notify("turn/completed", threadId=thread_id,
               turn={"id": turn_id, "status": "failed", "items": [], "error": {"message": str(exc)}})


def main():
    if sys.argv[1:] == ["--version"]:
        print("fake-codex 1.0")
        return
    if sys.argv[1] == "sandbox":
        command = sys.argv[sys.argv.index("--") + 1:]
        os.execvp(command[0], command)
    for line in sys.stdin:
        request = json.loads(line)
        method, req_id = request.get("method"), request.get("id")
        if req_id is None or method is None:
            continue
        params = request.get("params", {})
        if method == "model/list":
            result = {"data": [{"model": model, "isDefault": model == "gpt-6.1-sol", "defaultReasoningEffort": "medium",
                                "supportedReasoningEfforts": [{"reasoningEffort": effort}
                                                              for effort in ("low", "medium", "high")]} for model in MODELS]}
        elif method in {"thread/start", "thread/resume", "thread/read"}:
            thread_id = params.get("threadId") or str(uuid.uuid4())
            path = storage(thread_id)
            if method == "thread/start":
                path.write_text("[]", encoding="utf-8")
            if method in {"thread/start", "thread/resume"}:
                (ROOT / f"{thread_id}.instructions").write_text(params.get("developerInstructions", ""),
                                                              encoding="utf-8")
            result = {"thread": {"id": thread_id, "turns": json.loads(path.read_text(encoding="utf-8"))}}
        elif method == "turn/start":
            thread_id, turn_id = params["threadId"], str(uuid.uuid4())
            prompt = params["input"][0]["text"]
            data = json.loads(prompt.split("\n")[-1])
            emit(id=req_id, result={"turn": {"id": turn_id}})
            delay = 0.25 if data["assigned_phase"] == "work" else 0.07
            Timer(delay, finish, (thread_id, turn_id, data, params["cwd"])).start()
            continue
        else:
            result = {}
        emit(id=req_id, result=result)


if __name__ == "__main__":
    main()
