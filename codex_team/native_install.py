from copy import deepcopy
from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
import re
import stat
import tempfile
import tomllib

from . import TeamError
from .capabilities import skill_files
from .settings import INSTALL_DIR, RESOURCES, load_settings

BEGIN = "<!-- codex-team:native:begin -->"
END = "<!-- codex-team:native:end -->"
MANIFEST = f"{INSTALL_DIR}/native-manifest.json"
PROJECT_CONFIG = f"{INSTALL_DIR}/team.toml"
TIERS = {"fast", "standard", "code", "deep"}
ROLE_NAME = re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
HEADER = re.compile(r"^[ \t]*\[(?!\[).+\][ \t]*(?:#[^\r\n]*)?(?:\r?\n)?$")


def fingerprint(contents):
    return sha256(contents).hexdigest()


def checked_path(directory, name):
    relative = PurePosixPath(name)
    if (relative.is_absolute() or str(relative) != name or ".." in relative.parts
            or not relative.parts or "\\" in name or "\x00" in name):
        raise TeamError(f"Invalid native installation path: {name}")
    current = directory
    for index, part in enumerate(relative.parts):
        current = current / part
        if current.is_symlink():
            raise TeamError(f"Native installation path is a symlink: {current}")
        if current.exists() and index < len(relative.parts) - 1 and not current.is_dir():
            raise TeamError(f"Expected a native installation directory: {current}")
    if current.exists() and not current.is_file():
        raise TeamError(f"Expected a native installation file: {current}")
    return current


def read_file(directory, name):
    path = checked_path(directory, name)
    return path.read_bytes() if path.exists() else None


def parse_toml(raw, name):
    try:
        return tomllib.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise TeamError(f"Invalid native TOML configuration in {name}: {exc}") from exc


def table_at(data, parts):
    value = data
    for part in parts:
        if not isinstance(value, dict):
            return None
        value = value.get(part, {})
    return value if isinstance(value, dict) else None


def toml_value(value):
    return json.dumps(value, ensure_ascii=False)


def header_parts(line):
    if not HEADER.fullmatch(line):
        return None
    try:
        data = tomllib.loads(line)
    except ValueError:
        return None
    parts = []
    while data:
        if not isinstance(data, dict) or len(data) != 1:
            return None
        name, data = next(iter(data.items()))
        parts.append(name)
    return tuple(parts) if isinstance(data, dict) else None


def fill_table(text, parts, requested, warnings):
    parsed = parse_toml(text.encode("utf-8"), ".codex/config.toml")
    existing = table_at(parsed, parts)
    label = ".".join(parts)
    if existing is None:
        warnings.append(f"Preserved [{label}] because it is not a TOML table")
        return text
    missing = {key: value for key, value in requested.items() if key not in existing}
    if not missing:
        return text
    expected = deepcopy(parsed)
    target = expected
    for part in parts:
        target = target.setdefault(part, {})
    target.update(missing)
    newline = "\r\n" if "\r\n" in text else "\n"
    additions = newline.join(f"{key} = {toml_value(value)}" for key, value in missing.items()) + newline
    candidates = []
    offset = 0
    for line in text.splitlines(keepends=True):
        offset += len(line)
        if header_parts(line) == parts:
            separator = "" if line.endswith(("\n", "\r")) else newline
            candidates.append(text[:offset] + separator + additions + text[offset:])
    separator = "" if not text else newline if text.endswith(("\n", "\r")) else newline * 2
    header = "[" + ".".join(toml_value(part) for part in parts) + "]" + newline
    candidates.append(text + separator + header + additions)
    for candidate in candidates:
        try:
            if tomllib.loads(candidate) == expected:
                return candidate
        except ValueError:
            continue
    warnings.append(f"Preserved complex [{label}] syntax; add these missing keys manually: {', '.join(missing)}")
    return text


def fill_root(text, requested, name=".codex/config.toml"):
    parsed = parse_toml(text.encode("utf-8"), name)
    missing = {key: value for key, value in requested.items() if key not in parsed}
    if not missing:
        return text
    newline = "\r\n" if "\r\n" in text else "\n"
    additions = newline.join(f"{key} = {toml_value(value)}" for key, value in missing.items()) + newline
    updated = additions + text
    if tomllib.loads(updated) != {**parsed, **missing}:
        raise TeamError(f"Could not preserve the existing root settings in {name}")
    return updated


def load_manifest(directory):
    raw = read_file(directory, MANIFEST)
    if raw is None:
        return {"version": 1, "files": {}, "blocks": {}}
    try:
        data = json.loads(raw)
    except ValueError as exc:
        raise TeamError(f"Invalid native installation manifest: {MANIFEST}") from exc
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        raise TeamError(f"Unsupported native installation manifest: {MANIFEST}")
    for kind in ("files", "blocks"):
        entries = data.setdefault(kind, {})
        if not isinstance(entries, dict):
            raise TeamError(f"Invalid native manifest {kind}")
        for name, digest in entries.items():
            if not isinstance(name, str) or not isinstance(digest, str) or not HASH.fullmatch(digest):
                raise TeamError(f"Invalid native manifest {kind} entry")
            checked_path(directory, name)
    return data


def default_provider(directory):
    files = load_manifest(directory)["files"]
    roots = {"codex": ".codex/agents/", "claude": ".claude/agents/", "antigravity": ".agents/agents/"}
    installed = [name for name, root in roots.items() if any(path.startswith(root) for path in files)]
    return installed[0] if len(installed) == 1 else "codex"


def load_roles():
    path = RESOURCES / "native_roles.toml"
    roles = parse_toml(path.read_bytes(), str(path)).get("roles")
    if not isinstance(roles, dict) or not roles:
        raise TeamError("Native role resource needs a nonempty [roles] catalog")
    names = set()
    for name, role in roles.items():
        if not ROLE_NAME.fullmatch(name) or not isinstance(role, dict):
            raise TeamError(f"Invalid native role: {name}")
        for field in ("description", "instructions"):
            if not isinstance(role.get(field), str) or not role[field].strip():
                raise TeamError(f"Native role {name} needs {field}")
        if role.get("tier") not in TIERS or role.get("claude_model") not in {"haiku", "sonnet", "opus"}:
            raise TeamError(f"Invalid model tier for native role {name}")
        tools = role.get("tools")
        if (not isinstance(tools, list) or not tools
                or any(not isinstance(tool, str) or not tool.strip() or "\x00" in tool for tool in tools)):
            raise TeamError(f"Invalid tools for native role {name}")
        claude_name = name.replace("_", "-")
        if claude_name in names:
            raise TeamError(f"Duplicate Claude native role name: {claude_name}")
        names.add(claude_name)
    return roles


def update_model_profile(text, profile, expected):
    assignment = re.compile(
        r"""^[ \t]*(?:model_profile|'model_profile'|"(?:[^"\\\r\n]|\\[^\r\n])*")[ \t]*=[ \t]*"""
        r"""("{3}(?:[^\\]|\\[\s\S])*?"{3}|'{3}[\s\S]*?'{3}|"(?:[^"\\\r\n]|\\[^\r\n])*"|'[^'\r\n]*')"""
        r"(?=[ \t]*(?:#[^\r\n]*)?\r?$)",
        re.MULTILINE,
    )
    expected = {key: repr(value) for key, value in expected.items()}
    for match in assignment.finditer(text):
        start, end = match.span(1)
        candidate = text[:start] + toml_value(profile) + text[end:]
        try:
            parsed = tomllib.loads(candidate)
        except ValueError:
            continue
        if {key: repr(value) for key, value in parsed.items()} == expected:
            return candidate
    raise TeamError(f"Could not update model_profile while preserving {PROJECT_CONFIG}")


def native_project_settings(directory, model_profile=None):
    original = read_file(directory, PROJECT_CONFIG)
    project = parse_toml(original or b"", PROJECT_CONFIG)
    current = project.get("model_profile")
    if model_profile is not None:
        project["model_profile"] = model_profile
    settings = load_settings(directory, project=project)
    updated = original
    if model_profile is not None and model_profile != current:
        text = (original or b"").decode("utf-8")
        if current is None:
            text = fill_root(text, {"model_profile": model_profile}, PROJECT_CONFIG)
        else:
            text = update_model_profile(text, model_profile, project)
        updated = text.encode("utf-8")
    return settings, original, updated


def provider_settings(settings, provider, name, role):
    profile = settings.get("model_profile") if provider == "codex" else None
    tier = role["tier"]
    if profile and name == "team_researcher":
        tier = "deep"
    if profile in {"adaptive", "auto"}:
        tier = {"team_reviewer": "review", "team_designer": "visual"}.get(name, tier)
        tier = settings.get("codex_role_pins", {}).get(name, tier)
    values = table_at(settings, ("native", provider, tier))
    if values is None:
        raise TeamError(f"[native.{provider}.{tier}] must be a TOML table")
    for field in ("model", "effort"):
        if field in values and (not isinstance(values[field], str) or not values[field].strip() or "\x00" in values[field]):
            raise TeamError(f"native.{provider}.{tier}.{field} must be a nonempty string")
    route = {}
    if profile and profile != "auto":
        spec = settings["models"][tier]
        route = {"model": spec["candidates"][0], "effort": spec["effort"]}
    route.update(values)
    if profile and route.get("model") == "@default":
        raise TeamError(f'native.{provider}.{tier}.model must pin a concrete model with model_profile = "{profile}"')
    if provider == "codex" and route.get("model") == "@auto":
        route.pop("model")
    if provider == "antigravity":
        subagent = route.get("subagent", "inherit")
        if subagent not in ("inherit", "flash", "pro"):
            raise TeamError(f"native.{provider}.{tier}.subagent must be inherit, flash or pro")
        route["subagent"] = subagent
    return tier, route


def antigravity_role_routes(settings):
    routes = {}
    for name, role in load_roles().items():
        tier, route = provider_settings(settings, "antigravity", name, role)
        routes[name] = {"tier": tier, "subagent": route["subagent"]}
    return routes


def agent_definition(provider, name, role, settings):
    if provider == "codex":
        values = {"name": name, "description": role["description"],
                  "developer_instructions": role["instructions"]}
        if "model" in settings:
            values["model"] = settings["model"]
        if "effort" in settings:
            values["model_reasoning_effort"] = settings["effort"]
        text = "\n".join(f"{key} = {toml_value(value)}" for key, value in values.items()) + "\n"
        parse_toml(text.encode("utf-8"), f"native role {name}")
        return f".codex/agents/{name}.toml", text.encode("utf-8")
    name = name.replace("_", "-")
    values = {"name": name, "description": role["description"]}
    if provider == "antigravity":
        prefix = ".agents"
        values.update(subagent=True, mainAgent=False, model=settings["subagent"])
    else:
        prefix = ".claude"
        values.update(model=settings.get("model", role["claude_model"]), tools=role["tools"])
        if "effort" in settings:
            values["effort"] = settings["effort"]
    text = "---\n" + "\n".join(f"{key}: {toml_value(value)}" for key, value in values.items())
    return f"{prefix}/agents/{name}.md", (text + "\n---\n\n" + role["instructions"].rstrip() + "\n").encode("utf-8")


def codex_role_routes(directory, *, settings=None):
    directory = Path(directory).absolute()
    if settings is None:
        settings, _, _ = native_project_settings(directory)
    manifest = load_manifest(directory)
    try:
        config = parse_toml(read_file(directory, ".codex/config.toml") or b"", ".codex/config.toml")
    except (TeamError, OSError):
        config = None
    routes = {}
    for name, role in load_roles().items():
        tier, route = provider_settings(settings, "codex", name, role)
        path, definition = agent_definition("codex", name, role, route)
        expected = {"model": route.get("model"), "effort": route.get("effort")}
        installed, status = None, "invalid"
        registration = table_at(config, ("agents", name))
        if registration is not None:
            config_file = registration.get("config_file", f"agents/{name}.toml")
            redirected = config_file != f"agents/{name}.toml"
            try:
                status = "custom" if redirected else "missing"
                if redirected and isinstance(config_file, str):
                    target = directory / ".codex" / config_file
                    path = target.relative_to(directory).as_posix()
                raw = read_file(directory, path) if not redirected or isinstance(config_file, str) else None
                if raw is not None:
                    actual = parse_toml(raw, path)
                    installed_values = {"model": actual.get("model"), "effort": actual.get("model_reasoning_effort")}
                    if any(value is not None and not isinstance(value, str) for value in installed_values.values()):
                        raise TeamError(f"Invalid model or effort in {path}")
                    installed = installed_values
                    if not redirected:
                        if raw == definition:
                            status = "current"
                        elif manifest["files"].get(path) == fingerprint(raw):
                            status = "drift"
                        else:
                            status = "custom"
            except (TeamError, OSError, ValueError):
                status = "custom" if redirected else "invalid"
        routes[name] = {"tier": tier, "expected": expected, "installed": installed, "status": status}
    return routes


def claude_guide(directory):
    root = "CLAUDE.md"
    local = ".claude/CLAUDE.md"
    root_contents = read_file(directory, root)
    local_contents = read_file(directory, local)
    if local_contents and BEGIN.encode("utf-8") in local_contents.splitlines():
        name, existing = local, local_contents
    elif root_contents is not None:
        name, existing = root, root_contents
    else:
        name, existing = local, local_contents or b""
    try:
        text = existing.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TeamError(f"Claude project guide must be UTF-8: {name}") from exc
    guide = "AGENTS.md"
    for candidate in ("AGENTS.override.md", "AGENTS.md"):
        path = directory / candidate
        if path.is_file() and path.read_text(encoding="utf-8").strip():
            guide = candidate
            break
    prefix = "../" if name == local else ""
    block = (BEGIN + "\n" + "@" + prefix + guide + "\n\n"
             "Use /product-team for coordinated product or engineering work. "
             "Delegate independent tasks to the installed team-* subagents within this session. "
             "Keep the project acceptance evidence and current task state available across handoffs.\n" + END)
    return name, text, block


def guide_update(name, text, block, manifest, upgrade, preserved, warnings):
    lines = text.splitlines(keepends=True)
    starts = [index for index, line in enumerate(lines) if line.rstrip("\r\n") == BEGIN]
    ends = [index for index, line in enumerate(lines) if line.rstrip("\r\n") == END]
    newline = "\r\n" if "\r\n" in text else "\n"
    block = block.replace("\n", newline)
    if not starts and not ends:
        separator = "" if not text else newline if text.endswith(("\n", "\r")) else newline * 2
        manifest["blocks"][name] = fingerprint(block.encode("utf-8"))
        return text + separator + block + newline
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise TeamError(f"Ambiguous native guide markers in {name}")
    start, end = starts[0], ends[0]
    previous = "".join(lines[start:end + 1]).rstrip("\r\n")
    digest = fingerprint(previous.encode("utf-8"))
    if previous != block and (not upgrade or manifest["blocks"].get(name) != digest):
        preserved.append(name)
        warnings.append(f"Preserved an edited native guide block in {name}")
        return text
    manifest["blocks"][name] = fingerprint(block.encode("utf-8"))
    ending = lines[end][len(END):]
    return "".join(lines[:start]) + block + ending + "".join(lines[end + 1:])


def write_changes(directory, changes, modes=None):
    if not changes:
        return
    with tempfile.TemporaryDirectory(prefix=".codex-team-native-", dir=directory) as temporary:
        staging = Path(temporary)
        for index, (name, previous, contents) in enumerate(changes):
            destination = checked_path(directory, name)
            source = staging / str(index)
            source.write_bytes(contents)
            source.chmod(stat.S_IMODE(destination.stat().st_mode) if previous is not None
                         else (modes or {}).get(name, 0o644))
        for name, previous, _ in changes:
            if read_file(directory, name) != previous:
                raise TeamError(f"Native installation file changed during preparation: {name}")
        completed = []
        try:
            for index, (name, previous, contents) in enumerate(changes):
                destination = checked_path(directory, name)
                if read_file(directory, name) != previous:
                    raise TeamError(f"Native installation file changed during installation: {name}")
                destination.parent.mkdir(parents=True, exist_ok=True)
                checked_path(directory, name)
                mode = stat.S_IMODE(destination.stat().st_mode) if previous is not None else 0o644
                (staging / str(index)).replace(destination)
                completed.append((name, previous, contents, mode))
        except BaseException:
            for index, (name, previous, contents, mode) in enumerate(reversed(completed)):
                if read_file(directory, name) != contents:
                    continue
                destination = checked_path(directory, name)
                if previous is None:
                    destination.unlink()
                else:
                    restored = staging / f"rollback-{index}"
                    restored.write_bytes(previous)
                    restored.chmod(mode)
                    restored.replace(destination)
            raise


def install_native(directory, providers=("codex", "claude"), upgrade=False, model_profile=None):
    directory = Path(directory).expanduser().absolute()
    if directory.is_symlink():
        raise TeamError(f"Native project directory is a symlink: {directory}")
    directory = directory.resolve()
    providers = tuple(dict.fromkeys(providers))
    if not providers or set(providers) - {"codex", "claude", "antigravity"}:
        raise TeamError("Choose native providers from codex, claude and antigravity")
    directory.mkdir(parents=True, exist_ok=True)
    settings, previous_config, updated_config = native_project_settings(directory, model_profile)
    roles = load_roles()
    skills = list(skill_files(RESOURCES))
    manifest = load_manifest(directory)
    changes, preserved, warnings = [], [], []
    modes = {}
    if updated_config != previous_config:
        changes.append((PROJECT_CONFIG, previous_config, updated_config))

    def propose(name, contents, managed=True, mode=0o644, refresh=False):
        previous = read_file(directory, name)
        digest = fingerprint(contents)
        if previous != contents:
            owned = previous is not None and manifest["files"].get(name) == fingerprint(previous)
            if managed and previous is not None and not ((upgrade or refresh) and owned):
                preserved.append(name)
                warnings.append(f"Preserved existing native file: {name}")
                return
            changes.append((name, previous, contents))
            modes[name] = mode
        manifest["files"][name] = digest

    for provider in providers:
        for name, role in roles.items():
            _, route = provider_settings(settings, provider, name, role)
            path, contents = agent_definition(provider, name, role, route)
            propose(path, contents, refresh=provider == "codex" and model_profile is not None)
    for prefix in dict.fromkeys(".claude" if provider == "claude" else ".agents" for provider in providers):
        for source, relative in skills:
            propose(prefix + "/skills/" + relative.as_posix(), source.read_bytes(),
                    mode=stat.S_IMODE(source.stat().st_mode))

    if "codex" in providers:
        name = ".codex/config.toml"
        original = read_file(directory, name) or b""
        parsed = parse_toml(original, name)
        text = fill_root(original.decode("utf-8"), {"web_search": "live"})
        features, agents = table_at(parsed, ("features",)), table_at(parsed, ("agents",))
        if features is None or agents is None:
            raise TeamError("Codex features and agents must be TOML tables")
        if features.get("multi_agent") is False or agents.get("enabled") is False:
            warnings.append("Existing Codex settings disable native agents; the disabled setting was preserved")
        text = fill_table(text, ("features",), {"multi_agent": True}, warnings)
        if not any(key in agents for key in ("max_threads", "max_concurrent_threads_per_session")):
            text = fill_table(text, ("agents",), {"max_threads": 4}, warnings)
        for name, role in roles.items():
            current = table_at(parsed, ("agents", name))
            desired = {"description": role["description"], "config_file": f"agents/{name}.toml"}
            if current and current.get("config_file", desired["config_file"]) != desired["config_file"]:
                warnings.append(f"Preserved an existing Codex registration for {name}")
            text = fill_table(text, ("agents", name), desired, warnings)
        parse_toml(text.encode("utf-8"), ".codex/config.toml")
        propose(".codex/config.toml", text.encode("utf-8"), managed=False)

    if "claude" in providers:
        name, text, block = claude_guide(directory)
        updated = guide_update(name, text, block, manifest, upgrade, preserved, warnings)
        propose(name, updated.encode("utf-8"), managed=False)

    raw = (json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    previous = read_file(directory, MANIFEST)
    if previous != raw:
        changes.append((MANIFEST, previous, raw))
    write_changes(directory, changes, modes)
    return {"providers": list(providers), "written": [name for name, _, _ in changes],
            "preserved": list(dict.fromkeys(preserved)), "warnings": list(dict.fromkeys(warnings))}
