from copy import deepcopy
from pathlib import Path
import os
import re
import shutil
import tomllib

from . import TeamError

RESOURCES = Path(__file__).resolve().parent / "resources"
INSTALL_DIR = ".codex-team"
ROSTER = tomllib.loads((RESOURCES / "roster.toml").read_text(encoding="utf-8"))
STREAMS = ROSTER["streams"]
ROLES = ROSTER["roles"]
SLUG = re.compile(r"[a-z][a-z0-9_-]{0,39}\Z")


def merge(base, overlay):
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merge(base[key], value)
        else:
            base[key] = deepcopy(value)
    return base


def load_settings(repo, overrides=None):
    settings = tomllib.loads((RESOURCES / "defaults.toml").read_text(encoding="utf-8"))
    config = repo / INSTALL_DIR / "team.toml"
    project = {}
    if config.is_file():
        try:
            project = tomllib.loads(config.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise TeamError(f"Could not read {config}: {exc}") from exc
    project_run = project.get("run", {})
    if not isinstance(project_run, dict):
        raise TeamError("Project configuration [run] must be a table")
    mode = (overrides or {}).get("quality", project_run.get("quality", "standard"))
    if mode not in ("standard", "max"):
        raise TeamError("run.quality must be standard or max")
    if mode == "max":
        merge(settings["run"], settings["quality"]["max"])
    merge(settings, project)
    if overrides:
        merge(settings["run"], overrides)
    run = settings["run"]
    for key in ("parallel", "max_tasks", "max_turns", "max_tokens", "turn_timeout", "check_timeout"):
        if type(run.get(key)) is not int or run[key] < 1:
            raise TeamError(f"run.{key} must be a positive integer")
    if run["parallel"] > 16:
        raise TeamError("run.parallel must be at most 16")
    if type(run.get("max_revisions")) is not int or run["max_revisions"] < 0:
        raise TeamError("run.max_revisions must be a nonnegative integer")
    for key in ("web_search", "shell_network", "trace_content"):
        if type(run.get(key)) is not bool:
            raise TeamError(f"run.{key} must be true or false")
    for key in ("checks", "release"):
        commands = run.get(key)
        if not isinstance(commands, list) or any(
            not isinstance(command, list) or not command
            or any(not isinstance(arg, str) or not arg or "\x00" in arg for arg in command)
            for command in commands
        ):
            raise TeamError(f"run.{key} must contain argument lists, such as [[\"python3\", \"-m\", \"unittest\"]]")
    for key in ("fast", "standard", "code", "deep"):
        spec = settings["models"].get(key, {})
        if not isinstance(spec, dict) or not isinstance(spec.get("candidates"), list) or not spec["candidates"]:
            raise TeamError(f"models.{key}.candidates must contain model IDs")
        if any(not isinstance(model, str) or not model for model in spec["candidates"]):
            raise TeamError(f"models.{key}.candidates must contain model IDs")
        if not isinstance(spec.get("effort"), str):
            raise TeamError(f"models.{key}.effort must be a reasoning effort")
    return settings


def allowed_streams(settings, profile, selected):
    if profile == "auto":
        names = list(STREAMS)
    else:
        entry = settings["profiles"].get(profile)
        if not isinstance(entry, dict) or not isinstance(entry.get("streams"), list):
            raise TeamError(f"Unknown profile: {profile}")
        names = entry["streams"]
    unknown = [name for name in names + selected if not isinstance(name, str) or name not in STREAMS]
    if unknown:
        raise TeamError(f"Unknown stream: {unknown[0]}")
    if selected:
        excluded = set(selected) - set(names)
        if excluded:
            raise TeamError(f"Streams outside profile {profile}: {', '.join(sorted(excluded))}")
        names = selected
    if not names:
        raise TeamError(f"Profile {profile} has no streams")
    return list(dict.fromkeys(names))


def codex_binary(explicit=None):
    override = explicit or os.environ.get("CODEX_TEAM_CODEX")
    if override:
        path = shutil.which(override)
        if path is None:
            raise TeamError(f"Codex executable unavailable: {override}")
        return str(Path(path).resolve())
    # The desktop binary can expose a newer model catalog than a PATH install.
    desktop = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex")
    path = desktop if os.access(desktop, os.X_OK) else shutil.which("codex")
    if not path:
        raise TeamError("Install Codex CLI or set CODEX_TEAM_CODEX to a compatible executable")
    return str(Path(path).resolve())


def model_routes(settings, catalog):
    available = {entry["model"]: entry for entry in catalog if entry.get("model")}
    default = next((entry for entry in available.values() if entry.get("isDefault")), None)
    routes = {}
    for tier, rule in settings["models"].items():
        chosen = next(
            (model for candidate in rule["candidates"]
             if (model := default if candidate == "@default" else available.get(candidate))),
            None,
        )
        if not chosen:
            raise TeamError(f"No accessible model matches the {tier!r} tier. Run 'team doctor' and update model candidates.")
        efforts = {item["reasoningEffort"] for item in chosen.get("supportedReasoningEfforts", [])}
        routes[tier] = {
            "model": chosen["model"],
            "effort": rule["effort"] if rule["effort"] in efforts else chosen.get("defaultReasoningEffort"),
        }
    return routes
