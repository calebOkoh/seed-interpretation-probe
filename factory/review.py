"""The factory's review worker: repository invariants checked before anything is committed.

These are the rules the study depends on and that a passing unit test would not notice. A finding
blocks the commit; the feature's own tests are run separately by the pipeline.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SECRET = re.compile(r"sk-ant-[A-Za-z0-9_\-]{10,}")
PROTECTED_DIR = "cases/protected"
# Modules allowed to name the protected final-evaluation cases. Everything else must not see them.
# Declaring a file here is the audit trail: it says someone decided this file may refer to them.
# The Week 5 tests appear because they assert the path is *absent* from what the model is shown.
# `factory/review.py` is here because it is the file that defines the path it looks for.
PROTECTED_READERS = {"sip/evaluation.py", "sip/freeze.py", "factory/weeks/week09.py",
                     "tests/test_week09.py", "tests/test_week05.py", "factory/review.py"}


def _text(path):
    try:
        return path.read_text()
    except (UnicodeDecodeError, OSError):
        return ""


def check_no_secrets(paths, root=ROOT):
    """No API key may ever enter a commit, in any file."""
    findings = []
    for rel in paths:
        if rel == ".env" or rel.endswith("/.env"):
            findings.append(f"{rel}: .env must never be committed")
        elif SECRET.search(_text(Path(root) / rel)):
            findings.append(f"{rel}: looks like it contains an API key")
    return findings


def check_json_parses(paths, root=ROOT):
    """Every committed JSON artifact must parse; a half-written artifact is not evidence."""
    findings = []
    for rel in paths:
        if rel.endswith(".json"):
            try:
                json.loads((Path(root) / rel).read_text())
            except (json.JSONDecodeError, OSError) as exc:
                findings.append(f"{rel}: invalid JSON ({exc})")
    return findings


def check_model_artifacts_are_traceable(paths, root=ROOT):
    """Any artifact claiming a model backend must name a prompt-log record that exists.

    This is what stops an artifact from asserting provenance it cannot evidence.
    """
    findings = []
    logged = {path.name for path in (Path(root) / "logs" / "prompt_runs").glob("*.json")}
    for rel in paths:
        if not rel.endswith(".json"):
            continue
        try:
            data = json.loads((Path(root) / rel).read_text())
        except (json.JSONDecodeError, OSError):
            continue
        for stamp in _provenance_stamps(data):
            digest = stamp.get("digest")
            if not digest:
                findings.append(f"{rel}: provenance without a call digest")
            elif not any(name.endswith(f"-{digest}.json") for name in logged):
                findings.append(f"{rel}: provenance digest {digest} has no prompt-log record")
    return findings


def _provenance_stamps(node):
    """Yield every `provenance` object anywhere in a JSON artifact."""
    if isinstance(node, dict):
        stamp = node.get("provenance")
        if isinstance(stamp, dict) and stamp.get("backend"):
            yield stamp
        for value in node.values():
            yield from _provenance_stamps(value)
    elif isinstance(node, list):
        for value in node:
            yield from _provenance_stamps(value)


def check_protected_cases_not_read(paths, root=ROOT):
    """Only the final-evaluation modules may reference cases/protected."""
    findings = []
    for rel in paths:
        if not rel.endswith(".py") or rel in PROTECTED_READERS:
            continue
        if PROTECTED_DIR in _text(Path(root) / rel):
            findings.append(f"{rel}: references {PROTECTED_DIR} but is not a declared reader")
    return findings


def check_scope(paths, declared):
    """Nothing may be committed that the feature did not declare — keeps one commit per feature."""
    allowed = tuple(declared)
    return [f"{rel}: staged but outside the feature's declared paths {list(allowed)}"
            for rel in paths if not any(rel == item or rel.startswith(item.rstrip("/") + "/")
                                        for item in allowed)]


CHECKS = (check_no_secrets, check_json_parses, check_model_artifacts_are_traceable,
          check_protected_cases_not_read)


def review(paths, declared, root=ROOT):
    """Run every invariant over the staged paths. Returns a list of findings (empty == pass)."""
    findings = [finding for check in CHECKS for finding in check(paths, root=root)]
    return findings + check_scope(paths, declared)
