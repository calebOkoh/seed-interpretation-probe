"""The worker pipeline: code -> validate/review -> commit, one pass per feature.

A Feature is one unit of work that earns exactly one commit. `build` is the code stage: it
produces the feature's artifacts (and is None for features whose product is source code only).
`tests` and the review invariants are the validate stage. Only if both pass does the commit stage
stage the feature's declared paths and write a single-line commit.
"""

import json
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import gitops, review

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Feature:
    """One commit's worth of work."""

    id: str
    summary: str                                   # the commit message: what the task did
    paths: tuple = ()                              # what this feature is allowed to commit
    tests: tuple = ()                              # unittest module paths proving it
    build: object = None                           # callable(Context) -> dict | None
    needs_live: bool = False                       # does the code stage call the model?


@dataclass
class Context:
    """What the code stage is given."""

    root: Path = ROOT
    live: bool = False                             # may the code stage make real model calls?
    backend: str = "api"                           # which LlmClient backend to use
    note: dict = field(default_factory=dict)       # build output recorded in the run log

    def client(self, **overrides):
        """An LlmClient for this run; replay-only unless the run was started with --live."""
        from sip.llm import LlmClient
        return LlmClient(self.backend, allow_live=self.live, **overrides)


class StageFailure(RuntimeError):
    """A stage refused to let the feature proceed."""

    def __init__(self, stage, findings):
        super().__init__(f"{stage}: " + "; ".join(findings[:6]))
        self.stage, self.findings = stage, findings


def run_tests(modules, root=ROOT):
    """Run the feature's unittest modules in a subprocess. Returns (ok, output)."""
    if not modules:
        return True, "no tests declared"
    done = subprocess.run([sys.executable, "-m", "unittest", *modules], cwd=str(root),
                          capture_output=True, text=True)
    return done.returncode == 0, (done.stderr or done.stdout).strip()


def run_feature(feature, context, *, root=ROOT, commit=True):
    """Take one feature through code -> validate -> commit. Returns a run record."""
    record = {"feature": feature.id, "summary": feature.summary, "stages": {},
              "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    # ---- code
    if feature.build is None:
        record["stages"]["code"] = {"status": "skipped", "detail": "source-authored feature"}
    else:
        replay = feature.needs_live and not context.live
        record["stages"]["code"] = {"status": "replay" if replay else "ran"}
        if replay:
            record["stages"]["code"]["detail"] = "model calls served from cache"
        record["stages"]["code"]["build"] = _build(feature, context, record)
    if record.get("status") == "failed":
        return record

    # ---- validate / review
    ok, output = run_tests(feature.tests, root=root)
    record["stages"]["validate"] = {"status": "pass" if ok else "fail",
                                    "tests": list(feature.tests), "output": output[-4000:]}
    if not ok:
        record["status"] = "failed"
        record["error"] = f"tests failed: {feature.tests}"
        return record

    staged = gitops.stage(feature.paths, root=root) if commit else []
    findings = review.review(staged, feature.paths, root=root)
    record["stages"]["review"] = {"status": "pass" if not findings else "fail",
                                  "staged": staged, "findings": findings}
    if findings:
        gitops.git("reset", "-q", root=root)
        record["status"] = "failed"
        record["error"] = f"review findings: {findings[:3]}"
        return record

    # ---- commit
    if not commit:
        record["stages"]["commit"] = {"status": "skipped", "detail": "dry run"}
    else:
        sha = gitops.commit(feature.summary, root=root)
        record["stages"]["commit"] = ({"status": "committed", "sha": sha} if sha else
                                      {"status": "nothing-to-commit"})
    record["status"] = "ok"
    return record


def _build(feature, context, record):
    try:
        return feature.build(context) or {}
    except Exception as exc:                                        # a build failure stops the week
        record["status"] = "failed"
        record["error"] = f"{type(exc).__name__}: {exc}"
        record["stages"]["code"]["status"] = "error"
        return {"error": str(exc)}


def write_run_log(week, records, *, root=ROOT):
    path = Path(root) / "logs" / "factory" / f"week-{week:02d}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"week": week, "features": records}, indent=2) + "\n")
    return path
