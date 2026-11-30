from contextlib import contextmanager
from hashlib import sha256
from html import escape
from pathlib import Path, PurePosixPath
import fcntl
import json
import os
import re
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree

from . import TeamError
from .git import git
from .settings import RESOURCES

PELE_VERSION = "1.13.0"
PELE_INTEGRITY = "sha512-Ie8UKY9x00MsuR3jO6AzUwzK2Z6MIV3Tf4EDdITiuk8Uaz8K7g0R082WqsqNaSU8DdgkrRvZThzhit83mi/uiw=="
RUNTIME = ".codex-team/tools/pele"
DEFAULT_SPEC = "docs/architecture/architecture.json"
DEFAULT_OUTPUT = "docs/architecture/site"
OUTPUT_FILES = {"index.html", "overview.md"}
CACHES = {".git", ".codex-team", "node_modules", "__pycache__", ".venv", ".pytest_cache", ".mypy_cache"}
IDENTIFIER = re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")


def add_parser(subs):
    parser = subs.add_parser("architecture", help="Maintain and render local architecture plans with Pele")
    modes = parser.add_subparsers(dest="architecture_command", required=True)
    modes.add_parser("setup", help="Install the pinned Pele renderer locally")
    for name in ("init", "render", "check"):
        action = modes.add_parser(name)
        action.add_argument("--spec", type=Path, default=Path(DEFAULT_SPEC))
        if name in {"render", "check"}:
            action.add_argument("--output", type=Path, default=Path(DEFAULT_OUTPUT))
        if name == "render":
            action.add_argument("--theme", choices=("light", "dark"), default="light")


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def digest(raw):
    return sha256(raw).hexdigest()


def text(value, label, maximum):
    if not isinstance(value, str) or not value.strip() or "\x00" in value or len(value) > maximum:
        raise TeamError(f"{label} must contain 1–{maximum} characters")
    return value


def path_in_repo(repo, value, *, root=False):
    path = Path(value).expanduser()
    if path.is_absolute():
        try:
            value = path.relative_to(repo).as_posix()
        except ValueError as exc:
            raise TeamError(f"Architecture path must remain inside the repository: {path}") from exc
    else:
        value = path.as_posix()
    relative = PurePosixPath(value)
    if (not value or ".." in relative.parts or "\\" in value or "\x00" in value
            or ".git" in relative.parts or (value == "." and not root)):
        raise TeamError(f"Invalid architecture path: {value}")
    current = repo
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise TeamError(f"Architecture path crosses a symlink: {current}")
    if not current.resolve().is_relative_to(repo):
        raise TeamError(f"Architecture path escapes the repository: {value}")
    return current


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise TeamError(f"Repeated architecture field: {key}")
        result[key] = value
    return result


def read_json(path, limit=2_000_000):
    try:
        with path.open("rb") as stream:
            raw = stream.read(limit + 1)
        if len(raw) > limit:
            raise TeamError(f"Architecture file is too large: {path}")
        return json.loads(raw, object_pairs_hook=unique_object), raw
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise TeamError(f"Could not read architecture JSON {path}: {exc}") from exc


def fields(value, required, optional, label):
    if not isinstance(value, dict) or not set(required) <= value.keys() or value.keys() - set(required) - set(optional):
        raise TeamError(f"{label} needs fields {', '.join(required)}")


def strings(value, label, maximum=64):
    if not isinstance(value, list) or len(value) > maximum:
        raise TeamError(f"{label} must be an array with at most {maximum} strings")
    for item in value:
        text(item, label, 4000)


def load_spec(repo, path):
    value, raw = read_json(path)
    fields(value, ("name", "status", "summary", "source_paths", "diagrams", "decisions"), (), "Architecture specification")
    text(value["name"], "Architecture name", 200)
    text(value["summary"], "Architecture summary", 8000)
    if not isinstance(value["status"], str) or value["status"] not in {"proposed", "implemented", "mixed"}:
        raise TeamError("Architecture status must be proposed, implemented or mixed")
    strings(value["source_paths"], "Architecture source_paths")
    if len(set(value["source_paths"])) != len(value["source_paths"]):
        raise TeamError("Architecture source_paths must be distinct")
    for name in value["source_paths"]:
        source = path_in_repo(repo, name, root=True)
        if not source.is_file() and not source.is_dir():
            raise TeamError(f"Architecture source does not exist: {name}")
    diagrams = value["diagrams"]
    if not isinstance(diagrams, list) or not 1 <= len(diagrams) <= 24:
        raise TeamError("Architecture needs 1–24 diagrams")
    seen = set()
    for diagram in diagrams:
        fields(diagram, ("id", "title", "mermaid"), ("description",), "Architecture diagram")
        name = diagram["id"]
        if not isinstance(name, str) or not IDENTIFIER.fullmatch(name) or name in seen:
            raise TeamError("Diagram IDs must be distinct lowercase slugs")
        seen.add(name)
        text(diagram["title"], "Diagram title", 300)
        text(diagram["mermaid"], "Mermaid source", 80000)
        if "description" in diagram:
            text(diagram["description"], "Diagram description", 4000)
    decisions = value["decisions"]
    if not isinstance(decisions, list) or len(decisions) > 64:
        raise TeamError("Architecture decisions must contain at most 64 records")
    for decision in decisions:
        fields(decision, ("title", "decision", "status", "rationale"), ("alternatives",), "Architecture decision")
        for name in ("title", "decision", "rationale"):
            text(decision[name], f"Decision {name}", 8000)
        if not isinstance(decision["status"], str) or decision["status"] not in {"proposed", "accepted", "superseded"}:
            raise TeamError("Decision status must be proposed, accepted or superseded")
        if "alternatives" in decision:
            strings(decision["alternatives"], "Decision alternatives", 20)
    return value, raw


@contextmanager
def locked(repo):
    path = path_in_repo(repo, ".codex-team/architecture.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise TeamError("Another architecture command is running in this repository") from exc
        yield


def node_binary():
    binary = shutil.which("node")
    if not binary:
        raise TeamError("Pele rendering requires Node.js 20 or newer")
    try:
        result = subprocess.run([binary, "--version"], capture_output=True, text=True, timeout=10, check=True)
        version = result.stdout.strip()
        if not re.fullmatch(r"v\d+\.\d+\.\d+(?:[-+].*)?", version) or int(version[1:].split(".", 1)[0]) < 20:
            raise TeamError("Pele rendering requires Node.js 20 or newer")
    except (OSError, subprocess.SubprocessError) as exc:
        raise TeamError(f"Could not inspect Node.js: {exc}") from exc
    return binary


def package_digest(directory):
    files = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise TeamError(f"Pele runtime contains a symlink: {path}")
        if path.is_file():
            if len(files) >= 2000 or path.stat().st_size > 20_000_000:
                raise TeamError("Pele runtime exceeds the expected package size")
            files[path.relative_to(directory).as_posix()] = digest(path.read_bytes())
    return digest(encoded(files))


def runtime_info(repo, *, marker=True, directory=None):
    runtime = path_in_repo(repo, directory or RUNTIME)
    lock_path = path_in_repo(repo, runtime / "package-lock.json")
    package_path = path_in_repo(repo, runtime / "node_modules/pele/package.json")
    lock, lock_raw = read_json(lock_path)
    package, package_raw = read_json(package_path)
    entry = lock.get("packages", {}).get("node_modules/pele", {}) if isinstance(lock, dict) else {}
    if (not isinstance(package, dict) or not isinstance(entry, dict) or package.get("name") != "pele" or package.get("version") != PELE_VERSION
            or package.get("license") != "MIT" or entry.get("version") != PELE_VERSION
            or entry.get("integrity") != PELE_INTEGRITY):
        raise TeamError("The local Pele runtime does not match the pinned version and integrity")
    contents = package_digest(package_path.parent)
    if marker:
        installed, _ = read_json(path_in_repo(repo, runtime / ".codex-team-pele.json"))
        if (not isinstance(installed, dict) or installed.get("version") != PELE_VERSION
                or installed.get("package_sha256") != contents):
            raise TeamError("The installed Pele runtime changed. Inspect it before running architecture setup again.")
    adapter = RESOURCES / "pele-render.mjs"
    if adapter.is_symlink() or not adapter.is_file():
        raise TeamError("The packaged Pele adapter is unavailable")
    return {"name": "pele", "version": PELE_VERSION, "license": "MIT", "integrity": PELE_INTEGRITY,
            "runtime": RUNTIME, "lock_sha256": digest(lock_raw), "package_sha256": contents,
            "package_manifest_sha256": digest(package_raw), "adapter_sha256": digest(adapter.read_bytes())}


def setup(repo):
    node_binary()
    runtime = path_in_repo(repo, RUNTIME)
    if runtime.exists() and any(runtime.iterdir()):
        return {"status": "ready", "renderer": runtime_info(repo)}
    npm = shutil.which("npm")
    if not npm:
        raise TeamError("Pele setup requires npm")
    runtime.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".pele-", dir=runtime.parent) as temporary:
        staging = Path(temporary).resolve() / "runtime"
        staging.mkdir()
        try:
            result = subprocess.run([npm, "install", "--prefix", str(staging), "--ignore-scripts", "--no-audit",
                                     "--no-fund", "--save-exact", "pele@" + PELE_VERSION],
                                    capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.SubprocessError) as exc:
            raise TeamError(f"Local Pele installation failed: {exc}") from exc
        if result.returncode:
            raise TeamError("Local Pele installation failed: " + result.stderr[-1500:])
        info = runtime_info(repo, marker=False, directory=staging)
        (staging / ".codex-team-pele.json").write_bytes(encoded({"version": PELE_VERSION, "package_sha256": info["package_sha256"]}))
        if runtime.exists():
            runtime.rmdir()
        staging.rename(runtime)
    return {"status": "installed", "renderer": runtime_info(repo)}


def init(repo, path):
    if path.exists():
        raise TeamError(f"Architecture specification already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    value = {"name": repo.name + " architecture", "status": "proposed",
             "summary": "Proposed scaffold for review. Replace the sample with observed components and verified source references.",
             "source_paths": [], "diagrams": [{"id": "proposal", "title": "Proposed component flow",
             "description": "Illustrative components. Confirm their names, boundaries and interactions against the project.",
             "mermaid": "flowchart LR\n  User[User] --> Interface[Proposed interface]\n  Interface --> Service[Proposed service]\n  Service --> Data[Proposed storage]"}], "decisions": []}
    with path.open("xb") as stream:
        stream.write(encoded(value))
    return {"status": "proposed", "spec": str(path), "next": "Review and replace the illustrative scaffold before implementation."}


def source_files(repo, spec, exclusions):
    listing = git(repo, "ls-files", "--cached", "--others", "--exclude-standard", "-z").stdout
    names = {os.fsdecode(item) for item in listing.split(b"\0") if item}
    selected = {}
    roots = [path_in_repo(repo, name, root=True) for name in spec["source_paths"]]
    for name in sorted(names):
        path = repo / name
        if any(part in CACHES for part in PurePosixPath(name).parts):
            continue
        if any(path == excluded or path.is_relative_to(excluded) for excluded in exclusions):
            continue
        if not any(path == root or path.is_relative_to(root) for root in roots):
            continue
        path = path_in_repo(repo, name)
        if not path.is_file():
            raise TeamError(f"Architecture source is not a regular file: {name}")
        selected[name] = digest(path.read_bytes())
        if len(selected) > 20000:
            raise TeamError("Architecture source selection exceeds 20,000 files")
    for name, root in zip(spec["source_paths"], roots):
        if not any(repo / selected_name == root or (repo / selected_name).is_relative_to(root) for selected_name in selected):
            raise TeamError(f"No tracked or nonignored source files can be fingerprinted under {name}. Inspect ignored files and generated-output exclusions.")
    return selected


def svg_text(value):
    if not isinstance(value, str) or len(value) > 5_000_000:
        raise TeamError("Pele returned an invalid SVG")
    try:
        root = ElementTree.fromstring(value)
    except ElementTree.ParseError as exc:
        raise TeamError(f"Pele returned malformed SVG: {exc}") from exc
    if root.tag.rsplit("}", 1)[-1] != "svg":
        raise TeamError("Pele output needs an SVG root")
    for element in root.iter():
        if element.tag.rsplit("}", 1)[-1].lower() in {"script", "foreignobject", "image", "iframe", "object", "embed"}:
            raise TeamError("Pele returned active or external SVG content")
        for key, contents in element.attrib.items():
            attribute = key.rsplit("}", 1)[-1].lower()
            if attribute.startswith("on") or (attribute in {"href", "src"} and not contents.startswith("#")):
                raise TeamError("Pele returned an unsafe SVG attribute")
    return value


def render_diagrams(repo, spec, theme):
    info = runtime_info(repo)
    binary = node_binary()
    payload = {"theme": theme, "diagrams": [{"id": item["id"], "source": item["mermaid"]} for item in spec["diagrams"]]}
    try:
        result = subprocess.run([binary, str(RESOURCES / "pele-render.mjs"), "--runtime", str(repo / RUNTIME)],
                                input=encoded(payload), capture_output=True, timeout=90)
        rendered = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise TeamError(f"Pele rendering failed: {exc}") from exc
    if not isinstance(rendered, dict) or result.returncode or rendered.get("ok") is not True:
        raise TeamError("Pele could not render all diagrams: " + result.stdout.decode("utf-8", errors="replace")[-2000:])
    diagrams = rendered.get("diagrams")
    if (not isinstance(diagrams, list) or any(not isinstance(item, dict) for item in diagrams)
            or [item.get("id") for item in diagrams] != [item["id"] for item in spec["diagrams"]]):
        raise TeamError("Pele diagram responses do not match the specification")
    for diagram in diagrams:
        if diagram.get("status") != "rendered":
            raise TeamError("Pele returned a failed diagram")
        diagram["svg"] = svg_text(diagram.get("svg"))
    return info, diagrams


def html_document(spec, diagrams, theme):
    background, foreground, panel = ("#11151c", "#e9eef4", "#1b2430") if theme == "dark" else ("#f6f7f9", "#17212f", "#ffffff")
    parts = ["<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">",
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             '<meta http-equiv="Content-Security-Policy" content="default-src &#39;none&#39;; style-src &#39;unsafe-inline&#39;; img-src &#39;none&#39;; base-uri &#39;none&#39;; form-action &#39;none&#39;">',
             "<title>" + escape(spec["name"]) + "</title>",
             f"<style>body{{margin:0;background:{background};color:{foreground};font-family:system-ui,sans-serif;line-height:1.55}}main{{max-width:1200px;margin:auto;padding:28px clamp(16px,4vw,50px)}}section{{background:{panel};padding:24px;margin:24px 0;border-radius:10px}}h1,h2,h3{{line-height:1.25}}.diagram{{overflow:auto}}.diagram svg{{max-width:100%;height:auto}}p{{white-space:pre-wrap}}code{{overflow-wrap:anywhere}}.status{{text-transform:capitalize}}li{{margin:8px 0}}</style></head><body><main>",
             "<h1>" + escape(spec["name"]) + "</h1><p class=\"status\">" + escape(spec["status"]) + "</p><p>" + escape(spec["summary"]) + "</p>"]
    for source, rendered in zip(spec["diagrams"], diagrams):
        parts.extend(["<section><h2>" + escape(source["title"]) + "</h2>",
                      "<p>" + escape(source.get("description", "")) + "</p><div class=\"diagram\">" + rendered["svg"] + "</div></section>"])
    if spec["decisions"]:
        parts.append("<section><h2>Decisions</h2>")
        for item in spec["decisions"]:
            parts.extend(["<h3>" + escape(item["title"]) + "</h3><p class=\"status\">" + escape(item["status"]) + "</p>",
                          "<p>" + escape(item["decision"]) + "</p><p>" + escape(item["rationale"]) + "</p>"])
            if item.get("alternatives"):
                parts.append("<ul>" + "".join("<li>" + escape(value) + "</li>" for value in item["alternatives"]) + "</ul>")
        parts.append("</section>")
    if spec["source_paths"]:
        parts.append("<section><h2>Source references</h2><ul>" + "".join("<li><code>" + escape(name) + "</code></li>" for name in spec["source_paths"]) + "</ul></section>")
    parts.append("<p>Rendered locally with Pele " + PELE_VERSION + ". Source fingerprints detect file changes. Semantic architecture validation requires review.</p></main></body></html>\n")
    return "\n".join(parts).encode("utf-8")


def overview(spec):
    parts = ["# " + escape(spec["name"]), "", escape(spec["status"]), "", escape(spec["summary"]), ""]
    for diagram in spec["diagrams"]:
        runs = re.findall(r"`+", diagram["mermaid"])
        fence = "`" * max(3, max((len(run) + 1 for run in runs), default=3))
        parts.extend(["## " + escape(diagram["title"]), "", escape(diagram.get("description", "")), "",
                      fence + "mermaid", diagram["mermaid"], fence, ""])
    for decision in spec["decisions"]:
        parts.extend(["## " + escape(decision["title"]), "", escape(decision["status"]), "", escape(decision["decision"]), "", escape(decision["rationale"]), ""])
        parts.extend("- " + escape(value) for value in decision.get("alternatives", []))
        parts.append("")
    if spec["source_paths"]:
        parts.extend(["## Source references", "", *["- " + escape(name) for name in spec["source_paths"]], ""])
    return "\n".join(parts).encode("utf-8")


def manifest_data(repo, output, *, with_raw=False):
    path = path_in_repo(repo, output / "manifest.json")
    if not path.exists():
        return (None, None) if with_raw else None
    value, raw = read_json(path)
    if (not isinstance(value, dict) or value.get("version") != 1 or not isinstance(value.get("files"), dict)
            or set(value["files"]) != OUTPUT_FILES or not isinstance(value.get("sources"), dict)
            or not isinstance(value.get("spec"), dict) or not isinstance(value.get("renderer"), dict)):
        raise TeamError("Invalid generated architecture manifest")
    for name, fingerprint in value["files"].items():
        if not isinstance(fingerprint, str) or not re.fullmatch(r"[a-f0-9]{64}", fingerprint):
            raise TeamError(f"Invalid generated architecture receipt: {name}")
    files = value["sources"].get("files")
    if (not isinstance(files, dict) or any(not isinstance(name, str) or not isinstance(fingerprint, str)
            or not re.fullmatch(r"[a-f0-9]{64}", fingerprint) for name, fingerprint in files.items())):
        raise TeamError("Invalid generated architecture source receipts")
    return (value, raw) if with_raw else value


def preserved_outputs(repo, output, manifest):
    originals = {}
    for name in OUTPUT_FILES:
        path = path_in_repo(repo, output / name)
        raw = path.read_bytes() if path.is_file() else None
        if manifest is None:
            if path.exists():
                raise TeamError(f"Preserved existing architecture output: {path}")
        elif raw is None or digest(raw) != manifest["files"][name]:
            raise TeamError(f"Generated architecture output was edited or removed: {path}")
        originals[name] = raw
    return originals


def write_output(repo, output, contents, originals):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".architecture-", dir=output.parent) as temporary:
        staging = Path(temporary)
        for name, value in contents.items():
            (staging / name).write_bytes(value)
        completed = []
        try:
            for name in contents:
                target = path_in_repo(repo, output / name)
                current = target.read_bytes() if target.exists() else None
                if current != originals[name]:
                    raise TeamError(f"Architecture output changed during rendering: {target}")
                (staging / name).replace(target)
                completed.append(name)
        except BaseException:
            for name in reversed(completed):
                target = path_in_repo(repo, output / name)
                if target.read_bytes() != contents[name]:
                    continue
                if originals[name] is None:
                    target.unlink()
                else:
                    (staging / name).write_bytes(originals[name])
                    (staging / name).replace(target)
            raise


def render(repo, spec_path, output, theme):
    if spec_path == output or spec_path.is_relative_to(output):
        raise TeamError("Keep the architecture specification outside its generated output directory")
    previous, manifest_raw = manifest_data(repo, output, with_raw=True)
    originals = preserved_outputs(repo, output, previous)
    originals["manifest.json"] = manifest_raw
    spec, raw = load_spec(repo, spec_path)
    exclusions = [output, spec_path, repo / RUNTIME]
    sources = source_files(repo, spec, exclusions)
    renderer, diagrams = render_diagrams(repo, spec, theme)
    if spec_path.read_bytes() != raw or source_files(repo, spec, exclusions) != sources:
        raise TeamError("Architecture sources changed while rendering. Retry with a stable revision.")
    contents = {"index.html": html_document(spec, diagrams, theme), "overview.md": overview(spec)}
    manifest = {"version": 1, "spec": {"path": spec_path.relative_to(repo).as_posix(), "sha256": digest(raw)},
                "sources": {"paths": spec["source_paths"], "files": sources,
                            "excluded": [path.relative_to(repo).as_posix() for path in exclusions], "cache_parts": sorted(CACHES),
                            "policy": "Git tracked and nonignored files under source_paths, excluding generated output, spec and caches"},
                "renderer": renderer, "theme": theme, "files": {name: digest(value) for name, value in contents.items()},
                "validation": "Source drift detection. Semantic architecture validation requires review."}
    contents["manifest.json"] = encoded(manifest)
    preserved_outputs(repo, output, previous)
    write_output(repo, output, contents, originals)
    return {"status": "rendered", "spec": str(spec_path), "html": str(output / "index.html"),
            "overview": str(output / "overview.md"), "manifest": str(output / "manifest.json"),
            "diagrams": len(diagrams), "source_files": len(sources), "renderer": renderer}


def check(repo, spec_path, output):
    manifest = manifest_data(repo, output)
    if manifest is None:
        raise TeamError("Render the architecture before checking its source references")
    spec, raw = load_spec(repo, spec_path)
    current = source_files(repo, spec, [output, spec_path, repo / RUNTIME])
    previous = manifest["sources"].get("files", {})
    changed = sorted(name for name in current.keys() | previous.keys() if current.get(name) != previous.get(name))
    drift = []
    if manifest["spec"] != {"path": spec_path.relative_to(repo).as_posix(), "sha256": digest(raw)}:
        drift.append("Architecture specification changed")
    if changed:
        drift.append("Referenced source files changed")
    for name, expected in manifest["files"].items():
        path = path_in_repo(repo, output / name)
        if not path.is_file() or digest(path.read_bytes()) != expected:
            drift.append(f"Generated output changed: {name}")
    try:
        if runtime_info(repo) != manifest["renderer"]:
            drift.append("Pele renderer or adapter changed")
    except TeamError as exc:
        drift.append(str(exc))
    return {"ok": not drift, "status": "current" if not drift else "drift", "changes": drift,
            "changed_sources": changed, "manifest": str(output / "manifest.json"),
            "validation": "File fingerprints only. Semantic architecture validation requires review."}


def command(args, repo):
    repo = Path(repo).resolve()
    with locked(repo):
        if args.architecture_command == "setup":
            result = setup(repo)
        else:
            spec = path_in_repo(repo, args.spec)
            if args.architecture_command == "init":
                result = init(repo, spec)
            else:
                output = path_in_repo(repo, args.output)
                if args.architecture_command == "render":
                    result = render(repo, spec, output, args.theme)
                else:
                    result = check(repo, spec, output)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get("ok") is False else 0
