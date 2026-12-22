import re

from . import TeamError


TIERS = {
    "fast": ("low", ("luna", "sol", "terra", "astra")),
    "standard": ("medium", ("sol", "terra", "luna", "astra")),
    "code": ("medium", ("terra", "sol", "astra", "luna")),
    "hard_code": ("high", ("sol", "astra", "terra", "luna")),
    "visual": ("medium", ("terra", "sol", "astra", "luna")),
    "review": ("high", ("astra", "sol", "terra", "luna")),
    "deep": ("xhigh", ("astra", "sol", "terra", "luna")),
    "frontier": ("max", ("astra", "sol", "terra", "luna")),
}
DEEP_TIERS = {"review", "deep", "frontier"}
EFFORTS = ("minimal", "low", "medium", "high", "xhigh", "max", "ultra")
MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}\Z")
CODEX_FAMILY = re.compile(r"gpt-(\d+(?:\.\d+)*)-(astra|sol|terra|luna)(?:-|$)")
AGY_EFFORT = re.compile(rf"-({'|'.join(EFFORTS)})$")


def _name(value):
    return isinstance(value, str) and bool(value) and not re.search(r"[\s\x00]", value)


def _model_id(value):
    return isinstance(value, str) and MODEL_ID.fullmatch(value) is not None


def _table(parent, key, path):
    value = parent.get(key, {})
    if not isinstance(value, dict):
        raise TeamError(f"{path} must be a table")
    return value


def _version(number):
    return tuple(int(part) for part in number.split(".")) if number else ()


def _entries(catalog, provider):
    if not isinstance(catalog, list):
        raise TeamError(f"{provider} model catalog must be a list")
    entries = {}
    for entry in catalog:
        if not isinstance(entry, dict) or not _model_id(entry.get("model")):
            raise TeamError(f"{provider} model catalog contains an invalid model entry")
        model = entry["model"]
        if any(field in entry and type(entry[field]) is not bool for field in ("hidden", "isHidden", "isDefault")):
            raise TeamError(f"{provider} model {model!r} has invalid visibility or default metadata")
        if entry.get("hidden") is True or entry.get("isHidden") is True:
            continue
        if provider == "antigravity" and "orchestrator" in (
            model + " " + str(entry.get("displayName", ""))
        ).casefold():
            continue
        if model in entries:
            raise TeamError(f"{provider} model catalog repeats {model!r}")
        entries[model] = entry
    if not entries:
        raise TeamError(f"{provider} model catalog has no available worker models")
    return entries


def _codex_efforts(entry):
    supported = entry.get("supportedReasoningEfforts", [])
    default = entry.get("defaultReasoningEffort")
    if not isinstance(supported, list) or any(
        not isinstance(item, dict) or not _name(item.get("reasoningEffort")) for item in supported
    ) or (default is not None and not _name(default)):
        raise TeamError(f"Codex model {entry['model']!r} has invalid reasoning effort metadata")
    efforts = {item["reasoningEffort"] for item in supported}
    if efforts:
        return efforts, default if default in efforts else supported[0]["reasoningEffort"]
    return {default} if default is not None else set(), default


def _codex_visual(entry):
    modalities = entry.get("inputModalities")
    if modalities is None:
        return True
    if not isinstance(modalities, list) or any(not _name(modality) for modality in modalities):
        raise TeamError(f"Codex model {entry['model']!r} has invalid input modality metadata")
    return "image" in modalities


def _agy_effort(model):
    match = AGY_EFFORT.search(model.casefold())
    return match[1] if match else None


def _codex_rank(entry, tier, effort):
    match = CODEX_FAMILY.match(entry["model"].casefold())
    families = TIERS[tier][1]
    efforts, _ = _codex_efforts(entry)
    family = len(families) - families.index(match[2]) if match else 0
    priority = len(families) if tier == "code" and match and match[2] in {"sol", "terra"} else family
    return (priority, effort in efforts, _version(match[1]) if match else (), family, entry.get("isDefault") is True)


def _effort_rank(actual, preferred):
    if actual == preferred:
        return (3, 0)
    if actual not in EFFORTS or preferred not in EFFORTS:
        return (0, 0)
    difference = EFFORTS.index(actual) - EFFORTS.index(preferred)
    return (2, difference) if difference < 0 else (1, -difference)


def _agy_rank(entry, tier, effort):
    model = entry["model"].casefold()
    version = re.search(r"(?:^|-)(\d+(?:\.\d+)*)(?:-|$)", model)
    harmony = "harmony" in (model + " " + str(entry.get("displayName", ""))).casefold()
    return (tier in DEEP_TIERS and harmony, _effort_rank(_agy_effort(model), effort),
            _version(version[1]) if version else (), entry.get("isDefault") is True)


def _candidate(entries, candidate, provider, tier, effort, strict):
    if candidate == "@default":
        return next((entry for entry in entries.values() if entry.get("isDefault") is True), None)
    if candidate == "@auto":
        choices = entries.values()
        if provider == "codex":
            if strict:
                choices = [entry for entry in choices if effort in _codex_efforts(entry)[0]]
            return max(choices, key=lambda entry: _codex_rank(entry, tier, effort), default=None)
        if strict:
            choices = [entry for entry in choices if _agy_effort(entry["model"]) == effort]
        return max(choices, key=lambda entry: _agy_rank(entry, tier, effort), default=None)
    return entries.get(candidate)


def auto_routes(settings, catalog, provider="codex", *, native=False):
    if provider not in ("codex", "antigravity"):
        raise TeamError(f"Automatic model routing does not support provider {provider!r}")
    if not isinstance(settings, dict):
        raise TeamError("Model settings must be a table")
    entries = _entries(catalog, provider)
    models = _table(settings, "models", "models") if provider == "codex" else {}
    overrides = _table(_table(settings, "native", "native"), provider, f"native.{provider}") if native else {}
    routes = {}
    for tier, (default_effort, _) in TIERS.items():
        path = f"models.{tier}"
        override_path = f"native.{provider}.{tier}"
        rule = _table(models, tier, path)
        override = _table(overrides, tier, override_path)
        candidates = rule.get("candidates", ["@auto"])
        if not isinstance(candidates, list) or not candidates or any(
            model not in ("@auto", "@default") and not _model_id(model) for model in candidates
        ):
            raise TeamError(f"{path}.candidates must contain model IDs, @auto, or @default")
        strict = "effort" in override
        effort = override.get("effort", rule.get("effort", default_effort))
        if not _name(effort):
            raise TeamError(f"{override_path if strict else path}.effort must be a reasoning effort")
        if strict and provider == "antigravity" and effort not in EFFORTS:
            raise TeamError(f"{override_path}.effort must be one of {', '.join(EFFORTS)}")
        has_model_override = "model" in override
        if has_model_override:
            model = override["model"]
            if not _model_id(model):
                raise TeamError(f"{override_path}.model must be a concrete model ID")
            candidates = [model]
        choices = entries
        if provider == "codex" and tier == "visual":
            choices = {model: entry for model, entry in entries.items() if _codex_visual(entry)}
            if not choices:
                raise TeamError("Codex model catalog has no image-capable models for the visual tier")
        for candidate in candidates:
            entry = _candidate(choices, candidate, provider, tier, effort, strict)
            if entry is not None:
                break
        else:
            setting = override_path if has_model_override or strict else path
            raise TeamError(f"No available {provider} model for {setting} matching {', '.join(candidates)}"
                            + (f" with effort {effort!r}" if strict else ""))
        model = entry["model"]
        if provider == "codex":
            efforts, fallback = _codex_efforts(entry)
            if strict and effort not in efforts:
                raise TeamError(f"{override_path}.effort {effort!r} is unavailable on {model!r}")
            effort = effort if effort in efforts else fallback
        else:
            if strict and _agy_effort(model) != effort:
                raise TeamError(f"{override_path}.effort {effort!r} is unavailable on {model!r}")
            effort = None
        source = "native" if has_model_override or strict else {"@auto": "auto", "@default": "default"}.get(candidate, "project")
        routes[tier] = {"model": model, "effort": effort, "source": source}
    return routes


def validate_saved_routes(routes, catalog):
    if not isinstance(routes, dict) or routes.keys() != TIERS.keys():
        raise TeamError(f"Saved Codex routes must contain exactly these tiers: {', '.join(TIERS)}")
    entries = _entries(catalog, "codex")
    for tier, route in routes.items():
        if not isinstance(route, dict) or not _model_id(route.get("model")) or "effort" not in route:
            raise TeamError(f"Saved Codex route for {tier} has invalid model or effort metadata")
        model = route["model"]
        effort = route["effort"]
        entry = entries.get(model)
        if entry is None:
            raise TeamError(f"Saved Codex model {model!r} for {tier} is no longer available")
        if tier == "visual" and not _codex_visual(entry):
            raise TeamError(f"Saved Codex model {model!r} for visual no longer supports image input")
        efforts, _ = _codex_efforts(entry)
        if effort is not None and (not _name(effort) or effort not in efforts):
            raise TeamError(f"Saved Codex model {model!r} for {tier} does not support effort {effort!r}")
    return routes
