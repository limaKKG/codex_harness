from copy import deepcopy
from pathlib import Path
import os
import re
import shutil
import tomllib

from . import TeamError

RESOURCES = Path(__file__).resolve().parent / "resources"
INSTALL_DIR = ".codex-team"
MODEL_PROFILES = ("split", "adaptive")
MAX_PARALLEL = 100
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


def load_settings(repo, overrides=None, *, project=None):
    settings = tomllib.loads((RESOURCES / "defaults.toml").read_text(encoding="utf-8"))
    model_profiles = settings.pop("model_profiles")
    config = repo / INSTALL_DIR / "team.toml"
    if project is None:
        project = {}
        if config.is_file():
            try:
                project = tomllib.loads(config.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise TeamError(f"Could not read {config}: {exc}") from exc
    profile = project.get("model_profile")
    if "model_profile" in project:
        if profile not in MODEL_PROFILES:
            raise TeamError('model_profile must be "split" or "adaptive" when set')
        merge(settings["models"], model_profiles[profile])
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
    if run["parallel"] > MAX_PARALLEL:
        raise TeamError(f"run.parallel must be at most {MAX_PARALLEL}")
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
    models = settings["models"]
    if not isinstance(models, dict):
        raise TeamError("Project configuration [models] must be a table")
    tiers = ("fast", "standard", "code", "deep")
    if profile != "adaptive":
        for key in model_profiles["adaptive"].keys() - tiers:
            models.pop(key, None)
    for key in dict.fromkeys((*tiers, *models) if profile else tiers):
        spec = models.get(key, {})
        if not isinstance(spec, dict) or not isinstance(spec.get("candidates"), list) or not spec["candidates"]:
            raise TeamError(f"models.{key}.candidates must contain model IDs")
        if any(not isinstance(model, str) or not model for model in spec["candidates"]):
            raise TeamError(f"models.{key}.candidates must contain model IDs")
        effort = spec.get("effort")
        if not isinstance(effort, str):
            raise TeamError(f"models.{key}.effort must be a reasoning effort")
        if profile:
            model = spec["candidates"][0]
            if model == "@default" or not model.strip() or "\x00" in model:
                raise TeamError(f'models.{key}.candidates must pin a concrete first model with model_profile = "{profile}"')
            if not effort.strip() or "\x00" in effort:
                raise TeamError(f"models.{key}.effort must be a nonempty reasoning effort")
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
    profile = settings.get("model_profile")
    routes = {}
    for tier, rule in settings["models"].items():
        if profile:
            model = rule["candidates"][0]
            chosen = available.get(model)
            if not chosen:
                raise TeamError(f"{profile.capitalize()} model profile pins {tier} to {model}, which is unavailable in this Codex catalog. "
                                f"Set models.{tier}.candidates to an accessible model first.")
        else:
            chosen = next(
                (model for candidate in rule["candidates"]
                 if (model := default if candidate == "@default" else available.get(candidate))),
                None,
            )
            if not chosen:
                raise TeamError(f"No accessible model matches the {tier!r} tier. Run 'team doctor' and update model candidates.")
        efforts = {item["reasoningEffort"] for item in chosen.get("supportedReasoningEfforts", [])}
        effort = rule["effort"]
        if profile and effort not in efforts:
            raise TeamError(f"{profile.capitalize()} model profile pins {tier} to {chosen['model']} with unsupported effort {effort!r}. "
                            f"Set models.{tier}.effort to a supported effort.")
        routes[tier] = {
            "model": chosen["model"],
            "effort": effort if effort in efforts else chosen.get("defaultReasoningEffort"),
        }
    return routes
