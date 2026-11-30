from contextlib import contextmanager, suppress
from hashlib import sha256
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener
import argparse
import base64
import fcntl
import hmac
import json
import math
import os
import platform
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
import uuid

from . import TeamError
from .git import git_text

VERSION = "0.2.30"
SOURCE = "b74275826e1a5e2fb2c65cc6497d5683a1f07818"
UPSTREAM = "https://github.com/alphaXiv/OpenResearch"
ASSETS = {
    ("Darwin", "arm64"): ("aarch64-apple-darwin", "10e901d4716f1aa5fb9db8429b796f2c1da4e56334d25a07fe85cfceb1485f23"),
    ("Darwin", "x86_64"): ("x86_64-apple-darwin", "6672f1a96a6cef228e91bfc03fbe83d0a3f662814cae83da9f6a10bb88f2cc0a"),
    ("Linux", "aarch64"): ("aarch64-unknown-linux-musl", "e07b12714029b58d05a0d20c1d3c73a68a4035ee7a6dc89f75c2eeaeddbf75d8"),
    ("Linux", "x86_64"): ("x86_64-unknown-linux-musl", "5fe06a3f912a12d3a4cb1a9c2469f12f14281188574ce80d758a26d9d8201a2f"),
}
PATCH_RANGES = [
    ("    state.chat.resume_quit_turns().await;\n", "    runtime.start();\n"),
    ("    spawn_claude_auth_monitor(\n", "    let live_events = state.chat.clone();\n"),
    ("    claude.start_reaper();\n", "    let chat = Arc::new(ChatHost::new(agent.clone(), codex.clone(), claude.clone()));\n"),
]
WATCH_BEFORE = "    let watcher = tokio::spawn(crate::engine::watch::keep_watching(stop));"
WATCH_AFTER = "    let no_agent = args.no_agent;\n    let watcher = tokio::spawn(async move {\n        if !no_agent {\n            crate::engine::watch::keep_watching(stop).await;\n        }\n    });"
PATCH_SHA = sha256(json.dumps([PATCH_RANGES, WATCH_BEFORE, WATCH_AFTER], separators=(",", ":")).encode()).hexdigest()
TERMINAL = {"done", "failed", "cancelled", "lost"}
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,100}\Z")


def add_parser(subs):
    parser = subs.add_parser("research", help="Use OpenResearch for literature and supervised local experiments")
    actions = parser.add_subparsers(dest="research_action", required=True)
    setup = actions.add_parser("setup")
    setup.add_argument("--engine", action="store_true")
    actions.add_parser("doctor")
    start = actions.add_parser("start")
    start.add_argument("--revision", default="HEAD")
    start.add_argument("--name")
    stop = actions.add_parser("stop")
    stop.add_argument("--cancel-active", action="store_true")
    actions.add_parser("status")
    experiment = actions.add_parser("experiment")
    experiment.add_argument("--title", required=True)
    experiment.add_argument("--description")
    experiment.add_argument("--parent")
    experiment.add_argument("--agent")
    experiment.add_argument("argv", nargs=argparse.REMAINDER)
    execute = actions.add_parser("execute")
    execute.add_argument("--experiment", required=True)
    execute.add_argument("--timeout", type=float, default=600)
    execute.add_argument("--wait", action="store_true")
    results = actions.add_parser("results")
    results.add_argument("--run", required=True)
    cancel = actions.add_parser("cancel")
    cancel.add_argument("--run", required=True)
    cancel.add_argument("--reason", default="Cancelled by the native researcher coordinator")
    search = actions.add_parser("search")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=15)
    paper = actions.add_parser("paper")
    paper.add_argument("id")
    paper.add_argument("--full", action="store_true")


def digest(path):
    value = sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def read(path, default=None):
    guard(path)
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default
    except (OSError, ValueError) as exc:
        raise TeamError(f"Unreadable research receipt {path}: {exc}") from exc


def write(path, value):
    guard(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex)
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    temporary.chmod(0o600)
    temporary.replace(path)


@contextmanager
def locked(root):
    guard(root)
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    guard(root / "research.lock")
    with (root / "research.lock").open("a") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise TeamError(f"Research operation already active at {root}; retry after it completes") from exc
        yield


def guard(path):
    if any(item.is_symlink() for item in (path, *path.parents)):
        raise TeamError(f"Research storage cannot traverse a symbolic link: {path}")


def locations(repo):
    root, tools = repo / ".codex-team/research", repo / ".codex-team/tools/openresearch"
    guard(root)
    guard(tools)
    return root, tools


def environment(root):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("ORX_", "OPENRESEARCH_"))}
    env.update(ORX_DATA_DIR=str(root / "data"), XDG_CONFIG_HOME=str(root / "config"),
               ORX_TELEMETRY_ENV="off", ORX_NO_UPDATE_CHECK="1", OPENRESEARCH_CLI_DISABLE_UPDATE="1")
    return env


def run(argv, *, cwd=None, env=None, timeout=60, log=None):
    try:
        result = subprocess.run(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=log or subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise TeamError(f"Research command failed: {exc}") from exc
    if result.returncode:
        raise TeamError(f"Research command exited {result.returncode}: "
                        + ((result.stdout or "")[-8000:] if log is None else str(log.name)))
    return result.stdout or ""


def download(url, path, expected):
    try:
        with build_opener().open(url, timeout=60) as response, path.open("wb") as file:
            total = 0
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > 200 * 1024 * 1024:
                    raise TeamError("OpenResearch download exceeds 200 MiB")
                file.write(chunk)
    except (OSError, URLError) as exc:
        raise TeamError(f"Could not download OpenResearch: {exc}") from exc
    if digest(path) != expected:
        raise TeamError("OpenResearch release checksum does not match the pinned manifest")


def setup(repo, engine):
    root, tools = locations(repo)
    system = (platform.system(), platform.machine())
    if system not in ASSETS:
        raise TeamError("OpenResearch setup supports macOS/Linux on arm64 or x86_64")
    target, checksum = ASSETS[system]
    tools.mkdir(parents=True, exist_ok=True, mode=0o700)
    binary = tools / "orx"
    guard(binary)
    cli = read(tools / "cli.json", {})
    engine_receipt = read(tools / "engine.json", {})
    metadata_valid = (cli.get("version") == VERSION and cli.get("platform") == target and cli.get("source") == SOURCE
                      and cli.get("archive_sha256") == checksum and cli.get("upstream") == UPSTREAM
                      and isinstance(cli.get("license_sha256"), str) and re.fullmatch("[0-9a-f]{64}", cli["license_sha256"]))
    if (tools / "cli.json").exists() and not metadata_valid:
        raise TeamError("Preserved an unrecognized OpenResearch CLI receipt; inspect it before setup")
    license_path = tools / "LICENSE"
    guard(license_path)
    if license_path.exists() and digest(license_path) not in {cli.get("license_sha256"), engine_receipt.get("license_sha256")}:
        raise TeamError("Preserved an unowned or modified OpenResearch LICENSE; inspect it before setup")
    valid = valid_cli(tools, cli)
    if binary.exists() and not valid:
        raise TeamError(f"Preserved an unowned or modified OpenResearch executable at {binary}; move it explicitly before setup")
    if not valid:
        with tempfile.TemporaryDirectory(prefix="openresearch-download-") as temporary:
            archive = Path(temporary) / "release.tar.gz"
            download(f"{UPSTREAM}/releases/download/v{VERSION}/openresearch-cli-{target}.tar.gz", archive, checksum)
            with tarfile.open(archive) as bundle:
                members = [item for item in bundle.getmembers() if item.isfile() and Path(item.name).name == "orx"]
                if len(members) != 1 or members[0].size > 200 * 1024 * 1024:
                    raise TeamError("Unexpected OpenResearch release archive")
                staged = tools / (".orx-" + uuid.uuid4().hex)
                with bundle.extractfile(members[0]) as source, staged.open("xb") as destination:
                    shutil.copyfileobj(source, destination)
                licenses = [item for item in bundle.getmembers() if item.isfile() and Path(item.name).name == "LICENSE"]
                if len(licenses) != 1 or licenses[0].size > 65536:
                    raise TeamError("OpenResearch release archive is missing its bounded MIT license")
                guard(tools / "LICENSE")
                with bundle.extractfile(licenses[0]) as source:
                    license_bytes = source.read()
                if license_path.exists() and digest(license_path) != sha256(license_bytes).hexdigest():
                    raise TeamError("Pinned release LICENSE differs from existing managed license; preserved it")
                if not license_path.exists():
                    license_path.write_bytes(license_bytes)
            staged.chmod(0o700)
            staged.replace(binary)
        write(tools / "cli.json", {"version": VERSION, "platform": target, "archive_sha256": checksum,
                                   "binary_sha256": digest(tools / "orx"), "source": SOURCE, "upstream": UPSTREAM,
                                   "license_sha256": digest(license_path)})
    if engine:
        build_engine(tools, target)
    return doctor(repo)


def build_engine(tools, target):
    existing = read(tools / "engine.json", {})
    guard(tools / "orx-engine")
    if any((tools / name).exists() for name in ("orx-engine", "engine.json", "no-agent.patch")) and not valid_engine(tools, existing):
        raise TeamError("Preserved an unowned or modified research engine; move it explicitly before setup")
    license_path = tools / "LICENSE"
    guard(license_path)
    cli = read(tools / "cli.json", {})
    if license_path.exists() and digest(license_path) not in {existing.get("license_sha256"), cli.get("license_sha256")}:
        raise TeamError("Preserved an unowned or modified OpenResearch LICENSE before engine setup")
    if not shutil.which("cargo") or not shutil.which("git"):
        raise TeamError("Patched OpenResearch engine requires Rust/Cargo and Git; CLI literature support is installed")
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")).expanduser().resolve()
    cache = cache / "codex-team/openresearch" / f"{VERSION}-{target}-{PATCH_SHA[:16]}"
    with locked(cache):
        cached = read(cache / "engine.json", {})
        binary = cache / "orx-engine"
        if not valid_engine(cache, cached):
            source = cache / "source"
            if not (source / ".git").exists():
                run(["git", "-c", "core.hooksPath=/dev/null", "init", str(source)])
                run(["git", "-C", str(source), "remote", "add", "origin", UPSTREAM + ".git"])
            try:
                current = run(["git", "-C", str(source), "rev-parse", "--verify", "HEAD"]).strip()
            except TeamError:
                current = None
            if current is None:
                if run(["git", "-C", str(source), "remote", "get-url", "origin"]).strip() != UPSTREAM + ".git":
                    raise TeamError("Incomplete OpenResearch source cache has an unexpected origin; preserved it")
                run(["git", "-C", str(source), "fetch", "--depth", "1", "origin", SOURCE], timeout=180)
                run(["git", "-c", "core.hooksPath=/dev/null", "-C", str(source), "checkout", "--detach", "FETCH_HEAD"])
            if run(["git", "-C", str(source), "rev-parse", "HEAD"]).strip() != SOURCE:
                raise TeamError("OpenResearch build checkout differs from pinned source")
            original = run(["git", "-C", str(source), "show", "HEAD:src/commands/up.rs"])
            patched = patch_source(original)
            changed = run(["git", "-C", str(source), "diff", "--name-only", "HEAD"]).splitlines()
            if (set(changed) - {"src/commands/up.rs"}
                    or (source / "src/commands/up.rs").read_text() not in {original, patched}):
                raise TeamError("OpenResearch cached source has changes outside the audited patch; preserve and inspect it before rebuilding")
            (source / "src/commands/up.rs").write_text(patched)
            (source / "ui/dist").mkdir(parents=True, exist_ok=True)
            (source / "ui/dist/index.html").write_text("<!doctype html><title>Codex Team headless research engine</title>")
            env = os.environ.copy()
            for key in ("ORX_OFFICIAL_RELEASE_BUILD", "ORX_DESKTOP_CANARY_TAG", "ORX_DESKTOP_CANARY_SHA"):
                env.pop(key, None)
            env["CARGO_TARGET_DIR"] = str(cache / "target")
            with (cache / "build.log").open("w") as log:
                print(f"Building pinned OpenResearch engine; log: {log.name}", file=sys.stderr, flush=True)
                run(["cargo", "build", "--locked", "--release", "-p", "orx-host", "--bin", "orx-host"],
                    cwd=source, env=env, timeout=1800, log=log)
                hosts = cache / "host-bin"
                hosts.mkdir(exist_ok=True)
                name = "orx-host-darwin-universal" if platform.system() == "Darwin" else "orx-host-linux-" + platform.machine()
                shutil.copy2(cache / "target/release/orx-host", hosts / name)
                env["ORX_EMBED_HOST_DIR"] = str(hosts)
                run(["cargo", "build", "--locked", "--release", "--bin", "orx"],
                    cwd=source, env=env, timeout=3600, log=log)
            shutil.copy2(cache / "target/release/orx", binary)
            binary.chmod(0o700)
            shutil.copy2(source / "LICENSE", cache / "LICENSE")
            (cache / "no-agent.patch").write_text(run(["git", "-C", str(source), "diff", "--", "src/commands/up.rs"]))
            cached = {"version": VERSION, "source": SOURCE, "upstream": UPSTREAM, "license": "MIT",
                      "platform": target, "patch_policy_sha256": PATCH_SHA, "patch_sha256": digest(cache / "no-agent.patch"), "binary_sha256": digest(binary),
                      "license_sha256": digest(cache / "LICENSE"), "host_sha256": digest(hosts / name),
                      "built_at": time.time(), "build_log": str(cache / "build.log"), "headless_ui": "placeholder"}
            write(cache / "engine.json", cached)
        for name in ("orx-engine", "LICENSE", "no-agent.patch", "engine.json"):
            guard(tools / name)
            staged = tools / ("." + name + "-" + uuid.uuid4().hex)
            shutil.copy2(cache / name, staged)
            staged.replace(tools / name)


def patch_source(original):
    patched = original
    for start, end in PATCH_RANGES:
        if patched.count(start) != 1 or patched.count(end) != 1:
            raise TeamError("Pinned OpenResearch source does not match the audited no-agent patch")
        begin = patched.index(start)
        finish = patched.index(end, begin)
        block = patched[begin:finish]
        patched = patched[:begin] + "    if !args.no_agent {\n" + "".join("    " + line if line.strip() else line for line in block.splitlines(keepends=True)) + "    }\n" + patched[finish:]
    if patched.count(WATCH_BEFORE) != 1:
        raise TeamError("Pinned engine watcher differs from audited source")
    return patched.replace(WATCH_BEFORE, WATCH_AFTER)


def valid_engine(tools, receipt):
    for name in ("orx-engine", "no-agent.patch", "LICENSE"):
        guard(tools / name)
    target = ASSETS.get((platform.system(), platform.machine()), (None,))[0]
    return (target is not None and receipt.get("platform") == target and receipt.get("source") == SOURCE and receipt.get("patch_policy_sha256") == PATCH_SHA
            and receipt.get("version") == VERSION and (tools / "orx-engine").is_file()
            and digest(tools / "orx-engine") == receipt.get("binary_sha256")
            and (tools / "no-agent.patch").is_file() and digest(tools / "no-agent.patch") == receipt.get("patch_sha256")
            and (tools / "LICENSE").is_file() and digest(tools / "LICENSE") == receipt.get("license_sha256"))


def valid_cli(tools, receipt):
    for name in ("orx", "LICENSE"):
        guard(tools / name)
    target, checksum = ASSETS.get((platform.system(), platform.machine()), (None, None))
    return (target is not None and receipt.get("source") == SOURCE and receipt.get("version") == VERSION
            and receipt.get("upstream") == UPSTREAM and receipt.get("platform") == target
            and receipt.get("archive_sha256") == checksum and (tools / "orx").is_file()
            and digest(tools / "orx") == receipt.get("binary_sha256") and (tools / "LICENSE").is_file()
            and digest(tools / "LICENSE") == receipt.get("license_sha256"))


def doctor(repo):
    root, tools = locations(repo)
    cli = read(tools / "cli.json", {})
    guard(tools / "orx")
    installed = valid_cli(tools, cli)
    engine = read(tools / "engine.json", {})
    return {"cli_ready": installed, "engine_ready": valid_engine(tools, engine), "version": VERSION,
            "source": SOURCE, "patch_policy_sha256": PATCH_SHA, "tools": str(tools), "state": str(root),
            "runtime": {name: shutil.which(name) for name in ("git", "bash", "cargo")},
            "engine_receipt": engine or None, "compute": "local", "telemetry": False, "engine_llm": False}


def process_identity(pid):
    try:
        value = subprocess.check_output(["ps", "-p", str(pid), "-o", "stat=", "-o", "lstart=", "-o", "command="],
                                        text=True, timeout=5).strip()
        parts = value.split(None, 1)
        return parts[1].strip() if len(parts) == 2 and not parts[0].startswith("Z") else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def descriptor(root):
    key = sha256(os.fsencode((root / "data").resolve())).hexdigest()[:32]
    return read(Path("/tmp").resolve() / f"orx-{os.geteuid()}" / f"{key}.server.json", {})


def http(port, path, body=None):
    if type(port) is not int or not 1 <= port <= 65535 or not path.startswith("/api/"):
        raise TeamError("Invalid loopback research endpoint")
    request = Request(f"http://127.0.0.1:{port}{path}",
                      data=None if body is None else json.dumps(body).encode(),
                      headers={"Content-Type": "application/json"})
    try:
        with build_opener(ProxyHandler({})).open(request, timeout=30) as response:
            raw = response.read(16 * 1024 * 1024 + 1)
            if len(raw) > 16 * 1024 * 1024:
                raise TeamError("Research API response exceeds 16 MiB")
            return json.loads(raw)
    except (OSError, ValueError, HTTPError, URLError) as exc:
        raise TeamError(f"Local research engine API failed: {exc}") from exc


def attached(root):
    owner = read(root / "engine-owner.json", {})
    server = descriptor(root)
    if (not owner or any(server.get(key) != owner.get(key) for key in ("pid", "port", "instance", "starttime", "token"))
            or not owner.get("process") or process_identity(owner["pid"]) != owner["process"]):
        raise TeamError("Research engine is stopped or ownership cannot be verified; run research start")
    nonce = uuid.uuid4().hex
    hello = http(server["port"], "/api/v2/hello?nonce=" + nonce)
    expected = base64.b64encode(hmac.new(server["token"].encode(), (server["instance"] + "\0" + nonce).encode(), "sha256").digest()).decode()
    if hello.get("instance") != server["instance"] or not hmac.compare_digest(hello.get("proof", ""), expected):
        raise TeamError("Research engine identity proof does not match its private receipt")
    return server


def api(root, path, body=None):
    server = attached(root)
    return http(server["port"], path, body)


def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise TeamError("Research identifiers must be bounded alphanumeric IDs")
    return value


def project(root):
    value = read(root / "project.json")
    if not value:
        raise TeamError("Start a research workspace with research start first")
    return value


def start(repo, revision="HEAD", name=None):
    root, tools = locations(repo)
    saved = read(root / "project.json")
    if saved and revision != "HEAD" and git_text(repo, "rev-parse", "--verify", revision + "^{commit}").strip() != saved["base_sha"]:
        raise TeamError("This research workspace is already pinned to a different base revision; preserve it and use a separate project")
    if not valid_engine(tools, read(tools / "engine.json", {})):
        raise TeamError("A verified patched engine is required: team research setup --engine")
    try:
        attached(root)
        return status(repo)
    except TeamError:
        owner = read(root / "engine-owner.json", {})
        if owner.get("pid") and process_identity(owner["pid"]) == owner.get("process"):
            raise TeamError("Owned research process is still running but could not be authenticated; inspect engine.log")
    (root / "data").mkdir(parents=True, exist_ok=True, mode=0o700)
    if descriptor(root):
        old = descriptor(root)
        if old.get("pid") and process_identity(old["pid"]):
            raise TeamError("An unowned engine already uses this research data root; refusing to attach or stop it")
    guard(root / "engine.log")
    with (root / "engine.log").open("a") as log:
        child = subprocess.Popen([str(tools / "orx-engine"), "--no-telemetry", "up", "--headless", "--no-browser", "--no-agent", "--port", "0"],
                                 cwd=repo, env=environment(root), stdin=subprocess.DEVNULL,
                                 stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    owner = None
    try:
        for _ in range(300):
            server = descriptor(root)
            if server.get("pid") == child.pid:
                owner = {**server, "process": process_identity(child.pid), "data_root": str(root / "data"), "started": time.time()}
                write(root / "engine-owner.json", owner)
                attached(root)
                break
            if child.poll() is not None:
                raise TeamError(f"Research engine exited {child.returncode}; see {root / 'engine.log'}")
            time.sleep(0.1)
        else:
            raise TeamError("Research engine did not announce readiness within 30 seconds")
        if not read(root / "project.json"):
            base = git_text(repo, "rev-parse", "--verify", revision + "^{commit}").strip()
            workspace = root / "workspace"
            if workspace.exists():
                raise TeamError("Unregistered research workspace already exists; preserve it and inspect before restarting")
            run(["git", "-c", "core.hooksPath=/dev/null", "clone", "--no-hardlinks", "--no-checkout", str(repo), str(workspace)], timeout=180)
            run(["git", "-c", "core.hooksPath=/dev/null", "-C", str(workspace), "checkout", "-b", "research/base", base])
            response = api(root, "/api/projects", {"name": name or repo.name, "path": str(workspace),
                           "githubSyncEnabled": False, "starterAgent": {"harness": "codex", "model": None, "profile": None}})
            value = {"project": response["project"], "workspace": str(workspace), "source_repository": str(repo), "base_sha": base}
            write(root / "project.json", value)
        return status(repo)
    except BaseException:
        if child.poll() is None:
            child.terminate()
            with suppress(subprocess.TimeoutExpired):
                child.wait(timeout=10)
            if child.poll() is None:
                child.kill()
        raise


def status(repo):
    root, _ = locations(repo)
    saved = read(root / "project.json")
    result = {"state": str(root), "project": saved, "compute": "local", "telemetry": False, "engine_llm": False}
    try:
        server = attached(root)
        result.update(running=True, engine={key: server[key] for key in ("pid", "port", "instance", "version")})
        if saved:
            key = identifier(saved["project"]["id"])
            result.update(api(root, f"/api/projects/{key}/experiments"))
            result.update(api(root, f"/api/projects/{key}/runs"))
    except TeamError as exc:
        result.update(running=False, detail=str(exc))
    return result


def owned_run(root, key):
    key = identifier(key)
    run_info = api(root, f"/api/runs/{key}")["run"]
    if run_info.get("projectId") != project(root)["project"]["id"]:
        raise TeamError("Run belongs to another research project")
    return run_info


def cancel(root, key, reason):
    owned_run(root, key)
    api(root, f"/api/runs/{identifier(key)}/cancel", {"reason": reason})
    return owned_run(root, key)


def stop(repo, cancel_active):
    root, _ = locations(repo)
    server = attached(root)
    key = identifier(project(root)["project"]["id"])
    active = [item for item in api(root, f"/api/projects/{key}/runs")["runs"] if item["status"] not in TERMINAL]
    if active and not cancel_active:
        raise TeamError("Research runs are active; use stop --cancel-active or wait for their results")
    for item in active:
        cancel(root, item["id"], "Research engine stopped by the native coordinator")
    deadline = time.monotonic() + 30
    while any(owned_run(root, item["id"])["status"] not in TERMINAL for item in active):
        if time.monotonic() >= deadline:
            raise TeamError("Cancellation is not confirmed; engine left running to supervise its jobs")
        time.sleep(0.25)
    attached(root)
    os.kill(server["pid"], signal.SIGTERM)
    deadline = time.monotonic() + 15
    identity = read(root / "engine-owner.json")["process"]
    while process_identity(server["pid"]) == identity:
        if time.monotonic() >= deadline:
            raise TeamError("Research engine has not stopped; retained its ownership receipt")
        time.sleep(0.1)
    return {"stopped": True, "pid": server["pid"], "data_preserved": str(root)}


def experiment(repo, args):
    root, tools = locations(repo)
    saved = project(root)
    if not valid_cli(tools, read(tools / "cli.json", {})):
        raise TeamError("A verified pinned OpenResearch CLI is required; run research setup")
    attached(root)
    argv = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
    if (not argv or len(argv) > 128 or not argv[0].strip()
            or any("\0" in item or len(item) > 32768 for item in argv)
            or sum(len(item) for item in argv) > 65536):
        raise TeamError("Provide a bounded experiment argument vector after --")
    if not 1 <= len(args.title.strip()) <= 200 or (args.description and len(args.description) > 20000):
        raise TeamError("Experiment title/description is too long or empty")
    agent = args.agent or os.environ.get("CODEX_THREAD_ID")
    if agent and (len(agent) > 256 or "\0" in agent):
        raise TeamError("Native agent identity is too long or invalid")
    key = identifier(saved["project"]["id"])
    before = {item["id"] for item in api(root, f"/api/projects/{key}/experiments")["experiments"]}
    command = [str(tools / "orx"), "--no-telemetry", "create-experiment", key, "--title", args.title,
               "--run-command", shlex.join(argv)]
    if args.description:
        command += ["--description", args.description]
    if args.parent:
        command += ["--parent", identifier(args.parent)]
    output = run(command, cwd=saved["workspace"], env=environment(root))
    created = [item for item in api(root, f"/api/projects/{key}/experiments")["experiments"] if item["id"] not in before]
    if len(created) != 1:
        raise TeamError("Could not identify the experiment created by the engine")
    cwd = root / "worktrees" / identifier(created[0]["id"])
    guard(cwd)
    run(["git", "-c", "core.hooksPath=/dev/null", "-C", saved["workspace"], "worktree", "add", str(cwd), created[0]["branchName"]])
    value = {"experiment": created[0], "argv": argv, "output": output, "native_agent": agent, "cwd": str(cwd)}
    write(root / "experiments" / (created[0]["id"] + ".json"), value)
    return value


def execute(repo, args):
    root, _ = locations(repo)
    if not math.isfinite(args.timeout) or not 1 <= args.timeout <= 604800:
        raise TeamError("Research timeout must be between 1 second and 7 days")
    key = identifier(args.experiment)
    spec = read(root / "experiments" / (key + ".json"))
    if not spec:
        raise TeamError("Only experiments created through this local adapter can be executed")
    experiments = api(root, f"/api/projects/{identifier(project(root)['project']['id'])}/experiments")["experiments"]
    stored = next((item for item in experiments if item["id"] == key), None)
    if stored is None or stored.get("runCommand") != shlex.join(spec["argv"]):
        raise TeamError("Engine experiment command differs from its recorded argument vector")
    if not spec.get("cwd") or run(["git", "-C", spec["cwd"], "status", "--porcelain", "--untracked-files=all"]).strip():
        raise TeamError("Commit the experiment's source changes in its returned cwd before execute; only committed files are archived")
    branch = run(["git", "-C", spec["cwd"], "symbolic-ref", "--short", "HEAD"]).strip()
    expected_head = run(["git", "-C", spec["cwd"], "rev-parse", "HEAD"]).strip()
    engine_head = run(["git", "-C", project(root)["workspace"], "rev-parse", "--verify", "refs/heads/" + stored["branchName"]]).strip()
    if branch != stored["branchName"] or expected_head != engine_head:
        raise TeamError("Experiment cwd must be on its recorded branch at the engine's exact candidate commit")
    run_info = api(root, "/api/runs", {"experimentId": key, "backend": "local", "telemetrySuppressed": True})["run"]
    key = identifier(run_info["id"])
    receipt = {"run": run_info, "experiment": args.experiment, "argv": spec["argv"], "deadline": time.time() + args.timeout,
               "started": time.time(), "backend": "local", "native_agent": spec.get("native_agent"), "supervision": "starting",
               "expected_commit": expected_head}
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path(__file__).resolve().parent.parent) + os.pathsep + env.get("PYTHONPATH", "")
    try:
        if run_info.get("commitSha") != expected_head or run_info.get("backend", {}).get("kind") != "local_job":
            raise TeamError("Engine run differs from the required local backend or exact experiment commit")
        write(root / "runs" / (key + ".json"), receipt)
        guard(root / "watch.log")
        with (root / "watch.log").open("a") as log:
            child = subprocess.Popen([sys.executable, "-m", "codex_team.research", str(repo), key], env=env,
                                     stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        for _ in range(50):
            if read(root / "runs" / (key + ".json"), {}).get("watchdog_pid") == child.pid:
                break
            if child.poll() is not None:
                raise TeamError("Research watchdog exited before announcing supervision")
            time.sleep(0.1)
        else:
            raise TeamError("Research watchdog did not announce supervision within 5 seconds")
    except (OSError, TeamError) as exc:
        receipt.update(supervision="watchdog_failed", error=str(exc))
        with suppress(OSError, TeamError):
            write(root / "runs" / (key + ".json"), receipt)
        try:
            cancel(root, key, "Local research watchdog could not start")
        except TeamError as cancel_error:
            raise TeamError(f"Research watchdog failed and cancellation was not confirmed: {cancel_error}; inspect run {key}") from exc
        raise TeamError(f"Research watchdog failed; cancellation requested for run {key}: {exc}") from exc
    return {"run": run_info, "deadline": receipt["deadline"], "watchdog_pid": child.pid, "receipt": str(root / "runs" / (key + ".json"))}


def results(repo, key):
    root, _ = locations(repo)
    run_info = owned_run(root, key)
    page = api(root, f"/api/runs/{identifier(key)}/logs")
    raw = base64.b64decode(page.get("dataBase64", ""))
    log_path = root / "data/run-logs" / (key + ".log")
    guard(log_path)
    if log_path.is_file():
        with log_path.open("rb") as file:
            file.seek(0, os.SEEK_END)
            size = file.tell()
            file.seek(max(0, size - 262144))
            raw = file.read(262144)
    log = raw.decode("utf-8", errors="replace")
    metrics = []
    for line in log.splitlines():
        if line.startswith("::orx:: "):
            with suppress(ValueError):
                metrics.append(json.loads(line[8:]))
    directory = root / "data/local-runs" / key
    artifacts = []
    if directory.is_dir():
        for path in directory.rglob("*"):
            if len(artifacts) >= 256:
                break
            if path.is_file() and not path.is_symlink():
                artifacts.append({"path": str(path), "bytes": path.stat().st_size})
    supervision = read(root / "runs" / (key + ".json"))
    if supervision:
        supervision["watchdog_alive"] = bool(supervision.get("watchdog_process") and
            process_identity(supervision.get("watchdog_pid")) == supervision["watchdog_process"])
        supervision["deadline_exceeded"] = time.time() > supervision["deadline"]
    return {"run": run_info, "supervision": supervision, "metrics": metrics[-100:],
            "log_tail": log[-16000:], "logs": {"path": str(log_path), "tail_bytes": len(raw), "tail_limit": 262144,
            "metrics_scope": "latest bounded log tail", "next_cursor": page.get("nextCursor"), "eof": page.get("eof")},
            "artifacts": artifacts, "artifact_directory": str(directory), "scientific_validation": "native researcher and independent review required"}


def watch(repo, key):
    root, _ = locations(repo)
    path = root / "runs" / (identifier(key) + ".json")
    receipt = read(path)
    if not receipt:
        return 1
    receipt.update(watchdog_pid=os.getpid(), watchdog_process=process_identity(os.getpid()), supervision="running")
    write(path, receipt)
    try:
        return watch_loop(root, key, path, receipt)
    except BaseException as exc:
        with suppress(Exception):
            cancel(root, key, "Local research supervision failed")
        receipt.update(supervision="watchdog_failed", error=str(exc), checked_at=time.time())
        with suppress(OSError, TeamError):
            write(path, receipt)
        return 1


def watch_loop(root, key, path, receipt):
    unavailable = None
    while True:
        try:
            current = owned_run(root, key)
            receipt["run"] = current
            receipt["checked_at"] = time.time()
            unavailable = None
            if current["status"] in TERMINAL:
                if current.get("endedAt") and current["endedAt"] / 1000 > receipt["deadline"]:
                    receipt["timed_out"] = True
                receipt["supervision"] = "complete"
                write(path, receipt)
                return 0
            if time.time() >= receipt["deadline"]:
                receipt["timed_out"] = True
                write(path, receipt)
                cancel(root, key, "Native research command exceeded its recorded deadline")
                receipt["supervision"] = "timeout_cancelling"
            write(path, receipt)
        except TeamError as exc:
            unavailable = unavailable or time.time()
            receipt.update(supervision="engine_unavailable", error=str(exc), checked_at=time.time())
            write(path, receipt)
            if time.time() - unavailable >= 300:
                return 1
        time.sleep(1)


def command(args, repo):
    root, tools = locations(repo)
    action = args.research_action
    if action in {"search", "paper"}:
        if not doctor(repo)["cli_ready"]:
            raise TeamError("Install the pinned research CLI with team research setup")
        if action == "search":
            if not 1 <= args.limit <= 200 or not 1 <= len(args.query) <= 4000:
                raise TeamError("Research search needs a query up to4000 characters and limit1–200")
            argv = ["discover", "keyword", args.query, "--limit", str(args.limit)]
        else:
            if not 1 <= len(args.id) <= 300 or "\0" in args.id:
                raise TeamError("Invalid literature paper identifier")
            argv = ["paper", args.id] + (["--full"] if args.full else [])
        output = run([str(tools / "orx"), "--no-telemetry", *argv], env=environment(root), timeout=120)
        try:
            value = json.loads(output)
        except ValueError:
            value = {"text": output}
    else:
        with locked(root):
            if action == "setup":
                value = setup(repo, args.engine)
            elif action == "doctor":
                value = doctor(repo)
            elif action == "start":
                value = start(repo, args.revision, args.name)
            elif action == "status":
                value = status(repo)
            elif action == "stop":
                value = stop(repo, args.cancel_active)
            elif action == "experiment":
                value = experiment(repo, args)
            elif action == "execute":
                value = execute(repo, args)
            elif action == "results":
                value = results(repo, identifier(args.run))
            elif action == "cancel":
                value = cancel(root, identifier(args.run), args.reason)
            else:
                raise TeamError("Unknown research action")
        if action == "execute" and args.wait:
            key = value["run"]["id"]
            while True:
                result = results(repo, key)
                supervisor = result.get("supervision") or {}
                if result["run"]["status"] in TERMINAL and (supervisor.get("supervision") == "complete" or not supervisor.get("watchdog_alive")):
                    value = result
                    break
                if time.time() > value["deadline"] + 45:
                    raise TeamError("Research cancellation has not completed; inspect results and watchdog receipt")
                time.sleep(0.5)
    print(json.dumps(value, ensure_ascii=False, indent=2))
    if action == "execute" and args.wait:
        supervisor = value.get("supervision") or {}
        return 0 if (value["run"]["status"] == "done" and value["run"].get("exitCode") == 0
                     and supervisor.get("supervision") == "complete" and not supervisor.get("timed_out")) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(watch(Path(sys.argv[1]).resolve(), sys.argv[2]))
