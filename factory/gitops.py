"""Git operations the factory is allowed to perform: branch, stage, commit, merge, tag.

Deliberately narrow. The factory never rewrites history, never force-pushes and never commits a
path a feature did not declare.
"""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class GitError(RuntimeError):
    """A git command the factory depends on failed."""


def git(*args, check=True, root=ROOT):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if check and done.returncode != 0:
        raise GitError(f"git {' '.join(args)}: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout.strip()


def current_branch(root=ROOT):
    return git("rev-parse", "--abbrev-ref", "HEAD", root=root)


def branch_exists(name, root=ROOT):
    return git("rev-parse", "--verify", "--quiet", f"refs/heads/{name}", check=False, root=root) != ""


def ensure_branch(name, *, base, root=ROOT):
    """Check out `name`, creating it from `base` on first use. Returns ('created'|'reused', name)."""
    if branch_exists(name, root=root):
        git("checkout", name, root=root)
        return "reused", name
    git("checkout", "-b", name, base, root=root)
    return "created", name


def staged_paths(root=ROOT):
    output = git("diff", "--cached", "--name-only", root=root)
    return [line for line in output.splitlines() if line]


def stage(paths, root=ROOT):
    """Stage the declared paths. Missing paths are skipped, not an error."""
    for path in paths:
        if (Path(root) / path).exists():
            git("add", "--", path, root=root)
    return staged_paths(root=root)


def commit(message, root=ROOT):
    """Commit staged changes. Returns the short sha, or None when there was nothing to commit."""
    if not staged_paths(root=root):
        return None
    git("commit", "-q", "-m", message, root=root)
    return git("rev-parse", "--short", "HEAD", root=root)


def merge_into(target, source, *, tag=None, root=ROOT):
    """Merge `source` into `target` and optionally tag the result."""
    git("checkout", target, root=root)
    git("merge", "--no-ff", "-m", f"Merge {source} into {target}", source, root=root)
    if tag and git("tag", "-l", tag, root=root) == "":
        git("tag", tag, root=root)
    sha = git("rev-parse", "--short", "HEAD", root=root)
    git("checkout", source, root=root)
    return sha


def is_clean(root=ROOT):
    return git("status", "--porcelain", root=root) == ""
