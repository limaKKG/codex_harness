from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import TeamError
from .settings import RESOURCES
from .state import RUN_ID, State, encode, list_runs


def trace(state, format, details=False):
    events = state.events(include_details=details)
    if format == "jsonl":
        for event in events:
            print(encode(event))
        return
    origin = events[0]["time"] if events else 0
    tracks = {}
    starts = {}
    spans = []
    for event in events:
        actor, kind, data = event["actor"], event["kind"], event["data"]
        timestamp = int((event["time"] - origin) * 1_000_000)
        track = tracks.setdefault(actor, len(tracks) + 1)
        label = data.get("type") or data.get("step") or kind
        base = {"name": label, "cat": kind, "pid": 1, "tid": track, "ts": timestamp, "args": data}
        if kind in {"turn_start", "tool_start"}:
            starts[(actor, data.get("step"), data.get("item"))] = timestamp
        elif kind in {"turn_end", "tool_end", "turn_interrupted"}:
            start = starts.pop((actor, data.get("step"), data.get("item")), timestamp)
            duration = data.get("duration_ms")
            spans.append({**base, "ph": "X", "ts": start,
                          "dur": int(duration * 1000) if duration is not None else timestamp - start})
        else:
            spans.append({**base, "ph": "i", "s": "t"})
    for actor, track in tracks.items():
        spans.append({"name": "thread_name", "ph": "M", "pid": 1, "tid": track,
                      "args": {"name": actor or "controller"}})
    print(encode({"traceEvents": spans, "displayTimeUnit": "ms"}))


def serve(root, port, details=False):
    if not 0 <= port <= 65535:
        raise TeamError("Choose a valid local port")
    page = (RESOURCES / "dashboard.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, data, content_type="application/json; charset=utf-8"):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                             "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(data)

        def data(self, status, result):
            self.reply(status, encode(result).encode("utf-8"))

        def do_GET(self):
            valid_hosts = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
            if self.headers.get("Host") not in valid_hosts:
                self.data(403, {"error": "Open the dashboard directly on localhost"})
                return
            url = urlparse(self.path)
            if url.path == "/":
                self.reply(200, page, "text/html; charset=utf-8")
            elif url.path == "/api/runs":
                runs = []
                for run_id in list_runs(root):
                    with State(root, run_id) as state:
                        runs.append({"id": run_id, "status": state.get("status") or "queued"})
                self.data(200, runs)
            elif url.path.startswith("/api/run/"):
                run_id = url.path.rsplit("/", 1)[-1]
                if not RUN_ID.fullmatch(run_id):
                    self.data(404, {"error": "Run not found"})
                    return
                try:
                    after = max(0, int(parse_qs(url.query).get("after", ["0"])[0]))
                    with State(root, run_id) as state:
                        result = state.summary()
                        result["events"] = state.events(after, 1000, include_details=details)
                        result["report"] = state.get("report")
                        result["error"] = state.get("error")
                        self.data(200, result)
                except (ValueError, TeamError):
                    self.data(404, {"error": "Run or cursor not found"})
            else:
                self.data(404, {"error": "Not found"})

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
