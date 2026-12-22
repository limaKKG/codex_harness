from copy import deepcopy
from pathlib import Path
import os
import re
import shutil
import tomllib

from . import TeamError

RESOURCES = Path(__file__).resolve().parent / "resources"
INSTALL_DIR = ".codex-team"
MODEL_PROFILES = ("split", "adaptive", "auto")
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


def parallel_options(parser):
    parser.add_argument("--parallel", type=lambda value: value if value == "auto" else int(value),
                        help=f"Concurrent workers (1–{MAX_PARALLEL}) or auto for task-aware scheduling (default)")
    parser.add_argument("--max-parallel", type=int, help="Ceiling for automatic scheduling")


def apply_limits(run, overrides):
    overrides = dict(overrides)
    maximum = overrides.pop("max_parallel", None)
    parallel = overrides.pop("parallel", None)
    if maximum is not None and parallel not in (None, "auto"):
        raise TeamError("Use --max-parallel with automatic parallelism or set a fixed --parallel")
    if parallel == "auto" or maximum is not None:
        run["auto_parallel"] = True
        if maximum is not None:
            run["parallel"] = maximum
    elif parallel is not None:
        run["auto_parallel"] = False
        run["parallel"] = parallel
    if type(run.get("parallel")) is not int or not 1 <= run["parallel"] <= MAX_PARALLEL:
        raise TeamError(f"run.parallel must be between 1 and {MAX_PARALLEL}")
    run.update(overrides)


def project_settings(repo):
    config = repo / INSTALL_DIR / "team.toml"
    if not config.is_file():
        return {}
    try:
        return tomllib.loads(config.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise TeamError(f"Could not read {config}: {exc}") from exc


def load_settings(repo, overrides=None, *, project=None, model_profile=None, catalog=False):
    settings = tomllib.loads((RESOURCES / "defaults.toml").read_text(encoding="utf-8"))
    model_profiles = settings.pop("model_profiles")
    if project is None:
        project = project_settings(repo)
    implicit_profile = model_profile is None and "model_profile" not in project
    if catalog:
        model_profile = "auto"
    if model_profile is not None:
        project = {**project, "model_profile": model_profile}
    profile = project.get("model_profile", settings["model_profile"])
    if profile not in MODEL_PROFILES:
        raise TeamError('model_profile must be "split", "adaptive" or "auto" when set')
    if profile == "auto":
        from .catalog import TIERS

        settings["models"] = {tier: {"candidates": ["@auto"], "effort": effort}
                              for tier, (effort, _) in TIERS.items()}
    else:
        settings["models"] = deepcopy(model_profiles[profile])
    project_run = project.get("run", {})
    if not isinstance(project_run, dict):
        raise TeamError("Project configuration [run] must be a table")
    mode = (overrides or {}).get("quality", project_run.get("quality", "standard"))
    if mode not in ("standard", "max"):
        raise TeamError("run.quality must be standard or max")
    if mode == "max":
        merge(settings["run"], settings["quality"]["max"])
    default_parallel = settings["run"].pop("max_parallel")
    merge(settings, project)
    run = settings["run"]
    if "auto_parallel" in project_run:
        raise TeamError('Set run.parallel = "auto" to enable automatic scheduling')
    run["auto_parallel"] = run["parallel"] == "auto"
    if run["auto_parallel"]:
        run["parallel"] = run.pop("max_parallel", default_parallel)
    elif "max_parallel" in run:
        raise TeamError('run.max_parallel needs run.parallel = "auto" or an omitted run.parallel')
    apply_limits(run, overrides or {})
    for key in ("parallel", "max_tasks", "max_turns", "max_tokens", "turn_timeout", "check_timeout"):
        if type(run.get(key)) is not int or run[key] < 1:
            raise TeamError(f"run.{key} must be a positive integer")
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
    if profile == "split":
        for key in model_profiles["adaptive"].keys() - model_profiles["split"].keys():
            models.pop(key, None)
    for key in models:
        spec = models.get(key, {})
        if not isinstance(spec, dict) or not isinstance(spec.get("candidates"), list) or not spec["candidates"]:
            raise TeamError(f"models.{key}.candidates must contain model IDs")
        if any(not isinstance(model, str) or not model for model in spec["candidates"]):
            raise TeamError(f"models.{key}.candidates must contain model IDs")
        effort = spec.get("effort")
        if not isinstance(effort, str):
            raise TeamError(f"models.{key}.effort must be a reasoning effort")
        if profile != "auto":
            model = spec["candidates"][0]
            if model.startswith("@") or not model.strip() or "\x00" in model:
                raise TeamError(f'models.{key}.candidates must pin a concrete first model with model_profile = "{profile}"')
            if not effort.strip() or "\x00" in effort:
                raise TeamError(f"models.{key}.effort must be a nonempty reasoning effort")
    native = settings.get("native", {})
    if not isinstance(native, dict) or not isinstance(native.get("codex", {}), dict):
        raise TeamError("native and native.codex must be tables")
    codex = native.get("codex", {})
    settings["codex_role_pins"] = {}
    if implicit_profile:
        for original, target in (("deep", "review"), ("standard", "visual")):
            if original in codex and target not in codex:
                codex[target] = deepcopy(codex[original])
        standard = codex.get("standard")
        if isinstance(standard, dict) and standard.keys() & {"model", "effort"}:
            settings["codex_role_pins"]["team_researcher"] = "standard"
    for key, values in codex.items():
        if isinstance(values, dict) and "model" in values:
            model = values["model"]
            if not isinstance(model, str) or not model.strip() or model.startswith("@") or "\x00" in model:
                raise TeamError(f"native.codex.{key}.model must be a concrete model ID")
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


def codex_binary(explicit=None, *, required=True):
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
        if not required:
            return None
        raise TeamError("Install Codex CLI or set CODEX_TEAM_CODEX to a compatible executable")
    return str(Path(path).resolve())


def model_routes(settings, catalog):
    if settings.get("model_profile") == "auto":
        from .catalog import auto_routes

        return {tier: {"model": route["model"], "effort": route["effort"]}
                for tier, route in auto_routes(settings, catalog).items()}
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
