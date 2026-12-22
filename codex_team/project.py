from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import tempfile
from urllib.parse import urlparse

from . import TeamError
from .guide import REFERENCES, guide_metadata, root_guide
from .settings import INSTALL_DIR, load_settings
from .state import State, encode, state_root

CONTEXT_FILE = "project-context.json"


def project_context(repo):
    guide = root_guide(repo)
    names = list(dict.fromkeys([
        *(item for item in REFERENCES), "AGENTS.md", "AGENTS.override.md", "CLAUDE.md",
        ".claude/CLAUDE.md", ".codex-team/team.toml", ".codex-team/feature-map.md",
        "pnpm-lock.yaml", "yarn.lock", "uv.lock", "requirements.txt", "Justfile",
    ]))
    files = {}
    for name in names:
        path = repo / name
        if path.is_file() and not path.is_symlink() and path.stat().st_size <= 2_000_000:
            files[name] = sha256(path.read_bytes()).hexdigest()
    candidates = []
    package = repo / "package.json"
    if "package.json" in files:
        try:
            scripts = json.loads(package.read_text(encoding="utf-8")).get("scripts", {})
        except (ValueError, AttributeError) as exc:
            raise TeamError(f"Could not read package scripts: {exc}") from exc
        manager = "pnpm" if (repo / "pnpm-lock.yaml").exists() else "yarn" if (repo / "yarn.lock").exists() else "npm"
        if isinstance(scripts, dict):
            for name in ("lint", "typecheck", "check", "test", "build"):
                if isinstance(scripts.get(name), str):
                    candidates.append({"argv": [manager, "run", name], "source": f"package.json scripts.{name}"})
    if "go.mod" in files:
        candidates.append({"argv": ["go", "test", "./..."], "source": "go.mod"})
    if "Cargo.toml" in files:
        candidates.append({"argv": ["cargo", "test"], "source": "Cargo.toml"})
    if (repo / "tests").is_dir() and (repo / "team").is_file() and (repo / "codex_team").is_dir():
        candidates.append({"argv": ["python3", "-m", "unittest", "discover", "-s", "tests", "-v"],
                           "source": "Codex Team repository structure"})
    previous = repo / INSTALL_DIR / CONTEXT_FILE
    old = {}
    if previous.is_file():
        try:
            old = json.loads(previous.read_text(encoding="utf-8"))
        except ValueError:
            old = {}
    before = old.get("files", {}) if isinstance(old, dict) else {}
    settings = load_settings(repo)
    return {
        "repository": str(repo), "guide": guide_metadata(guide), "files": files,
        "configured_checks": settings["run"]["checks"], "candidate_checks": candidates,
        "candidate_checks_executed": False,
        "changed_since_refresh": sorted(name for name in set(files) | set(before) if files.get(name) != before.get(name))
        if before else [],
        "refreshed_at": old.get("refreshed_at") if isinstance(old, dict) else None,
        "model_profile": settings["model_profile"], "native_models": settings.get("native", {}),
        "parallel": settings["run"]["parallel"], "auto_parallel": settings["run"].get("auto_parallel", False),
        "feature_map": ".codex-team/feature-map.md" if ".codex-team/feature-map.md" in files else None,
        "architecture_model": "docs/architecture/architecture.json"
        if "docs/architecture/architecture.json" in files else None,
        "next": "Read project references and verify candidate commands before configuring checks. Maintain a feature map for runtime journeys and review architecture source drift after service changes.",
    }


def refresh_context(repo):
    result = project_context(repo)
    target = repo / INSTALL_DIR / CONTEXT_FILE
    if target.is_symlink() or target.parent.is_symlink():
        raise TeamError(f"Context path is a symlink: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    result["refreshed_at"] = datetime.now(timezone.utc).isoformat()
    result["changed_since_refresh"] = []
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
        path = Path(temporary.name)
        temporary.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    try:
        os.replace(path, target)
    finally:
        path.unlink(missing_ok=True)
    return result


def guide_health(repo):
    guide = root_guide(repo)
    problems = []
    if not guide:
        problems.append("No nonempty root AGENTS.md or AGENTS.override.md")
    else:
        for target in re.findall(r"\[[^\]]+\]\(<?([^\s)>]+)>?\)", guide["text"]):
            if urlparse(target).scheme or target.startswith("#"):
                continue
            relative = target.split("#", 1)[0]
            if relative and not (repo / relative).exists():
                problems.append(f"Missing guide link: {relative}")
    context = project_context(repo)
    return {"guide": guide_metadata(guide), "problems": problems,
            "changed_context_sources": context["changed_since_refresh"],
            "freshness": "Source fingerprints detect changes; semantic guidance still needs review.",
            "ok": not problems}


def source_packet(value):
    if not isinstance(value, dict):
        raise TeamError("A source packet must be an object")
    question = value.get("question")
    queries = value.get("queries", [])
    sources = value.get("sources")
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 4000:
        raise TeamError("Provide a research question of 1 to 4000 characters")
    if not isinstance(queries, list) or len(queries) > 40 or any(not isinstance(q, str) or not 1 <= len(q) <= 2000 for q in queries):
        raise TeamError("Provide up to 40 bounded query strings")
    if not isinstance(sources, list) or not 1 <= len(sources) <= 100:
        raise TeamError("Provide 1 to 100 sources")
    records = []
    for source in sources:
        if not isinstance(source, dict):
            raise TeamError("Every source must be an object")
        record = {}
        for field in ("url", "title", "claim", "kind", "access", "published", "version", "limitations"):
            entry = source.get(field, "")
            if not isinstance(entry, str) or len(entry) > 8000 or "\x00" in entry:
                raise TeamError(f"Invalid source field: {field}")
            record[field] = entry.strip()
        try:
            address = urlparse(record["url"])
            valid = address.scheme in {"https", "http"} and bool(address.hostname) and not address.username and not address.password
        except ValueError:
            valid = False
        if not valid or not record["title"] or not record["claim"]:
            raise TeamError("Sources require an HTTP(S) URL without credentials, title and claim")
        if record["kind"] not in {"primary", "paper", "practitioner", "secondary"}:
            raise TeamError("Source kind must be primary, paper, practitioner or secondary")
        if record["access"] not in {"read", "snippet", "unavailable"}:
            raise TeamError("Source access must be read, snippet or unavailable")
        if record["access"] != "read" and not record["limitations"]:
            raise TeamError("Snippet and unavailable sources require limitations")
        records.append(record)
    packet = {"question": question.strip(), "queries": queries, "sources": records}
    packet["digest"] = sha256(encode(packet).encode("utf-8")).hexdigest()
    packet["recorded_at"] = datetime.now(timezone.utc).isoformat()
    packet["provenance"] = "agent-reported; controller did not fetch these URLs"
    return packet


def add_sources(repo, run_id, value, actor):
    packet = source_packet(value)
    if not isinstance(actor, str) or not 1 <= len(actor.strip()) <= 200:
        raise TeamError("Provide a bounded source author")
    packet["actor"] = actor.strip()
    with State(state_root(repo), run_id) as state, state.lock():
        packets = state.get("source_packets", [])
        if not any(item["digest"] == packet["digest"] for item in packets):
            packets.append(packet)
            state.set("source_packets", packets)
            state.event("research_sources", actor, digest=packet["digest"], count=len(packet["sources"]))
    return packet
