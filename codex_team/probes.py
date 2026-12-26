"""Execute an independent QA check against a read-only Git snapshot."""
import asyncio
import contextlib
import json
import os
import secrets
import signal
import sys

from . import TeamError
from .git import dirty_paths, head
from .verification import PROBE_TAIL_BYTES, REGRESSION_MARKER

# This supervisor records the tested child's exit separately from shell output
# and from failures to launch the sandbox or executable.
SUPERVISOR = """
import json, os, subprocess, sys

receipt, scratch, *argv = sys.argv[1:]
env = {key: os.environ[key] for key in ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "TZ") if key in os.environ}
env.update(HOME=scratch, TMPDIR=scratch, TMP=scratch, TEMP=scratch,
           XDG_CACHE_HOME=scratch, PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_NOSYSTEM="1")
try:
    child = subprocess.run(argv, env=env, stdin=subprocess.DEVNULL)
    result = {"kind": "completed" if child.returncode >= 0 else "signal", "exit": child.returncode}
except OSError as exc:
    print(str(exc), file=sys.stderr)
    result = {"kind": "launch_error", "exit": 127}
with open(receipt, "x", encoding="utf-8") as output:
    json.dump(result, output)
"""


async def run_probe(binary, cwd, argv, log, scratch, timeout, *, expected_head):
    scratch.mkdir(parents=True, exist_ok=True, mode=0o700)
    log.parent.mkdir(parents=True, exist_ok=True)
    status_file = scratch / f"receipt-{secrets.token_hex(16)}.json"
    profile = ('permissions.codex-team-probe={extends=":read-only",filesystem={'
               + json.dumps(str(scratch)) + '="write"},network={enabled=false}}')
    command = [
        binary, "sandbox", "--include-managed-config", "-C", str(cwd),
        "-P", "codex-team-probe", "-c", profile, "--",
        sys.executable, "-I", "-c", SUPERVISOR, str(status_file), str(scratch), *argv,
    ]
    before = head(cwd)
    if before != expected_head or dirty_paths(cwd):
        raise TeamError(f"The probe checkout is no longer clean at {expected_head[:12]}")
    receipt = {"kind": "sandbox_error", "exit": 125}
    try:
        with log.open("wb") as output:
            process = await asyncio.create_subprocess_exec(
                *command, cwd=cwd, stdin=asyncio.subprocess.DEVNULL,
                stdout=output, stderr=asyncio.subprocess.STDOUT, start_new_session=True,
            )
            try:
                exit_code = await asyncio.wait_for(process.wait(), timeout)
            except (TimeoutError, asyncio.CancelledError) as exc:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
                await process.wait()
                if isinstance(exc, asyncio.CancelledError):
                    raise
                receipt = {"kind": "timeout", "exit": 124}
            else:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
                if exit_code == 0 and status_file.is_file():
                    try:
                        recorded = json.loads(status_file.read_text(encoding="utf-8"))
                        if (isinstance(recorded, dict) and type(recorded.get("exit")) is int
                                and recorded.get("kind") in {"completed", "launch_error", "signal"}):
                            receipt = recorded
                    except (OSError, ValueError):
                        pass
    except OSError as exc:
        log.write_text(str(exc), encoding="utf-8")
        receipt = {"kind": "launch_error", "exit": 127}
    finally:
        status_file.unlink(missing_ok=True)
    if head(cwd) != before or dirty_paths(cwd):
        receipt = {"kind": "modified_snapshot", "exit": 125}
    with log.open("rb") as output:
        marker_bytes = REGRESSION_MARKER.encode("ascii")
        marker = any(line.rstrip(b"\r\n") == marker_bytes for line in output)
        output.seek(max(0, log.stat().st_size - PROBE_TAIL_BYTES))
        tail = output.read().decode("utf-8", errors="replace")
    return {**receipt, "head": before, "log": str(log), "tail": tail, "regression_marker": marker}
