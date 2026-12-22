from pathlib import Path
import os
import subprocess

from . import TeamError
from .contracts import validate_path


def git(cwd, *args, required=True):
    # The harness owns these local Git operations. Project hooks can have external side effects.
    command = ["git", "-C", str(cwd), "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
               "-c", "user.name=Codex Team", "-c", "user.email=team@localhost", *args]
    try:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise TeamError(f"Git {args[0]} could not run: {exc}") from exc
    if required and result.returncode:
        raise TeamError(f"Git {args[0]}: {os.fsdecode(result.stderr or result.stdout).strip()}")
    return result


def git_text(cwd, *args):
    return os.fsdecode(git(cwd, *args).stdout).strip()


def repo_root(directory):
    result = git(directory, "rev-parse", "--show-toplevel", required=False)
    if result.returncode:
        raise TeamError(f"Choose a Git working tree: {directory}")
    return Path(os.fsdecode(result.stdout).rstrip("\n")).resolve()


def head(cwd):
    return git_text(cwd, "rev-parse", "--verify", "HEAD")


def dirty_paths(cwd):
    result = git(cwd, "status", "--porcelain=v1", "--no-renames", "-z", "--untracked-files=all")
    return [os.fsdecode(entry[3:]) for entry in result.stdout.split(b"\0") if entry]


def safe_scope(cwd, paths):
    for name in paths:
        validate_path(name)
        target = cwd / name
        if not target.resolve().is_relative_to(cwd.resolve()):
            raise TeamError(f"Path escapes the worktree: {name}")
        if any(parent.is_symlink() for parent in target.parents if parent.is_relative_to(cwd)):
            raise TeamError(f"Path crosses a symlink: {name}")


def check_scope(cwd, changes, paths):
    safe_scope(cwd, changes)
    outside = [name for name in changes
               if not any(name == allowed or name.startswith(allowed + "/") for allowed in paths)]
    if outside:
        raise TeamError("Changes outside assigned paths: " + ", ".join(outside[:12]))


def scoped_changes(cwd, paths, expected_head):
    if head(cwd) != expected_head:
        raise TeamError("The worker moved Git HEAD. Inspect its worktree before continuing.")
    changes = dirty_paths(cwd)
    check_scope(cwd, changes, paths)
    return changes


class Worktrees:
    def __init__(self, repo, state):
        self.repo = repo
        self.state = state
        self.base = state.get("base")
        self.directory = state.path / "worktrees"
        self.integration = self.directory / "delivery"
        self.branch = f"team/{state.run_id}/delivery"

    def ensure(self, path, branch, base):
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not path.exists():
            has_branch = git(self.repo, "show-ref", "--verify", "--quiet", f"refs/heads/{branch}", required=False)
            if has_branch.returncode == 0:
                git(self.repo, "worktree", "add", "--quiet", str(path), branch)
            else:
                git(self.repo, "worktree", "add", "--quiet", "-b", branch, str(path), base)
        if not (path / ".git").is_file() or repo_root(path) != path.resolve():
            raise TeamError(f"Expected a managed worktree at {path}")
        if git_text(path, "symbolic-ref", "--short", "HEAD") != branch:
            raise TeamError(f"Expected worktree {path} on branch {branch}")
        return path

    def start(self):
        self.ensure(self.integration, self.branch, self.base)
        self.state.set("branch", self.branch)
        self.recover_merge()

    def worker(self, task_id, base, suffix):
        path = self.directory / "tasks" / task_id / suffix
        branch = f"team/{self.state.run_id}/tasks/{task_id}/{suffix}"
        return self.ensure(path, branch, base)

    def snapshot(self, commit, name="read"):
        path = self.directory / "snapshots" / commit / name
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not path.exists():
            git(self.repo, "worktree", "add", "--quiet", "--detach", str(path), commit)
        if (not (path / ".git").is_file() or repo_root(path) != path.resolve()
                or head(path) != commit or dirty_paths(path)):
            raise TeamError(f"Expected a clean snapshot at {commit[:12]} in {path}")
        return path

    def seal(self, cwd, paths, base, message):
        """Create the immutable candidate without moving the worker's HEAD."""
        changes = scoped_changes(cwd, paths, base)
        if not changes:
            return base
        git(cwd, "--literal-pathspecs", "add", "-A", "--", *changes)
        tree = git_text(cwd, "write-tree")
        if tree == git_text(cwd, "rev-parse", f"{base}^{{tree}}"):
            return base
        return git_text(cwd, "commit-tree", tree, "-p", base, "-m", message)

    def recover_legacy_commit(self, cwd, paths, base, message):
        # 0.1 could exit after moving the worker HEAD and before recording the packet.
        current = head(cwd)
        if (dirty_paths(cwd) or git_text(cwd, "rev-parse", "HEAD^") != base
                or git_text(cwd, "log", "-1", "--format=%B") != message):
            raise TeamError("Unexpected history in the previously approved worker worktree")
        changed = git(cwd, "diff", "--name-only", "-z", base, current).stdout.split(b"\0")
        check_scope(cwd, [os.fsdecode(name) for name in changed if name], paths)
        return current

    def recover_merge(self):
        journal = self.state.get("merge")
        if not journal:
            return
        cwd = self.integration
        current = head(cwd)
        marker = f"(cherry picked from commit {journal['commit']})"
        if current != journal["before"]:
            if git_text(cwd, "rev-parse", "HEAD^") != journal["before"] or marker not in git_text(cwd, "log", "-1", "--format=%B"):
                raise TeamError("Integration HEAD moved during an interrupted cherry-pick")
        elif git(cwd, "rev-parse", "--verify", "CHERRY_PICK_HEAD", required=False).returncode == 0:
            git(cwd, "cherry-pick", "--abort")
        if dirty_paths(cwd):
            raise TeamError(f"Inspect unexpected integration changes at {cwd}")
        self.state.set("merge", None)

    def has_integration(self, commit, since=None):
        messages = git_text(self.integration, "log", "--format=%B", f"{since or self.base}..HEAD")
        return f"(cherry picked from commit {commit})" in messages.splitlines()

    def integrate(self, commit, *, journal=None):
        journal = self.state if journal is None else journal
        cwd = self.integration
        if dirty_paths(cwd):
            raise TeamError(f"Integration worktree is dirty: {cwd}")
        if self.has_integration(commit):
            return True
        journal.set("merge", {"before": head(cwd), "commit": commit})
        result = git(cwd, "cherry-pick", "-x", "--keep-redundant-commits", commit, required=False)
        if result.returncode:
            conflict = git(cwd, "rev-parse", "--verify", "CHERRY_PICK_HEAD", required=False)
            if conflict.returncode != 0:
                raise TeamError(f"Cherry-pick failed: {os.fsdecode(result.stderr).strip()}")
            git(cwd, "cherry-pick", "--abort")
        journal.set("merge", None)
        return result.returncode == 0

    def apply(self):
        target = self.state.get("head")
        if not target or self.state.get("status") != "complete":
            raise TeamError("Apply requires a completed run")
        current = head(self.repo)
        if current == target:
            return target
        if current != self.base or git_text(self.repo, "status", "--porcelain", "--untracked-files=no"):
            raise TeamError(f"Apply needs a clean tracked tree at {self.base[:12]}. The result is on {self.branch}.")
        git(self.repo, "merge", "--no-overwrite-ignore", "--ff-only", target)
        return target
