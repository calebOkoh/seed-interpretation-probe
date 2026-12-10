"""Pilot both clarification workflows on the development cases (Week 5).

Standard library only, offline. Runs the question-only and counterexample-assisted
workflows over the four development cases under identical limits, exports the revised
seeds, inspects them against the Week 5 completion criterion, and compares added facts
across the two workflows.

Owner answers are simulated from cases/development/decisions.json while the real rulings
are deferred; every artifact produced here is stamped `simulated_owner: true`.

Usage:  python3 -m sip.pilot
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from sip.counterexample import Counterexample, generate
from sip.decisions import (
    ABSTAINED,
    CONFIRMED,
    Decision,
    DecisionLog,
    Question,
    load_owner_answers,
)
from sip.export import added_facts, export_seed, inspect_export
from sip.interpret import development_cases, interpret_case

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "week05"

QUESTION_LIMIT = 3  # proposal, owner approval pending (docs/week02/conditions_and_metrics.md)

CONDITIONS = ("question_only", "counterexample")


def question_text(case: dict, ambiguity: dict) -> str:
    """Identical wording in both clarified conditions; only the attachment differs."""
    return (
        f"In {case['id']} the wording \"{ambiguity['excerpt']}\" can be read two ways. "
        f"(a) {ambiguity['interpretation_a']} (b) {ambiguity['interpretation_b']} "
        "Which behavior do you intend?"
    )


def run_case(case: dict, condition: str, answers: dict) -> dict:
    log = DecisionLog(condition=condition)
    rejected = []

    for ambiguity, (a, b) in zip(case["ambiguities"], interpret_case(case)):
        if len(log.questions) >= QUESTION_LIMIT:
            break
        attachment = None
        if condition == "counterexample":
            result = generate(a, b)
            if isinstance(result, Counterexample):
                attachment = result.to_dict()
            else:
                rejected.append(result.to_dict())
        log.ask(Question(case["id"], ambiguity["id"], question_text(case, ambiguity), attachment))

        answer = answers["answers"].get(case["id"], {}).get(ambiguity["id"])
        if answer is None:
            continue
        log.record(
            Decision(
                case_id=case["id"],
                ambiguity_id=ambiguity["id"],
                status=answer["status"],
                chosen=answer.get("chosen"),
                statement=answer.get("statement", ""),
                asked_with_counterexample=attachment is not None,
            )
        )

    export = export_seed(case, log)
    return {
        "case_id": case["id"],
        "condition": condition,
        "decision_log": log.to_dict(),
        "export": export,
        "inspection": inspect_export(export, case, log),
        "rejected_counterexamples": rejected,
        "added_facts": added_facts(export),
    }


def main() -> int:
    answers = load_owner_answers()
    cases = development_cases()
    records = [run_case(c, cond, answers) for cond in CONDITIONS for c in cases]

    by_condition = {
        cond: {
            "added_facts": sum(r["added_facts"] for r in records if r["condition"] == cond),
            "interactions": sum(r["decision_log"]["interactions"] for r in records if r["condition"] == cond),
            "unanswered": sum(r["decision_log"]["unanswered_count"] for r in records if r["condition"] == cond),
            "counterexamples_attached": sum(
                1 for r in records if r["condition"] == cond
                for q in r["decision_log"]["questions"] if q["counterexample"]
            ),
        }
        for cond in CONDITIONS
    }

    unequal = []
    q, c = by_condition["question_only"], by_condition["counterexample"]
    if q["interactions"] != c["interactions"]:
        unequal.append("interaction counts differ between conditions")
    for cond in CONDITIONS:
        for r in records:
            if r["condition"] == cond:
                for text in (r["export"]["revised_seed"],):
                    if "FINAL-" in text or "protected" in text:
                        unequal.append(f"{r['case_id']}: possible leakage of evaluation material")

    failed = [r["inspection"] for r in records if not r["inspection"]["only_confirmed_decisions"]]

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "simulated_owner": True,
        "question_limit": QUESTION_LIMIT,
        "cases": [c["id"] for c in cases],
        "by_condition": by_condition,
        "added_facts_identical_across_workflows": q["added_facts"] == c["added_facts"],
        "unequal_assistance": unequal,
        "unanswered_questions": q["unanswered"] + c["unanswered"],
        "exports_containing_only_confirmed_decisions": not failed,
        "inspection_failures": failed,
    }

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "pilot_records.json").write_text(
        json.dumps({"summary": summary, "records": records}, indent=2) + "\n", encoding="utf-8"
    )
    for r in records:
        path = OUT / f"seed_{r['case_id']}_{r['condition']}.json"
        path.write_text(json.dumps(r["export"] | {"simulated_owner": True}, indent=2) + "\n",
                        encoding="utf-8")

    print(json.dumps(summary, indent=2))
    print(f"artifacts -> {OUT.relative_to(ROOT)}/ ({len(records) + 1} files)")
    return 0 if summary["exports_containing_only_confirmed_decisions"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
