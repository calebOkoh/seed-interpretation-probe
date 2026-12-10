#!/usr/bin/env python3
"""Environment checklist for the Seed Interpretation Probe project.

Stdlib-only. Verifies the facts the Week 1 plan calls for:
  - Python >= 3.10
  - git available and the current directory is a git work tree
  - current branch name
  - .env exists and is ignored by git (never reads or prints its contents)
  - logs/prompt_runs/ exists or can be created
  - no third-party imports anywhere in the repo's .py files

Run directly:
    python3 env_check.py            # prints a checklist table, exits 0/1
    python3 env_check.py --json      # same checks, JSON on stdout
"""

from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass

ROOT = os.path.dirname(os.path.abspath(__file__))

MIN_PYTHON = (3, 10)

# Directories we never walk into when scanning for .py files.
SKIP_DIR_NAMES = {".git", "__pycache__", ".venv", "venv", "node_modules"}


@dataclass
class Check:
    name: str
    passed: bool
    detail: str


def _run_git(args: list[str]) -> tuple[bool, str]:
    """Run a git command in ROOT. Returns (ok, stdout_or_error)."""
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)
    if result.returncode != 0:
        return False, (result.stderr or result.stdout).strip()
    return True, result.stdout.strip()


def check_python_version() -> Check:
    actual = sys.version_info[:3]
    passed = actual >= MIN_PYTHON
    detail = f"running {sys.version.split()[0]} (need >= {'.'.join(map(str, MIN_PYTHON))})"
    return Check("python_version", passed, detail)


def check_git_repo() -> Check:
    if shutil.which("git") is None:
        return Check("git_repo", False, "git not found on PATH")
    ok, out = _run_git(["rev-parse", "--is-inside-work-tree"])
    if not ok:
        return Check("git_repo", False, f"not a git work tree: {out}")
    if out.strip() != "true":
        return Check("git_repo", False, f"unexpected git response: {out!r}")
    return Check("git_repo", True, "git available; current directory is a git work tree")


def check_git_branch() -> Check:
    # symbolic-ref (unlike rev-parse --abbrev-ref) works even before the
    # first commit, so this reports correctly on a just-initialized repo.
    ok, out = _run_git(["symbolic-ref", "--short", "HEAD"])
    if not ok or not out:
        return Check("git_branch", False, f"could not determine branch: {out}")
    return Check("git_branch", True, f"branch: {out}")


def check_env_file() -> Check:
    env_path = os.path.join(ROOT, ".env")
    exists = os.path.isfile(env_path)
    if not exists:
        return Check("env_file", False, ".env does not exist (create it; never commit it)")
    ok, _ = _run_git(["check-ignore", "-q", ".env"])
    if not ok:
        return Check("env_file", False, ".env exists but is NOT ignored by git")
    return Check("env_file", True, ".env exists and is ignored by git")


def check_logs_dir() -> Check:
    rel = os.path.join("logs", "prompt_runs")
    path = os.path.join(ROOT, rel)
    try:
        os.makedirs(path, exist_ok=True)
        passed = os.path.isdir(path)
        detail = f"{rel}/ present"
    except OSError as exc:
        passed = False
        detail = f"could not create {rel}/: {exc}"
    return Check("logs_prompt_runs_dir", passed, detail)


def _iter_py_files(root: str):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIR_NAMES and not d.startswith(".")]
        for name in filenames:
            if name.endswith(".py"):
                yield os.path.join(dirpath, name)


def _local_module_names(py_files: list[str]) -> set[str]:
    names: set[str] = set()
    for path in py_files:
        rel = os.path.relpath(path, ROOT)
        parts = rel.split(os.sep)
        names.add(os.path.splitext(parts[0])[0])
    return names


def _top_level_imports(path: str) -> set[str]:
    with open(path, "r", encoding="utf-8") as fh:
        source = fh.read()
    tree = ast.parse(source, filename=path)
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                continue  # relative import, always local
            if node.module:
                names.add(node.module.split(".")[0])
    return names


def check_stdlib_only() -> Check:
    stdlib = set(getattr(sys, "stdlib_module_names", ())) | set(sys.builtin_module_names)
    py_files = list(_iter_py_files(ROOT))
    local = _local_module_names(py_files)
    violations: list[str] = []
    for path in py_files:
        rel = os.path.relpath(path, ROOT)
        try:
            imported = _top_level_imports(path)
        except SyntaxError as exc:
            violations.append(f"{rel}: could not parse ({exc})")
            continue
        for name in sorted(imported):
            if name == "__future__" or name in stdlib or name in local:
                continue
            violations.append(f"{rel}: imports '{name}'")
    if violations:
        return Check("stdlib_only", False, "; ".join(violations))
    return Check(
        "stdlib_only",
        True,
        f"no third-party imports in {len(py_files)} .py file(s)",
    )


def run_checks() -> list[Check]:
    return [
        check_python_version(),
        check_git_repo(),
        check_git_branch(),
        check_env_file(),
        check_logs_dir(),
        check_stdlib_only(),
    ]


def _print_table(checks: list[Check]) -> None:
    rows = [("STATUS", "CHECK", "DETAIL")]
    for c in checks:
        rows.append(("PASS" if c.passed else "FAIL", c.name, c.detail))
    widths = [max(len(r[i]) for r in rows) for i in range(3)]
    for i, row in enumerate(rows):
        line = "  ".join(cell.ljust(widths[j]) for j, cell in enumerate(row))
        print(line)
        if i == 0:
            print("  ".join("-" * w for w in widths))


def main(argv: list[str]) -> int:
    checks = run_checks()
    if "--json" in argv:
        print(json.dumps([asdict(c) for c in checks], indent=2))
    else:
        _print_table(checks)
    return 0 if all(c.passed for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
