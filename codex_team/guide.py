from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
import os
import stat
import tempfile

from . import TeamError
from .git import git

GUIDE_NAMES = ("AGENTS.override.md", "AGENTS.md")
BEGIN = "<!-- codex-team:begin -->"
END = "<!-- codex-team:end -->"
REFERENCES = (
    "README.md", "docs/ARCHITECTURE.md", "ARCHITECTURE.md", "CONTRIBUTING.md",
    "pyproject.toml", "package.json", "Makefile", "Cargo.toml", "go.mod", "compose.yaml",
    ".codex-team/feature-map.md",
    ".codex-team/verification.json", "docs/architecture/architecture.json", "docs/architecture/README.md",
)


def decode(path, raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TeamError(f"Project guide must be UTF-8: {path}") from exc


def guide_record(path, scope, raw):
    return {"path": str(path), "scope": str(scope), "sha256": sha256(raw).hexdigest(),
            "text": decode(path, raw)}


def root_guide(repo):
    for filename in GUIDE_NAMES:
        path = repo / filename
        if path.is_file():
            guide = guide_record(filename, ".", path.read_bytes())
            if guide["text"].strip():
                return guide
    return {}


def scoped_guides(repo, base, owned_paths):
    directories = set()
    for name in owned_paths:
        path = PurePosixPath(name)
        directories.update({path, *path.parents} - {PurePosixPath(".")})
    if not directories:
        return []
    ordered = sorted(directories, key=lambda path: (len(path.parts), str(path)))
    names = [str(directory / filename) for directory in ordered for filename in GUIDE_NAMES]
    listing = git(repo, "--literal-pathspecs", "ls-tree", "-r", "-z", base, "--", *names).stdout
    objects = {}
    for item in listing.split(b"\0"):
        if not item:
            continue
        header, path = item.split(b"\t", 1)
        mode, kind, object_id = header.split()
        if kind == b"blob" and mode in {b"100644", b"100755"}:
            objects[os.fsdecode(path)] = object_id.decode("ascii")
    guides = []
    for directory in ordered:
        for filename in GUIDE_NAMES:
            path = directory / filename
            if object_id := objects.get(str(path)):
                raw = git(repo, "cat-file", "blob", object_id).stdout
                if decode(path, raw).strip():
                    guides.append(guide_record(path, directory, raw))
                    break
    return guides


def guide_metadata(guide):
    return {key: guide[key] for key in ("path", "scope", "sha256")} if guide else None


def instructions(root, nested):
    guides = ([root] if root else []) + list(nested)
    if not guides:
        return ""
    guidance = [
        "Apply these project guides to their stated repository paths. Use the pinned root guide for "
        "project-wide rules if the worktree contains an older version. More specific guides govern their "
        "own directories. Check any deeper directory guidance when you enter its scope. Review proposed "
        "guide edits as changes to the project. The assigned scope and local action limits still apply."
    ]
    for guide in guides:
        guidance.append(f"## {guide['path']} (scope {guide['scope']})\n{guide['text'].rstrip()}")
    return "\n\n".join(guidance)


def managed_block(repo, options):
    lines = [BEGIN, "## Codex Team", "",
             "Project defaults come from `.codex-team/team.toml` when present.", "",
             "For coordinated work use the `product-team` skill and delegate independent tasks to native "
             "subagents in the current host session. Keep the same task ledger through questions and repairs. "
             "Use `./.codex-team/bin/team context` to inspect project references and configured checks. "
             "Refresh it after durable facts change with `team context --refresh`, and check guide links "
             "with `team guide --check`. Use `architecture-docs` for service plans and maintained diagrams, "
             "and `research-lab` for bounded ML training or scientific experiments when the task needs them."]
    if options:
        lines.extend([f"- Stream profile `{options['profile']}`.",
                      f"- Quality mode `{options.get('quality', 'standard')}`."])
    sources = [f"`{name}`" for name in REFERENCES if (repo / name).is_file()]
    if sources:
        lines.extend(["", "Project references include " + ", ".join(sources) + "."])
    checks = options.get("checks", [])
    if checks:
        lines.extend(["", "Configured acceptance checks use these argument arrays.", "", "```json",
                      json.dumps(checks, ensure_ascii=False, indent=2), "```"])
    else:
        lines.extend(["", "Set project acceptance commands with `[run].checks` in `.codex-team/team.toml`."])
    lines.append(END)
    return "\n".join(lines)


def starter(repo, options):
    name = " ".join(repo.name.split()) or "Project"
    return (
        f"# Project guide for {name}\n\n"
        "Keep the project purpose, architecture, ownership boundaries, setup, and verification commands here. "
        "Link detailed specifications from this file. Update the relevant guidance when those facts change. "
        "Put component-specific rules in the affected directory's AGENTS.md.\n\n"
        + managed_block(repo, options) + "\n"
    )


def ensure_guide(repo, options=None):
    if any((repo / name).exists() or (repo / name).is_symlink() for name in GUIDE_NAMES):
        return
    path = repo / "AGENTS.md"
    try:
        with path.open("x", encoding="utf-8") as guide:
            guide.write(starter(repo, options or {}))
    except FileExistsError:
        return


def replace_managed(path, existing, block):
    lines = existing.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == BEGIN]
    ends = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == END]
    newline = "\r\n" if "\r\n" in existing else "\n"
    block = block.replace("\n", newline)
    if not starts and not ends:
        separator = "" if not existing else newline if existing.endswith(newline) else newline * 2
        return existing + separator + block + newline
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise TeamError(f"Repair the managed block markers in {path} before syncing")
    start, end = starts[0], ends[0]
    ending = lines[end][len(END):]
    return "".join(lines[:start]) + block + ending + "".join(lines[end + 1:])


def sync_guide(repo, options):
    ensure_guide(repo, options)
    path = repo / root_guide(repo).get("path", "AGENTS.md")
    if path.is_symlink():
        raise TeamError(f"Edit the guide symlink target directly: {path}")
    existed = path.is_file()
    if path.exists() and not existed:
        raise TeamError(f"Expected a regular project guide at {path}")
    raw = path.read_bytes() if existed else b""
    original = decode(path, raw)
    updated = replace_managed(path, original, managed_block(repo, options))
    if updated != original:
        with tempfile.TemporaryDirectory(prefix=".codex-team-guide-", dir=repo) as tmp:
            staged = Path(tmp) / path.name
            staged.write_bytes(updated.encode("utf-8"))
            if existed:
                staged.chmod(stat.S_IMODE(path.stat().st_mode))
            # An editor may have changed the guide while the block was prepared.
            if (path.is_symlink() or path.exists() != existed
                    or (existed and path.read_bytes() != raw)):
                raise TeamError(f"Project guide changed while syncing: {path}")
            staged.replace(path)
    return root_guide(repo)
