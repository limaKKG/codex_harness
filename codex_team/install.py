from pathlib import Path
import filecmp
from hashlib import sha256
import os
import shutil
import tarfile
import tempfile

from . import TeamError, VERSION
from .guide import ensure_guide
from .settings import INSTALL_DIR, RESOURCES

SOURCE = Path(__file__).resolve().parent.parent
SKILL = RESOURCES / "product-team.SKILL.md"
LEGACY_SKILL_SHAS = {
    "14bfd9be4fa0e631298f49e8b5bce767c50e9da9d5ceb964231784753fb95b1a",
    "47399f14c67b9277bc418656e3cbdf54a0e25115b2cdf34115129be9245d7d22",
    "ed4b0de22971a6fa35970809acdd7ad710c95070c0ffa4c72f1d7fd6b4f0a3b9",
}
CONFIG = """# Project overrides. The defaults are in bin/codex_team/resources/defaults.toml.
[run]
profile = "auto"
# checks = [["python3", "-m", "unittest"]]
# release = [["./ops/deploy-staging.sh"]]
"""


def bundle_files():
    yield SOURCE / "team", Path("team")
    package = SOURCE / "codex_team"
    for path in sorted(package.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            yield path, path.relative_to(SOURCE)


def install(directory, *, upgrade=False, codex_skill=True):
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / INSTALL_DIR
    installed = target / "bin"
    launcher = installed / "team"
    skill = directory / ".agents" / "skills" / "product-team" / "SKILL.md"
    checked = [target, installed, launcher]
    if codex_skill:
        checked.extend([skill, *[p for p in skill.parents if p.is_relative_to(directory)]])
    for path in checked:
        if path.is_symlink():
            raise TeamError(f"Installation path is a symlink: {path}")
    skill_changed = codex_skill and skill.exists() and not filecmp.cmp(SKILL, skill, shallow=False)
    legacy_skill = skill_changed and sha256(skill.read_bytes()).hexdigest() in LEGACY_SKILL_SHAS
    if skill_changed and not upgrade:
        raise TeamError(f"Existing Codex skill differs: {skill}")
    files = list(bundle_files())
    identical = launcher.exists() and all(
        (installed / name).is_file() and filecmp.cmp(path, installed / name, shallow=False)
        for path, name in files
    )
    replacing = installed.exists() and not identical
    if replacing and not (upgrade and launcher.is_file() and (installed / "codex_team/__init__.py").is_file()):
        raise TeamError(f"An installation already exists at {target}. Use --upgrade for an installed Codex Team.")
    if not identical:
        with tempfile.TemporaryDirectory(prefix=".codex-team-install-", dir=directory) as tmp:
            staging = Path(tmp) / INSTALL_DIR
            for path, name in files:
                destination = staging / "bin" / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, destination)
            if replacing:
                backup = Path(tmp) / "previous-bin"
                installed.rename(backup)
                try:
                    (staging / "bin").rename(installed)
                except OSError:
                    backup.rename(installed)
                    raise
            else:
                target.mkdir(exist_ok=True)
                (staging / "bin").rename(installed)
                for name, contents in (("team.toml", CONFIG), (".gitignore", "*\n!.gitignore\n!team.toml\n")):
                    path = target / name
                    if not path.exists():
                        with path.open("x", encoding="utf-8") as destination:
                            destination.write(contents)
    if codex_skill and (not skill.exists() or legacy_skill):
        skill.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".product-team-", dir=skill.parent) as tmp:
            staged_skill = Path(tmp) / skill.name
            shutil.copy2(SKILL, staged_skill)
            staged_skill.replace(skill)
    ensure_guide(directory)
    return launcher


def package(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise TeamError(f"Archive already exists: {output}")
    entries = list(bundle_files())
    for name in (".gitignore", "AGENTS.md", "README.md", "LICENSE", "docs", "tests"):
        source = SOURCE / name
        paths = source.rglob("*") if source.is_dir() else [source]
        entries.extend((path, path.relative_to(SOURCE)) for path in paths
                       if path.is_file() and "__pycache__" not in path.parts)
    entries.append((SKILL, Path("skills/product-team/SKILL.md")))
    for name in ("project-verification", "architecture-docs", "research-lab", "design-quality"):
        entries.append((RESOURCES / f"{name}.SKILL.md", Path(f"skills/{name}/SKILL.md")))
    references = RESOURCES / "product-team" / "references"
    if references.is_dir():
        entries.extend((path, Path("skills/product-team/references") / path.relative_to(references))
                       for path in references.rglob("*") if path.is_file())
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        with tarfile.open(temporary, "w:gz") as archive:
            for path, relative in entries:
                archive.add(path, arcname=f"codex-team-{VERSION}/{relative}", recursive=False)
        os.link(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return output
