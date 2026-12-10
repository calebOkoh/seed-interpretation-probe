"""Live coding-agent builds under the Week 7 controls.

Standard library only. Reuses the controls proven in `sip.runner` -- fresh context, fixed
build limit, resettable workspace, identical public feedback -- and swaps the offline
stand-in for the real coding agent in `sip.agent`.

Scoring is split in two, which is what makes the comparison meaningful:

* **Public checks** are the grid inputs on which both interpretations agree. They can be
  shown to the agent as development feedback without revealing which reading is intended,
  and they are identical across all three conditions.
* **The hidden boundary check** is the one input on which the interpretations differ. It is
  never shown to the agent. Success means the generated code matches the behavior the
  owner confirmed.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from sip import rules
from sip.interpret import interpret_case, load_case
from sip.runner import (
    BUILD_LIMIT,
    CONDITIONS,
    Context,
    Workspace,
    seed_for,
)

ROOT = Path(__file__).resolve().parents[1]

#: What the generated `decide` function receives and may return, per rule family.
CASE_SPECS = {
    "interval": {"keys": ["threshold_hours", "minutes_before_start"], "outputs": ["free", "fee"]},
    "capacity": {"keys": ["limit", "existing_overlapping"], "outputs": ["accept", "reject"]},
    "date": {"keys": ["window_days", "submitted_at", "use_at"], "outputs": ["accept", "reject"]},
    "occupancy": {"keys": ["start_day", "end_day", "counted_day"], "outputs": ["true", "false"]},
}


def as_payload(inp) -> dict:
    """Serialise a rule input into the dict the generated code receives."""
    return {
        k: (v.isoformat() if isinstance(v, datetime) else v) for k, v in asdict(inp).items()
    }


def split_checks(case: dict) -> tuple[list, list]:
    """(public, hidden): inputs where the two readings agree, and where they differ."""
    a, b = interpret_case(case)[0]
    public, hidden = [], []
    for inp in rules.input_grid(a.dimension):
        ra, rb = a.evaluate(inp), b.evaluate(inp)
        (public if ra == rb else hidden).append((inp, ra, rb))
    return public, hidden


def owner_knob(case_id: str) -> bool | None:
    """The knob value the owner confirmed, or None when the owner did not rule."""
    from sip.decisions import load_owner_answers

    answer = load_owner_answers()["answers"].get(case_id, {}).get("A1")
    if not answer or answer.get("status") != "confirmed":
        return None
    return answer["chosen"] == "a"


def score_generated(case: dict, decide) -> dict:
    """Run generated code against the public checks and the withheld boundary check."""
    a, b = interpret_case(case)[0]
    public, hidden = split_checks(case)
    failed_public: list[str] = []
    for inp, expected, _ in public:
        try:
            got = str(decide(as_payload(inp))).strip().lower()
        except Exception as exc:  # a crash is a failed check, retained as evidence
            failed_public.append(f"{inp.describe()} -> raised {type(exc).__name__}")
            continue
        if got != str(expected).lower():
            failed_public.append(
                f"{inp.describe()} -> got {got!r}, expected {str(expected).lower()!r}"
            )

    knob = owner_knob(case["id"])
    hidden_result: dict = {"scored": knob is not None and bool(hidden)}
    if knob is not None and hidden:
        inp, ra, rb = hidden[0]
        intended = str(ra if knob else rb).lower()
        try:
            got = str(decide(as_payload(inp))).strip().lower()
        except Exception as exc:
            got = f"error:{type(exc).__name__}"
        hidden_result |= {
            "input": inp.describe(),
            "intended": intended,
            "got": got,
            "matches_owner_intent": got == intended,
        }
    return {
        "public_checks_run": len(public),
        "public_checks_failed": failed_public,
        "hidden_boundary_check": hidden_result,
        "feedback_source": "public_checks_only",
    }


def run_live_build(case: dict, condition: str, seed_text: str, start_index: int, adapter) -> dict:
    """One build against the real coding agent, under the Week 7 controls."""
    from sip.agent import AgentCallError

    ctx = Context(case_id=case["id"], condition=condition, start_index=start_index,
                  seed_text=seed_text)
    a, _ = interpret_case(case)[0]
    spec = CASE_SPECS[a.dimension]
    attempts: list[dict] = []
    failures: list[dict] = []
    feedback = ""
    usage_total = {"input_tokens": 0, "output_tokens": 0}
    latency_total = 0.0
    workspace_existed = False

    with Workspace() as ws:
        workspace_existed = ws.path is not None
        for attempt in range(1, BUILD_LIMIT + 1):
            try:
                artifact = adapter.build(ctx, attempt, spec, feedback)
            except AgentCallError as exc:
                failures.append({"attempt": attempt, "error": str(exc)})
                continue
            usage = artifact.get("usage") or {}
            usage_total["input_tokens"] += usage.get("input_tokens") or 0
            usage_total["output_tokens"] += usage.get("output_tokens") or 0
            latency_total += artifact.get("latency_seconds") or 0.0
            result = score_generated(case, artifact["decide"])
            (ws.path / f"attempt_{attempt}.py").write_text(artifact["code"], encoding="utf-8")
            attempts.append({
                "attempt": attempt,
                "request_id": artifact.get("request_id"),
                "usage": usage,
                "latency_seconds": artifact.get("latency_seconds"),
                "public_checks_run": result["public_checks_run"],
                "public_checks_failed": result["public_checks_failed"],
                "hidden_boundary_check": result["hidden_boundary_check"],
                "code": artifact["code"],
            })
            if not result["public_checks_failed"]:
                break
            failures.append({"attempt": attempt,
                             "failed_checks": result["public_checks_failed"]})
            feedback = "\n".join(f"- {f}" for f in result["public_checks_failed"])

    final = attempts[-1] if attempts else None
    return {
        "case_id": case["id"],
        "condition": condition,
        "start_index": start_index,
        "seed_digest": ctx.seed_digest,
        "build_limit": BUILD_LIMIT,
        "attempts_used": len(attempts),
        "attempts": attempts,
        "failures": failures,
        "public_checks_passed": bool(final) and not final["public_checks_failed"],
        "matches_owner_intent": bool(final)
        and bool(final["hidden_boundary_check"].get("matches_owner_intent")),
        "scored": bool(final) and final["hidden_boundary_check"].get("scored", False),
        "usage": usage_total,
        "latency_seconds": round(latency_total, 3),
        "fresh_context": ctx.carried == {},
        "workspace_reset": workspace_existed and ws.path is None,
        "owner_interaction_during_build": False,
        "simulated_agent": False,
    }


def development_cases_live() -> list[dict]:
    return [load_case(p) for p in sorted((ROOT / "cases" / "development").glob("DEV-*.json"))]


def live_run(cases: list[dict] | None = None, starts: int = 1) -> dict:
    """Every condition against the real coding agent on the development cases."""
    from sip import agent
    from sip.agent import LiveAgentAdapter

    cases = cases or development_cases_live()
    adapter = LiveAgentAdapter()
    records = [
        run_live_build(case, condition, seed_for(case, condition), start, adapter)
        for case in cases
        for condition in CONDITIONS
        for start in range(1, starts + 1)
    ]
    scored = [r for r in records if r["scored"]]
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "simulated_agent": False,
        "model": agent.MODEL,
        "builds": len(records),
        "build_limit": BUILD_LIMIT,
        "identical_budgets": len({r["build_limit"] for r in records}) == 1,
        "identical_public_feedback": len(
            {r["attempts"][0]["public_checks_run"] for r in records if r["attempts"]}
        ) <= 1,
        "all_contexts_fresh": all(r["fresh_context"] for r in records),
        "all_workspaces_reset": all(r["workspace_reset"] for r in records),
        "public_pass_by_condition": {
            c: sum(1 for r in records if r["condition"] == c and r["public_checks_passed"])
            for c in CONDITIONS
        },
        "intent_match_by_condition": {
            c: sum(1 for r in scored if r["condition"] == c and r["matches_owner_intent"])
            for c in CONDITIONS
        },
        "scored_builds_by_condition": {
            c: sum(1 for r in scored if r["condition"] == c) for c in CONDITIONS
        },
        "failures_retained": sum(len(r["failures"]) for r in records),
        "usage": {
            "input_tokens": sum(r["usage"]["input_tokens"] for r in records),
            "output_tokens": sum(r["usage"]["output_tokens"] for r in records),
        },
        "latency_seconds": round(sum(r["latency_seconds"] for r in records), 1),
        "records": records,
    }
