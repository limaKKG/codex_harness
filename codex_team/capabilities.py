from hashlib import sha256
from pathlib import Path
import json
import re
import tomllib

from . import TeamError
from .settings import RESOURCES

SKILL_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
ROLE_NAME = re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")
FIELD = re.compile(r"([A-Za-z_][A-Za-z0-9_-]*):(?:[ \t]+(.*))?\Z")
BLOCK = re.compile(r"([|>])(?:([+-])([1-9]?)|([1-9])([+-]?))?\Z")


def scalar(value, path, field):
    value = value.strip()
    try:
        if value.startswith('"'):
            result, end = json.JSONDecoder().raw_decode(value)
            if value[end:] and not re.fullmatch(r"[ \t]+#.*", value[end:]):
                raise ValueError("unexpected text after quoted value")
            return result
        if value.startswith("'"):
            match = re.fullmatch(r"'((?:[^']|'')*)'(?:[ \t]+#.*)?", value)
            if match is None:
                raise ValueError("invalid single-quoted value")
            return match[1].replace("''", "'")
        value = re.split(r"[ \t]+#", value, maxsplit=1)[0].rstrip()
        if (not value or value[0] in "[{&*!>|%@`" or re.search(r":(?:\s|$)", value)
                or value.lower() in {"null", "~", "true", "false"}
                or re.fullmatch(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?", value)):
            raise ValueError("expected a string")
        return value
    except ValueError as exc:
        raise TeamError(f"Invalid skill {field} in {path}: {exc}") from exc


def block_value(value, lines, path, field):
    match = BLOCK.fullmatch(re.split(r"[ \t]+#", value.strip(), maxsplit=1)[0].rstrip())
    if match is None:
        raise TeamError(f"Invalid block skill {field} in {path}")
    populated = [line for line in lines if line.strip()]
    if not populated:
        return ""
    indent = int(match[3] or match[4] or len(populated[0]) - len(populated[0].lstrip(" ")))
    if indent < 1 or any(len(line) - len(line.lstrip(" ")) < indent for line in populated):
        raise TeamError(f"Invalid block indentation for skill {field} in {path}")
    values = [line[indent:] if line.strip() else "" for line in lines]
    if match[1] == "|":
        return "\n".join(values).strip()
    result = []
    for index, line in enumerate(values):
        result.append(line)
        if index + 1 < len(values):
            following = values[index + 1]
            if line and following and not line.startswith(" ") and not following.startswith(" "):
                result.append(" ")
            elif not line or following or line.startswith(" "):
                result.append("\n")
    return "".join(result).strip()


def frontmatter(path):
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError) as exc:
        raise TeamError(f"Could not read canonical skill {path}: {exc}") from exc
    if not lines or lines[0].strip() != "---":
        raise TeamError(f"Canonical skill needs frontmatter: {path}")
    end = next((index for index in range(1, len(lines)) if re.fullmatch(r"---[ \t]*", lines[index])), None)
    if end is None:
        raise TeamError(f"Unclosed canonical skill frontmatter: {path}")
    fields = {}
    index = 1
    while index < end:
        line = lines[index]
        index += 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = FIELD.fullmatch(line)
        if match is None or match[1] in fields:
            raise TeamError(f"Invalid or duplicate skill frontmatter field in {path}: {line}")
        field, value = match[1], match[2] or ""
        nested = []
        while index < end and (not lines[index].strip() or lines[index].startswith((" ", "\t"))):
            nested.append(lines[index])
            index += 1
        fields[field] = None
        if field not in {"name", "description"}:
            continue
        if value.startswith(("|", ">")):
            fields[field] = block_value(value, nested, path, field)
        else:
            if any(line.strip() and not line.lstrip().startswith("#") for line in nested):
                raise TeamError(f"Use a block scalar for multiline skill {field} in {path}")
            fields[field] = scalar(value, path, field)
    for field in ("name", "description"):
        if not isinstance(fields.get(field), str) or not fields[field].strip() or "\x00" in fields[field]:
            raise TeamError(f"Canonical skill needs a nonempty {field}: {path}")
    if len(fields["description"].strip()) > 1024:
        raise TeamError(f"Canonical skill description exceeds 1024 characters: {path}")
    return {field: fields[field].strip() for field in ("name", "description")}


def resource_files(directory):
    if directory.is_symlink():
        raise TeamError(f"Canonical skill resource is a symlink: {directory}")
    if not directory.exists():
        return
    if not directory.is_dir():
        raise TeamError(f"Expected a canonical skill resource directory: {directory}")
    try:
        for path in sorted(directory.iterdir()):
            if path.is_symlink():
                raise TeamError(f"Canonical skill resource is a symlink: {path}")
            if path.is_dir():
                yield from resource_files(path)
            elif path.is_file():
                yield path
            else:
                raise TeamError(f"Canonical skill resource is not a regular file: {path}")
    except OSError as exc:
        raise TeamError(f"Could not inspect canonical skill resources in {directory}: {exc}") from exc


def metadata(resources, names):
    path = resources / "capabilities.toml"
    if path.is_symlink():
        raise TeamError(f"Canonical capability metadata is a symlink: {path}")
    if not path.exists():
        return {}
    if not path.is_file():
        raise TeamError(f"Expected a capability metadata file: {path}")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise TeamError(f"Invalid canonical capability metadata in {path}: {exc}") from exc
    skills = data.get("skills", {})
    if set(data) - {"skills"} or not isinstance(skills, dict) or set(skills) - names:
        raise TeamError(f"Capability metadata must describe existing canonical skills: {path}")
    for name, item in skills.items():
        if not isinstance(item, dict) or set(item) - {"roles", "focus"}:
            raise TeamError(f"Invalid capability metadata for {name}: {path}")
        roles, focus = item.get("roles", []), item.get("focus", "")
        if (not isinstance(roles, list) or any(not isinstance(role, str) or not ROLE_NAME.fullmatch(role) for role in roles)
                or len(set(roles)) != len(roles) or not isinstance(focus, str) or "\x00" in focus):
            raise TeamError(f"Invalid capability roles or focus for {name}: {path}")
    return skills


def catalog(resources=None):
    resources = Path(resources if resources is not None else RESOURCES).expanduser().absolute()
    if resources.is_symlink() or not resources.is_dir():
        raise TeamError(f"Expected a canonical resource directory without symlinks: {resources}")
    resources = resources.resolve()
    skills = []
    try:
        paths = sorted(path for path in resources.iterdir() if path.name.endswith(".SKILL.md"))
    except OSError as exc:
        raise TeamError(f"Could not inspect canonical skills in {resources}: {exc}") from exc
    for path in paths:
        if path.is_symlink() or not path.is_file():
            raise TeamError(f"Canonical skill must be a regular file without symlinks: {path}")
        name = path.name[:-len(".SKILL.md")]
        info = frontmatter(path)
        if len(name) > 64 or not SKILL_NAME.fullmatch(name) or info["name"] != name:
            raise TeamError(f"Canonical skill filename and name must match: {path}")
        files = [{"path": "SKILL.md", "source": str(path)}]
        directory = resources / name
        for source in resource_files(directory):
            relative = source.relative_to(directory).as_posix()
            if relative == "SKILL.md":
                raise TeamError(f"Duplicate canonical skill entrypoint: {source}")
            files.append({"path": relative, "source": str(source)})
        skills.append({**info, "path": str(path), "files": files})
    if not skills:
        raise TeamError(f"No canonical skills found in {resources}")
    extra = metadata(resources, {skill["name"] for skill in skills})
    for skill in skills:
        item = extra.get(skill["name"], {})
        skill.update(roles=item.get("roles", []), focus=item.get("focus", ""))
    return skills


def skill_files(resources=None):
    for skill in catalog(resources):
        for item in skill["files"]:
            yield Path(item["source"]), Path(skill["name"]) / item["path"]


def add_parser(subs):
    parser = subs.add_parser("capabilities", help="List portable skills and their canonical resources")
    parser.add_argument("name", nargs="?", help="Inspect one canonical skill")
    parser.add_argument("--for", dest="brief", help="Preview automatic skill selection for a brief")
    parser.add_argument("--evaluate", type=Path, metavar="FILE", help="Check offline skill routing against JSON cases")
    parser.add_argument("--json", action="store_true")


def evaluate(path):
    from .selection import evaluate_cases

    def unique_fields(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise TeamError("Skill evaluation JSON contains a repeated field")
        return fields

    try:
        with path.open("rb") as source:
            raw = source.read(1_000_001)
        if len(raw) > 1_000_000:
            raise TeamError("Skill evaluation file exceeds 1 MB")
        spec = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    except (OSError, ValueError, RecursionError) as exc:
        raise TeamError(f"Could not read skill evaluation {path}: {exc}") from exc
    if (not isinstance(spec, dict) or set(spec) != {"split", "cases"}
            or spec["split"] not in ("development", "held-out")):
        raise TeamError("Skill evaluation needs cases and a split of development or held-out")
    return {"split": spec["split"], "sha256": sha256(raw).hexdigest(), **evaluate_cases(spec["cases"])}


def print_evaluation(report):
    print(f"Skill routing ({report['split']})  SHA-256 {report['sha256']}")
    rows = [(f"Stage {name}", counts) for name, counts in report["by_stage"].items()]
    rows.extend((f"Source {name}", counts) for name, counts in report["by_source"].items())
    rows.append(("All", report["summary"]))
    width = max(len(label) for label, _ in rows)
    print(f"{'Group':<{width}}  Exact matches  Misses  False positives")
    for label, counts in rows:
        matched = f"{counts['matched']}/{counts['total']}"
        print(f"{label:<{width}}  {matched:>13}  {counts['misses']:>6}  {counts['false_positives']:>15}")
    for case in report["cases"]:
        if case["misses"] or case["false_positives"]:
            print(f"{case['stage']}/{case['id']}  Missing {', '.join(case['misses']) or '-'}  "
                  f"Unexpected {', '.join(case['false_positives']) or '-'}")


def command(args):
    if args.evaluate is not None:
        if args.name is not None or args.brief is not None:
            raise TeamError("Use --evaluate separately from a skill name and --for")
        report = evaluate(args.evaluate)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print_evaluation(report)
        return 0 if report["ok"] else 1
    skills = catalog()
    if args.name:
        skills = [skill for skill in skills if skill["name"] == args.name]
        if not skills:
            raise TeamError(f"Unknown capability: {args.name}")
    if args.brief is not None:
        if args.name:
            raise TeamError("Use either a skill name or --for")
        from .selection import select_skills

        by_name = {skill["name"]: skill for skill in skills}
        skills = [by_name[name] for name in select_skills(args.brief)]
    if args.json:
        print(json.dumps(skills[0] if args.name else {"skills": skills}, ensure_ascii=False, indent=2))
    else:
        for skill in skills:
            print(f"{skill['name']}  {skill['description']}")
            if args.name:
                print(f"Source  {skill['path']}")
                if skill["focus"]:
                    print(f"Focus   {skill['focus']}")
                if skill["roles"]:
                    print("Roles   " + ", ".join(skill["roles"]))
                for item in skill["files"]:
                    print(f"File    {item['path']}  {item['source']}")
    return 0
