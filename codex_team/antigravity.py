import os
import re
import shutil
import subprocess

from . import TeamError


MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]*")


def antigravity_binary():
    command = os.environ.get("CODEX_TEAM_AGY") or "agy"
    binary = shutil.which(os.path.expanduser(command))
    if binary is None:
        raise TeamError("Antigravity CLI not found. Install agy or set CODEX_TEAM_AGY.")
    return os.path.abspath(binary)


def antigravity_catalog(repo):
    try:
        result = subprocess.run(
            [antigravity_binary(), "models"], cwd=repo, stdin=subprocess.DEVNULL,
            capture_output=True, encoding="utf-8", timeout=15, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise TeamError("Antigravity model inventory timed out after 15 seconds") from exc
    except (OSError, UnicodeError) as exc:
        raise TeamError(f"Could not read Antigravity model inventory: {exc}") from exc
    if result.returncode:
        raise TeamError(f"agy models exited with status {result.returncode}. Check Antigravity CLI access.")
    models = {}
    for number, line in enumerate(result.stdout.splitlines(), 1):
        if not line.strip() or line.strip() == "Fetching available models...":
            continue
        model, _, display_name = line.partition("\t")
        model, display_name = model.strip(), display_name.strip()
        if not MODEL_ID.fullmatch(model) or not display_name or "\t" in display_name:
            raise TeamError(f"Invalid agy models output at line {number}: expected a model ID and tab-separated label")
        if models.setdefault(model, display_name) != display_name:
            raise TeamError(f"Conflicting labels for Antigravity model {model}")
    if not models:
        raise TeamError("agy models returned no models. Check Antigravity CLI access.")
    return [{"model": model, "displayName": label} for model, label in models.items()]
