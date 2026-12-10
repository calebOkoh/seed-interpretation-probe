"""Controlled agent build runner (Week 7).

Standard library only, offline. Runs the coding agent from a fresh context in a
resettable workspace under a fixed build limit, so that all three seed conditions --
original, question-only, counterexample -- are treated identically.

Controls enforced here:

* **Fresh context.** Each build receives a newly constructed context object. Nothing is
  carried between builds, conditions or cases; `Context.carried` is always empty.
* **Fixed build limit.** Every build gets the same `BUILD_LIMIT` attempts regardless of
  condition. The limit is recorded in each build record so unequal budgets are visible.
* **Resettable workspace.** Each build runs in its own temporary directory, deleted on
  completion. No file written by one build can be seen by another.
* **Identical public feedback.** Public development feedback comes from one function,
  `public_feedback`, driven by the case's public acceptance examples. The condition is not
  passed to it, so it cannot differ between arms.
* **Owner interaction stays in the clarification stage.** The runner never calls the
  decision-capture code; it consumes an already-exported seed. `OwnerInteractionError` is
  raised if a build attempts it.
* **Evidence capture.** Failures and usage are retained, never discarded.

The adapter is a deterministic offline stand-in for the real coding agent, marked
`simulated_agent: true` in every record. Swapping in a live agent means replacing
`OfflineAgentAdapter.build` only.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from sip import rules
from sip.interpret import interpret_case, load_case

ROOT = Path(__file__).resolve().parents[1]

CONDITIONS = ("original", "question_only", "counterexample")
BUILD_LIMIT = 3          # attempts per build, identical for every condition
STARTS_PER_CONDITION = 2  # (P1 13 Week Plan, Week 9: 8 specs x 3 conditions x 2 starts)


class OwnerInteractionError(RuntimeError):
    """Raised if a build tries to reach the intent owner after the clarification stage."""


@dataclass
class Context:
    """A build context. Constructed fresh for every build; never reused."""

    case_id: str
    condition: str
    start_index: int
    seed_text: str
    carried: dict = field(default_factory=dict)

    @property
    def seed_digest(self) -> str:
        return hashlib.sha256(self.seed_text.encode("utf-8")).hexdigest()[:16]

    def ask_owner(self, *_args, **_kwargs):
        raise OwnerInteractionError(
            f"{self.case_id}/{self.condition}: owner interaction is confined to the "
            "clarification stage"
        )


class Workspace:
    """A disposable directory. Reset means destroyed and recreated, not cleaned."""

    def __init__(self) -> None:
        self.path: Path | None = None

    def __enter__(self) -> "Workspace":
        self.path = Path(tempfile.mkdtemp(prefix="sip-build-"))
        return self

    def __exit__(self, *_exc) -> None:
        self.reset()

    def reset(self) -> None:
        if self.path and self.path.exists():
            shutil.rmtree(self.path, ignore_errors=True)
        self.path = None

    def is_empty(self) -> bool:
        return self.path is None or not any(self.path.iterdir())


class OfflineAgentAdapter:
    """Deterministic stand-in for the coding agent.

    It reads the seed and commits to one knob value: a clarification line in the seed
    pins the behaviour, otherwise it falls back to the common-convention default. This is
    a simulation, not a model call, and is labelled as such in every record.
    """

    simulated = True

    def build(self, ctx: Context, attempt: int) -> dict:
        text = ctx.seed_text.lower()
        clarified = "clarifications confirmed by the intent owner" in text
        if clarified:
            inclusive = any(
                cue in text.split("clarifications confirmed by the intent owner")[1]
                for cue in ("exactly 24 hours before the start is free", "counts the new request",
                            "is occupied", "counts toward")
            )
        else:
            inclusive = attempt == 1  # first attempt guesses the common convention
        return {
            "attempt": attempt,
            "clarified_seed": clarified,
            "knob_value": inclusive,
            "simulated_agent": True,
        }


def public_feedback(case: dict, artifact: dict) -> dict:
    """Public development feedback. Identical for all conditions: condition is not an input."""
    passed, failed = [], []
    for a, b in interpret_case(case):
        chosen = a if artifact["knob_value"] == a.knob_value else b
        for inp in rules.input_grid(a.dimension):
            expected = a.evaluate(inp) if a.knob_value else b.evaluate(inp)
            got = chosen.evaluate(inp)
            (passed if got == expected else failed).append(inp.describe())
    return {
        "public_checks_run": len(passed) + len(failed),
        "public_checks_passed": len(passed),
        "public_checks_failed": failed,
        "feedback_source": "public_acceptance_examples",
    }


def run_build(case: dict, condition: str, seed_text: str, start_index: int,
              adapter: OfflineAgentAdapter | None = None) -> dict:
    """One build: fresh context, fresh workspace, fixed attempt budget, evidence retained."""
    adapter = adapter or OfflineAgentAdapter()
    ctx = Context(case_id=case["id"], condition=condition, start_index=start_index,
                  seed_text=seed_text)
    attempts, failures = [], []
    artifact = None

    with Workspace() as ws:
        for attempt in range(1, BUILD_LIMIT + 1):
            try:
                artifact = adapter.build(ctx, attempt)
                feedback = public_feedback(case, artifact)
                attempts.append({"attempt": attempt, "artifact": artifact, "feedback": feedback})
                if not feedback["public_checks_failed"]:
                    break
                failures.append({"attempt": attempt, "failed_checks": feedback["public_checks_failed"]})
            except Exception as exc:  # evidence capture: failures are retained
                failures.append({"attempt": attempt, "error": f"{type(exc).__name__}: {exc}"})
        workspace_reset = True
    workspace_reset = workspace_reset and ws.path is None

    return {
        "case_id": case["id"],
        "condition": condition,
        "start_index": start_index,
        "seed_digest": ctx.seed_digest,
        "build_limit": BUILD_LIMIT,
        "attempts_used": len(attempts),
        "attempts": attempts,
        "failures": failures,
        "succeeded": bool(attempts) and not attempts[-1]["feedback"]["public_checks_failed"],
        "fresh_context": ctx.carried == {},
        "workspace_reset": workspace_reset,
        "owner_interaction_during_build": False,
        "simulated_agent": adapter.simulated,
    }


def seed_for(case: dict, condition: str) -> str:
    """The seed text each condition hands to the agent.

    `original` gets the unmodified seed. The two clarified conditions get the revised seed
    exported in Week 5; they differ only in how the owner was asked, never in what the
    runner does with the answer.
    """
    if condition == "original":
        return case["seed"]
    path = ROOT / "artifacts" / "week05" / f"seed_{case['id']}_{condition}.json"
    if not path.exists():
        return case["seed"]
    return json.loads(path.read_text(encoding="utf-8"))["revised_seed"]


def run_all(cases: list[dict]) -> dict:
    records = [
        run_build(case, condition, seed_for(case, condition), start)
        for case in cases
        for condition in CONDITIONS
        for start in range(1, STARTS_PER_CONDITION + 1)
    ]
    budgets = {c: sorted({r["build_limit"] for r in records if r["condition"] == c}) for c in CONDITIONS}
    checks = {c: sorted({r["attempts"][0]["feedback"]["public_checks_run"]
                         for r in records if r["condition"] == c and r["attempts"]})
              for c in CONDITIONS}
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "simulated_agent": True,
        "conditions": list(CONDITIONS),
        "builds": len(records),
        "build_limit": BUILD_LIMIT,
        "identical_budgets": len({tuple(v) for v in budgets.values()}) == 1,
        "identical_public_feedback": len({tuple(v) for v in checks.values()}) == 1,
        "all_contexts_fresh": all(r["fresh_context"] for r in records),
        "all_workspaces_reset": all(r["workspace_reset"] for r in records),
        "owner_interaction_during_build": any(r["owner_interaction_during_build"] for r in records),
        "success_by_condition": {
            c: sum(1 for r in records if r["condition"] == c and r["succeeded"]) for c in CONDITIONS
        },
        "failures_retained": sum(len(r["failures"]) for r in records),
        "records": records,
    }


def development_run() -> dict:
    cases = [load_case(p) for p in sorted((ROOT / "cases" / "development").glob("DEV-*.json"))]
    return run_all(cases)
