from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import fcntl
import json
import os
import re
import sqlite3
import time
import uuid

from . import TeamError
from .guide import guide_metadata

RUN_ID = re.compile(r"[0-9]{8}-[0-9a-f]{10}\Z")
STATE_SCHEMA = """
CREATE TABLE IF NOT EXISTS data (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS steps (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events (
    seq INTEGER PRIMARY KEY, time REAL NOT NULL, kind TEXT NOT NULL, actor TEXT NOT NULL, value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    seq INTEGER PRIMARY KEY, sender TEXT NOT NULL, recipient TEXT NOT NULL, body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS inputs (seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, body TEXT NOT NULL);
"""


class RunBusy(TeamError):
    """The run already has an active controller."""


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def state_root(repo):
    root = os.environ.get("CODEX_TEAM_STATE")
    if root is None:
        xdg = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
        root = xdg / "codex-team"
    identity = sha256(os.fsencode(repo)).hexdigest()[:16]
    return Path(root).expanduser().resolve() / identity


def new_id():
    return datetime.now(timezone.utc).strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:10]


class State:
    def __init__(self, root, run_id, *, create=False):
        if not RUN_ID.fullmatch(run_id):
            raise TeamError(f"Invalid run ID: {run_id}")
        self.run_id = run_id
        self.path = root / run_id
        db_path = self.path / "run.sqlite3"
        if create:
            root.mkdir(parents=True, exist_ok=True, mode=0o700)
            self.path.mkdir(mode=0o700)
        elif not db_path.is_file():
            raise TeamError(f"Run {run_id} does not exist for this repository")
        self.db = sqlite3.connect(db_path, timeout=10)
        self.db.row_factory = sqlite3.Row
        if create:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.executescript(STATE_SCHEMA)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.db.close()

    @contextmanager
    def lock(self, *, session=None):
        filename = "runner.lock" if session is None else f"session-{sha256(session.encode()).hexdigest()}.lock"
        with (self.path / filename).open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                if session is not None:
                    raise RunBusy(f"An Antigravity session for {session} is already active") from exc
                raise RunBusy(f"Run {self.run_id} already has an active runner") from exc
            yield

    def _get(self, table, key, default):
        row = self.db.execute(f"SELECT value FROM {table} WHERE key=?", (key,)).fetchone()
        return json.loads(row["value"]) if row else default

    def _set(self, table, key, value):
        self.db.execute(f"INSERT OR REPLACE INTO {table} VALUES (?,?)", (key, encode(value)))

    def get(self, key, default=None):
        return self._get("data", key, default)

    def set(self, key, value):
        with self.db:
            self._set("data", key, value)

    def step(self, key):
        return self._get("steps", key, {})

    def save_step(self, key, value):
        with self.db:
            self._set("steps", key, value)

    def steps(self):
        return {row["key"]: json.loads(row["value"])
                for row in self.db.execute("SELECT key,value FROM steps ORDER BY rowid")}

    def event(self, kind, actor="", **data):
        with self.db:
            self.db.execute("INSERT INTO events(time,kind,actor,value) VALUES (?,?,?,?)",
                            (time.time(), kind, actor, encode(data)))

    def events(self, after=0, limit=None, *, include_details=False):
        sql = "SELECT * FROM events WHERE seq>? ORDER BY seq"
        params = (after,)
        if limit is not None:
            sql += " LIMIT ?"
            params += (limit,)
        events = []
        for row in self.db.execute(sql, params):
            data = json.loads(row["value"])
            if not include_details:
                data.pop("detail", None)
            events.append({**{key: row[key] for key in ("seq", "time", "kind", "actor")}, "data": data})
        return events

    def input(self, body, *, answer=False, resolve_questions=False):
        with self.db:
            self.db.execute("INSERT INTO inputs(kind,body) VALUES (?,?)", ("answer" if answer else "steer", body))
            if resolve_questions:
                self._set("data", "pending", [])
            if answer and self.get("status") == "waiting":
                self._set("data", "status", "queued")
            self.db.execute("INSERT INTO events(time,kind,actor,value) VALUES (?,?,?,?)",
                            (time.time(), "user_answer" if answer else "user_steer", "human", "{}"))

    def inputs(self, after=0):
        return [dict(row) for row in self.db.execute(
            "SELECT seq,kind,body FROM inputs WHERE seq>? ORDER BY seq", (after,))]

    def usage(self, thread_id, actor, total):
        fields = ("totalTokens", "inputTokens", "cachedInputTokens", "outputTokens", "reasoningOutputTokens")
        if not isinstance(total, dict):
            return
        value = {key: total[key] for key in fields if type(total.get(key)) is int and total[key] >= 0}
        key = f"usage/{thread_id}"
        prior = self.get(key, {})
        # The protocol reports cumulative per-thread counters.
        counters = {name: max(value.get(name, 0), prior.get(name, 0)) for name in fields}
        if counters != prior:
            with self.db:
                self._set("data", key, counters)
                self.db.execute("INSERT INTO events(time,kind,actor,value) VALUES (?,?,?,?)",
                                (time.time(), "usage", actor, encode(counters)))

    def totals(self):
        totals = {}
        for row in self.db.execute("SELECT value FROM data WHERE key LIKE 'usage/%'"):
            for key, value in json.loads(row["value"]).items():
                totals[key] = totals.get(key, 0) + value
        return totals

    def send(self, sender, recipient, body):
        with self.db:
            cursor = self.db.execute("INSERT INTO messages(sender,recipient,body) VALUES (?,?,?)",
                                     (sender, recipient, body))
            self.db.execute("INSERT INTO events(time,kind,actor,value) VALUES (?,?,?,?)",
                            (time.time(), "mail", sender, encode({"to": recipient, "id": cursor.lastrowid})))
            return cursor.lastrowid

    def inbox(self, recipient, limit=12):
        return [dict(row) for row in self.db.execute(
            "SELECT seq,sender,body FROM messages WHERE recipient=? ORDER BY seq DESC LIMIT ?",
            (recipient, limit))][::-1]

    def request_pause(self):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if not (self.get("request") or {}).get("sota") or self.get("status") not in {"queued", "running"}:
                raise TeamError("Pause requires an active SOTA run")
            if self.get("release_head"):
                raise TeamError("Release already started. Inspect command receipts and external effects.")
            self._set("data", "pause_requested", True)
        self.event("pause_requested")

    def mission_status(self, board):
        audit = self.get("mission_audit") or {}
        completed = {row[0][5:] for row in self.db.execute("SELECT key FROM data WHERE key GLOB 'done/*'")}
        pending = [{k: task[k] for k in ("id", "area", "role", "priority", "reason", "brief", "depends_on")}
                   for key, task in board["graph"].items() if key not in completed]
        return {"areas": board["charter"]["areas"], "waves": len(board["waves"]),
                "backlog": [{**task, "status": "complete" if key in completed else "open"}
                            for key, task in board["graph"].items()],
                "coordination": [{"wave": wave["number"], "decisions": wave["decisions"],
                                  "links": wave["links"], "head": wave["integrated"]} for wave in board["waves"]],
                "integrated": sum(bool(w["integrated"]) for w in board["waves"]),
                "open": pending, "goal_review": "pass" if board["ready"] else "pending",
                "goal_review_head": board["ready"]["head"] if board["ready"] else None,
                "findings": [] if board["ready"] else board["gaps"][-1:],
                "audit": audit.get("verdict", "pending"), "audit_head": audit.get("head"),
                "pause_requested": self.get("pause_requested", False)}

    def summary(self):
        result = self.get("result") or {}
        proof = self.get("verification") or {}
        probes = [check for lane in proof.get("lanes", []) for check in lane["checks"]]
        kind = self.get("kind", "controller")
        audit = proof.get("audit") or {}
        routes = self.get("codex_routes")
        settings = self.get("settings") or {}
        run = settings.get("run", {})
        profile = self.get("model_profile", settings.get("model_profile"))
        agents = []
        for key, task in self.get("native_tasks", {}).items():
            review = task.get("review") or {}
            agents.append({"task": key, "title": task["title"], "skills": task.get("skills", []),
                           **({"claimed_route": task.get("claimed_route"), "reviewer_planned": review.get("planned"),
                               "purpose": task["purpose"], "complexity": task["complexity"], "model_plan": task["model_plan"]}
                              if "model_plan" in task else {}),
                           "role": task["role"], "agent": task.get("agent"),
                           "model": task.get("model"), "effort": task.get("effort"),
                           "status": task["status"], "cwd": task.get("cwd"),
                           "reviewer": review.get("agent"), "reviewer_model": review.get("model"),
                           "reviewer_effort": review.get("effort")})
        return {
            "id": self.run_id,
            "kind": kind,
            "provider": self.get("provider", "codex"),
            **({"model_profile": profile} if profile else {}),
            **({"inventory": inventory} if (inventory := self.get("inventory")) else {}),
            **({"session_route": session} if (session := self.get("session_route")) else {}),
            **({"antigravity_routes": roles} if (roles := self.get("antigravity_routes")) else {}),
            **({"parallel": run["parallel"], "auto_parallel": True} if run.get("auto_parallel") else {}),
            **({"codex_routes": routes} if routes is not None else {}),
            **({"audit_route": route} if (route := self.get("audit_route")) else {}),
            "agents": agents,
            **({"mission": self.mission_status(board)} if (board := self.get("mission")) else {}),
            "native_checks": self.get("native_checks"),
            **({"native_audit": {
                field: audit.get(field) for field in ("agent", "model", "effort")
            }} if kind == "native" and audit else {}),
            "source_count": sum(len(packet["sources"]) for packet in self.get("source_packets", [])),
            "status": self.get("status"),
            "phase": self.get("phase"),
            "branch": self.get("branch"),
            "base": self.get("base"),
            "head": self.get("head"),
            "streams": self.get("active_streams", []),
            "tasks": self.get("task_status", {}),
            "pending": self.get("pending", []),
            "usage": self.totals(),
            "summary": result.get("summary"),
            "remaining": result.get("remaining", []),
            "artifacts": self.get("artifacts", []),
            "project_guide": guide_metadata(self.get("project_guide")),
            "quality": run.get("quality", "standard"),
            "verification": {
                "head": proof["head"],
                "passed": sum(check["verdict"] == "pass" for check in probes),
                "total": len(probes), "audit": audit.get("verdict"),
                "report": proof.get("report"),
            } if proof else None,
            "state": str(self.path),
        }


def list_runs(root):
    if not root.is_dir():
        return []
    return sorted((child.name for child in root.iterdir()
                   if RUN_ID.fullmatch(child.name) and (child / "run.sqlite3").is_file()), reverse=True)
