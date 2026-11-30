from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path, PurePosixPath
import contextlib
import ipaddress
import json
import math
import os
import re
import signal
import socket
import stat
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from . import TeamError
from .git import git, head
from .state import new_id, state_root

IDENTIFIER = re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")
SURFACES = {"cli", "api", "web", "mobile", "library"}
PROFILE_FIELDS = {"name", "surface", "start", "ready_url", "journeys", "source_paths"}
JOURNEY_FIELDS = {"id", "title", "argv", "expected_exit", "evidence"}


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def digest(value):
    return sha256(json_bytes(value)).hexdigest()


def file_digest(path):
    hasher = sha256()
    before = path.stat()
    with path.open("rb") as source:
        while chunk := source.read(131072):
            hasher.update(chunk)
    after = path.stat()
    if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
        raise TeamError(f"Verification source changed while hashing: {path}")
    return hasher.hexdigest()


def relative_path(value, label, *, root=False):
    if not isinstance(value, str) or not value or len(value) > 4096:
        raise TeamError(f"{label} must be a repository-relative path")
    path = PurePosixPath(value)
    if (path.is_absolute() or str(path) != value or ".." in path.parts or "\\" in value
            or "\x00" in value or ".git" in path.parts or (value == "." and not root)):
        raise TeamError(f"Invalid {label}: {value!r}")
    return path


def regular_path(directory, name, label, *, allow_directory=False):
    relative = relative_path(name, label, root=allow_directory)
    current = directory
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise TeamError(f"{label} crosses a symlink: {name}")
    if not current.resolve().is_relative_to(directory.resolve()):
        raise TeamError(f"{label} leaves its directory: {name}")
    if not current.is_file() and not (allow_directory and current.is_dir()):
        raise TeamError(f"Missing regular {label}: {name}")
    return current


def argument_vector(value, label):
    if (not isinstance(value, list) or not 1 <= len(value) <= 128
            or any(not isinstance(item, str) or "\x00" in item or len(item) > 65536 for item in value)
            or not value[0].strip() or sum(len(item) for item in value) > 262144):
        raise TeamError(f"{label} must be a bounded executable argument array")


def ready_address(value):
    if not isinstance(value, str) or len(value) > 2048:
        raise TeamError("ready_url must be an HTTP loopback URL")
    try:
        parsed = urlsplit(value)
        local = parsed.hostname == "localhost" or ipaddress.ip_address(parsed.hostname or "").is_loopback
        port = parsed.port
    except ValueError:
        raise TeamError("ready_url must be an HTTP loopback URL") from None
    if (parsed.scheme != "http" or not local or parsed.username is not None or parsed.password is not None
            or parsed.fragment or (port is not None and not 1 <= port <= 65535)):
        raise TeamError("ready_url must be an HTTP loopback URL without credentials or a fragment")


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise TeamError(f"Verification profile repeats a field: {key}")
        value[key] = item
    return value


def load_profile(path, repo):
    try:
        raw = path.read_bytes()
        if len(raw) > 1_000_000:
            raise TeamError("Verification profile exceeds 1 MB")
        profile = json.loads(raw, object_pairs_hook=unique_object)
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        raise TeamError(f"Could not read verification profile {path}: {exc}") from exc
    if not isinstance(profile, dict) or set(profile) - PROFILE_FIELDS or not {"name", "surface", "journeys"} <= profile.keys():
        raise TeamError("Verification profile needs name, surface and journeys, with only supported fields")
    if not isinstance(profile["name"], str) or not 1 <= len(profile["name"].strip()) <= 200:
        raise TeamError("Verification profile needs a name of at most 200 characters")
    if not isinstance(profile["surface"], str) or profile["surface"] not in SURFACES:
        raise TeamError("Verification surface must be cli, api, web, mobile or library")
    if "start" in profile:
        argument_vector(profile["start"], "start")
    if "ready_url" in profile:
        if "start" not in profile:
            raise TeamError("ready_url requires a start command owned by this verification run")
        ready_address(profile["ready_url"])
    journeys = profile["journeys"]
    if not isinstance(journeys, list) or not 1 <= len(journeys) <= 64:
        raise TeamError("Verification profile needs 1–64 journeys")
    names = set()
    for journey in journeys:
        if not isinstance(journey, dict) or set(journey) - JOURNEY_FIELDS or not {"id", "title", "argv"} <= journey.keys():
            raise TeamError("Each journey needs id, title and argv, with only supported fields")
        name = journey["id"]
        if not isinstance(name, str) or not IDENTIFIER.fullmatch(name) or name in names:
            raise TeamError("Journey IDs must be distinct lowercase slugs of at most 64 characters")
        names.add(name)
        if not isinstance(journey["title"], str) or not 1 <= len(journey["title"].strip()) <= 500:
            raise TeamError(f"Journey {name} needs a title of at most 500 characters")
        argument_vector(journey["argv"], f"Journey {name} argv")
        expected = journey.get("expected_exit", 0)
        if type(expected) is not int or not 0 <= expected <= 255:
            raise TeamError(f"Journey {name} expected_exit must be an integer from 0 to 255")
        evidence = journey.get("evidence", [])
        if not isinstance(evidence, list) or len(evidence) > 64:
            raise TeamError(f"Journey {name} evidence must be an array of at most 64 paths")
        for artifact in evidence:
            relative_path(artifact, f"journey {name} evidence")
        if len(set(evidence)) != len(evidence):
            raise TeamError(f"Journey {name} repeats an evidence path")
    sources = profile.get("source_paths", [])
    if not isinstance(sources, list) or len(sources) > 128:
        raise TeamError("source_paths must be an array of at most 128 paths")
    for name in sources:
        regular_path(repo, name, "source path", allow_directory=True)
    if len(set(sources)) != len(sources):
        raise TeamError("source_paths must contain distinct paths")
    return profile, raw


def source_entry(repo, name):
    path = repo / name
    for parent in path.parents:
        if parent == repo:
            break
        if parent.is_symlink():
            return {"kind": "parent_symlink", "path": parent.relative_to(repo).as_posix()}
    try:
        info = path.lstat()
    except FileNotFoundError:
        return {"kind": "missing"}
    entry = {"mode": stat.S_IMODE(info.st_mode)}
    if stat.S_ISLNK(info.st_mode):
        entry.update(kind="symlink", sha256=sha256(os.fsencode(os.readlink(path))).hexdigest())
    elif stat.S_ISREG(info.st_mode):
        entry.update(kind="file", sha256=file_digest(path), size=info.st_size)
    elif stat.S_ISDIR(info.st_mode):
        entry.update(kind="directory")
    else:
        entry.update(kind="special", type=stat.S_IFMT(info.st_mode))
    return entry


def repository_snapshot(repo, source_paths):
    listing = git(repo, "ls-files", "--cached", "--others", "--exclude-standard", "-z").stdout
    names = {os.fsdecode(name) for name in listing.split(b"\x00") if name}
    extra = {}
    for name in source_paths:
        target = regular_path(repo, name, "source path", allow_directory=True)
        selected = set()
        if target.is_file():
            selected.add(name)
        else:
            for current, directories, files in os.walk(target, followlinks=False):
                directories[:] = sorted(directory for directory in directories if directory != ".git")
                selected.update((Path(current) / leaf).relative_to(repo).as_posix() for leaf in files)
                for leaf in directories:
                    child = Path(current) / leaf
                    if child.is_symlink():
                        selected.add(child.relative_to(repo).as_posix())
        names.update(selected)
        extra[name] = sorted(selected)
    entries = {name: source_entry(repo, name) for name in sorted(names)}
    index = git(repo, "ls-files", "--stage", "-z").stdout
    summary = {"head": head(repo), "index_sha256": sha256(index).hexdigest(),
               "tree_sha256": digest(entries), "file_count": len(entries)}
    sources = [{"path": name, "sha256": digest({path: entries[path] for path in selected}),
                "file_count": len(selected)} for name, selected in extra.items()]
    return summary, sources, entries


def prepare_output(repo, requested):
    path = Path(requested).expanduser() if requested is not None else state_root(repo) / "verification" / new_id()
    if not path.is_absolute():
        path = repo / path
    if path.is_symlink():
        raise TeamError("Verification output directory must not be a symlink")
    path = path.resolve()
    if path.is_relative_to(repo):
        raise TeamError("Choose a verification output directory outside the source checkout")
    if path.exists() and (not path.is_dir() or any(path.iterdir())):
        raise TeamError(f"Verification output must be a new or empty directory: {path}")
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def stop_group(process):
    if process is None:
        return
    with contextlib.suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGTERM)
    with contextlib.suppress(subprocess.TimeoutExpired):
        process.wait(timeout=1)
    with contextlib.suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGKILL)
    with contextlib.suppress(subprocess.TimeoutExpired):
        process.wait(timeout=1)


class LocalReadiness(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, url):
        return None


def ready_port_available(url):
    parsed = urlsplit(url)
    port = parsed.port or 80
    checked = []
    try:
        addresses = socket.getaddrinfo(parsed.hostname, port, type=socket.SOCK_STREAM)
        with contextlib.ExitStack() as reservations:
            for family, kind, protocol, _, address in addresses:
                if address in checked:
                    continue
                if not ipaddress.ip_address(address[0]).is_loopback:
                    return False, "Readiness hostname resolved outside loopback"
                connection = reservations.enter_context(socket.socket(family, kind, protocol))
                connection.bind(address)
                checked.append(address)
            if not checked:
                return False, "Readiness hostname had no usable loopback address"
    except OSError as exc:
        return False, "Readiness port is occupied or unavailable before launch. " + str(exc)[:300]
    return True, "Loopback readiness port was available before service launch"


def wait_ready(process, url, deadline):
    opener = build_opener(ProxyHandler({}), LocalReadiness())
    last_error = "Readiness deadline expired"
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False, f"Service exited before readiness with exit {process.returncode}"
        try:
            timeout = min(1, max(0.01, deadline - time.monotonic()))
            with opener.open(Request(url, method="GET"), timeout=timeout) as response:
                if 200 <= response.status < 300:
                    if process.poll() is not None:
                        return False, f"Service exited during readiness with exit {process.returncode}"
                    if time.monotonic() >= deadline:
                        return False, "Readiness lifecycle deadline expired"
                    return True, "HTTP readiness passed"
                last_error = f"Readiness returned HTTP {response.status}"
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            last_error = str(exc)[:300]
        time.sleep(min(0.1, max(0, deadline - time.monotonic())))
    return False, "Readiness deadline expired. " + last_error


def output_tail(log):
    if not log.is_file():
        return ""
    with log.open("rb") as source:
        source.seek(max(0, log.stat().st_size - 2000))
        return source.read().decode("utf-8", errors="replace")


def journey_receipt(journey, repo, output, deadline, unavailable):
    name = journey["id"]
    scratch = output / "artifacts" / name
    scratch.mkdir(parents=True)
    log = output / "logs" / (name + ".log")
    log.parent.mkdir(exist_ok=True)
    expected = journey.get("expected_exit", 0)
    receipt = {"id": name, "title": journey["title"], "argv": journey["argv"], "expected_exit": expected,
               "exit": None, "status": "unavailable", "execution": "not_run", "log": str(log),
               "artifacts": [], "missing_evidence": [], "reasons": []}
    if unavailable or time.monotonic() >= deadline:
        receipt["reasons"].append(unavailable or "Verification lifecycle deadline expired")
        return receipt
    started = time.monotonic()
    process = None
    env = dict(os.environ, CODEX_TEAM_ARTIFACTS=str(scratch), PYTHONDONTWRITEBYTECODE="1")
    try:
        with log.open("wb") as stream:
            process = subprocess.Popen(journey["argv"], cwd=repo, env=env, stdin=subprocess.DEVNULL,
                                       stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                code = process.wait(timeout=max(0.001, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                receipt.update(status="failed", execution="timeout")
                receipt["reasons"].append("Journey exceeded the verification lifecycle deadline")
            else:
                receipt.update(status="passed" if code == expected else "failed", execution="completed", exit=code)
                if code != expected:
                    receipt["reasons"].append(f"Expected exit {expected}, observed {code}")
    except OSError as exc:
        receipt.update(status="failed", execution="launch_error")
        receipt["reasons"].append(str(exc)[:500])
    finally:
        stop_group(process)
    receipt["duration_seconds"] = round(time.monotonic() - started, 3)
    receipt["summary"] = output_tail(log)
    for artifact in journey.get("evidence", []):
        try:
            path = regular_path(scratch, artifact, "journey artifact")
            info = path.stat()
            receipt["artifacts"].append({"name": artifact, "path": str(path), "size": info.st_size,
                                         "sha256": file_digest(path)})
        except (TeamError, OSError) as exc:
            receipt["status"] = "failed"
            receipt["missing_evidence"].append(artifact)
            receipt["reasons"].append(str(exc))
    return receipt


def atomic_json(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as source:
        temporary = Path(source.name)
        source.write(json_bytes(value))
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def run_profile(repo, profile_path, output=None, timeout=60):
    repo = Path(repo).resolve()
    profile_path = Path(profile_path).expanduser()
    if not profile_path.is_absolute():
        profile_path = repo / profile_path
    profile_path = profile_path.resolve()
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 300:
        raise TeamError("Verification timeout must be greater than zero and at most 300 seconds")
    profile, raw = load_profile(profile_path, repo)
    before, sources_before, before_entries = repository_snapshot(repo, profile.get("source_paths", []))
    output = prepare_output(repo, output)
    profile_hash = sha256(raw).hexdigest()
    feature_map = {"name": profile["name"], "surface": profile["surface"], "profile_sha256": profile_hash,
                   "features": [{"id": item["id"], "title": item["title"], "argv": item["argv"],
                                 "expected_exit": item.get("expected_exit", 0), "evidence": item.get("evidence", [])}
                                for item in profile["journeys"]]}
    atomic_json(output / "feature-map.json", feature_map)
    started = time.monotonic()
    deadline = started + timeout
    receipt = {"schema_version": 1, "name": profile["name"], "surface": profile["surface"],
               "started_at": datetime.now(timezone.utc).isoformat(), "timeout_seconds": timeout,
               "profile": str(profile_path), "profile_sha256": profile_hash,
               "repository_before": before, "sources_before": sources_before,
               "output": str(output), "feature_map": str(output / "feature-map.json"),
               "status": "failed", "journeys": [], "service": None, "errors": []}
    process = None
    service_log = None
    unavailable = None
    try:
        if "start" in profile:
            scratch = output / "service"
            scratch.mkdir()
            log = scratch / "service.log"
            service_log = log.open("wb")
            service = {"argv": profile["start"], "ready_url": profile.get("ready_url"), "log": str(log),
                       "status": "unavailable", "reason": None}
            if "ready_url" in profile:
                service["readiness_scope"] = (
                    "Port freshness, HTTP response and supervised-process liveness. "
                    "Application identity requires a journey assertion."
                )
                available, message = ready_port_available(profile["ready_url"])
                service["port_preflight"] = {"available": available, "reason": message}
                if not available:
                    unavailable = message
            receipt["service"] = service
            if unavailable is None:
                try:
                    env = dict(os.environ, CODEX_TEAM_ARTIFACTS=str(scratch), PYTHONDONTWRITEBYTECODE="1")
                    process = subprocess.Popen(profile["start"], cwd=repo, env=env, stdin=subprocess.DEVNULL,
                                               stdout=service_log, stderr=subprocess.STDOUT, start_new_session=True)
                except OSError as exc:
                    unavailable = "Could not start the service. " + str(exc)[:500]
                else:
                    service.update(pid=process.pid, status="started")
                    if "ready_url" in profile:
                        ready, message = wait_ready(process, profile["ready_url"], deadline)
                        service["reason"] = message
                        service["status"] = "ready" if ready else "unavailable"
                        if not ready:
                            unavailable = message
            if unavailable:
                service["reason"] = unavailable
        for journey in profile["journeys"]:
            if process is not None and process.poll() is not None and unavailable is None:
                unavailable = f"The verification service exited early with exit {process.returncode}"
            receipt["journeys"].append(journey_receipt(journey, repo, output, deadline, unavailable))
    finally:
        if receipt["service"] is not None:
            receipt["service"]["running_before_cleanup"] = process is not None and process.poll() is None
        if process is not None and process.poll() is not None:
            receipt["errors"].append(f"The verification service exited before cleanup with exit {process.returncode}")
        stop_group(process)
        if service_log is not None:
            service_log.close()
    if unavailable:
        receipt["errors"].append(unavailable)
    try:
        after, sources_after, after_entries = repository_snapshot(repo, profile.get("source_paths", []))
        receipt.update(repository_after=after, sources_after=sources_after)
        changed = sorted(name for name in before_entries.keys() | after_entries.keys()
                         if before_entries.get(name) != after_entries.get(name))
        receipt["source_changes"] = changed
        if before != after:
            receipt["errors"].append("The Git HEAD, index, or source contents changed during verification")
        if profile_path.read_bytes() != raw:
            receipt["errors"].append("The verification profile changed during execution")
    except (TeamError, OSError) as exc:
        receipt["errors"].append(f"Could not confirm source preservation. {exc}")
    for journey in receipt["journeys"]:
        for artifact in journey["artifacts"]:
            try:
                path = regular_path(output / "artifacts" / journey["id"], artifact["name"], "journey artifact")
                if file_digest(path) != artifact["sha256"]:
                    raise TeamError("Artifact content changed after capture")
            except (TeamError, OSError) as exc:
                journey["status"] = "failed"
                journey["reasons"].append(str(exc))
    artifacts = [artifact for journey in receipt["journeys"] for artifact in journey["artifacts"]]
    receipt["scope"] = {"executed": [item["id"] for item in receipt["journeys"] if item["execution"] == "completed"],
                        "unavailable": [item["id"] for item in receipt["journeys"] if item["execution"] != "completed"],
                        "evidence": "captured" if artifacts else "unavailable",
                        "visual_acceptance": "not_evaluated",
                        "source_policy": "Git tracked and nonignored untracked files, plus explicit source_paths",
                        "basis": "Operator-configured journey commands and declared evidence files"}
    receipt["status"] = "passed" if not receipt["errors"] and all(item["status"] == "passed" for item in receipt["journeys"]) else "failed"
    receipt["duration_seconds"] = round(time.monotonic() - started, 3)
    receipt["completed_at"] = datetime.now(timezone.utc).isoformat()
    receipt["receipt"] = str(output / "verification.json")
    atomic_json(output / "verification.json", receipt)
    return receipt


def add_parser(subs):
    parser = subs.add_parser("verify", help="Run reusable project journeys and capture real execution evidence")
    parser.add_argument("--profile", type=Path, default=Path(".codex-team/verification.json"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timeout", type=float, default=60, help="Total execution deadline in seconds, at most 300")


def command(args, repo):
    result = run_profile(repo, args.profile, args.output, args.timeout)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] == "passed" else 1
