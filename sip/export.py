"""Revised seed export and inspection (Week 5).

Standard library only, offline. Exports a revised seed built from the original seed plus
the owner's confirmed decisions -- and nothing else.

Completion criterion for this week: "Exported seeds contain only confirmed decisions"
(P1 13 Week Plan, Week 5). `inspect_export` performs that inspection over an exported
artifact and returns the findings, so the check is run against the actual output rather
than asserted.
"""

from __future__ import annotations

import json
from pathlib import Path

from sip.decisions import DecisionLog

ROOT = Path(__file__).resolve().parents[1]


def export_seed(case: dict, log: DecisionLog) -> dict:
    """Build the revised seed artifact for one case under one condition.

    The revised seed is the original wording plus one clarification line per *confirmed*
    decision. Abstentions and unasked ambiguities are carried as `unresolved`, visible but
    not turned into requirements.
    """
    confirmed = log.confirmed
    clarifications = [
        {"ambiguity_id": d.ambiguity_id, "statement": d.statement, "source": d.source}
        for d in confirmed
    ]
    answered = {d.ambiguity_id for d in confirmed}
    unresolved = [
        {"ambiguity_id": a["id"], "excerpt": a["excerpt"], "reason": _reason(log, a["id"])}
        for a in case.get("ambiguities", [])
        if a["id"] not in answered
    ]
    revised_text = case["seed"]
    if clarifications:
        revised_text += "\n\nClarifications confirmed by the intent owner:\n" + "\n".join(
            f"- {c['statement']}" for c in clarifications
        )

    return {
        "case_id": case["id"],
        "case_version": case["version"],
        "condition": log.condition,
        "original_seed": case["seed"],
        "revised_seed": revised_text,
        "clarifications": clarifications,
        "unresolved": unresolved,
        "public_acceptance_examples": _public_examples(case, answered),
        "interactions_used": len(log.questions),
    }


def _reason(log: DecisionLog, ambiguity_id: str) -> str:
    for d in log.decisions:
        if d.ambiguity_id == ambiguity_id:
            return d.status
    return "unasked"


def _public_examples(case: dict, answered: set[str]) -> list[dict]:
    """Public acceptance examples: only those whose supporting facts are settled.

    An example whose fact is still `owner_pending` and whose ambiguity the owner did not
    confirm is withheld, so the export cannot imply a decision that was never made.
    """
    facts = {f["id"]: f for f in case.get("intended_behavior", [])}
    kept = []
    for ex in case.get("public_acceptance_examples", []):
        sources = [facts.get(fid, {}) for fid in ex.get("derives_from", [])]
        pending = [
            f for f in sources
            if f.get("source") == "owner_pending"
            and not (set(f.get("resolves", [])) & answered)
        ]
        if not pending:
            kept.append(ex)
    return kept


def inspect_export(export: dict, case: dict, log: DecisionLog) -> dict:
    """Inspect an exported artifact against the Week 5 completion criterion."""
    findings: list[str] = []
    confirmed_statements = {d.statement for d in log.confirmed}

    for c in export["clarifications"]:
        if c["statement"] not in confirmed_statements:
            findings.append(
                f"{export['case_id']}/{c['ambiguity_id']}: clarification was not confirmed "
                "by the owner"
            )
        if c["source"] != "owner":
            findings.append(f"{export['case_id']}/{c['ambiguity_id']}: non-owner source")

    for d in log.unanswered:
        if any(c["ambiguity_id"] == d.ambiguity_id for c in export["clarifications"]):
            findings.append(
                f"{export['case_id']}/{d.ambiguity_id}: unanswered question appears as a "
                "clarification"
            )
        if not any(u["ambiguity_id"] == d.ambiguity_id for u in export["unresolved"]):
            findings.append(
                f"{export['case_id']}/{d.ambiguity_id}: unanswered question is not carried "
                "as unresolved"
            )

    if not export["revised_seed"].startswith(export["original_seed"]):
        findings.append(f"{export['case_id']}: original seed wording was altered")

    added = export["revised_seed"][len(export["original_seed"]):]
    for statement in confirmed_statements:
        if statement not in added:
            findings.append(f"{export['case_id']}: confirmed decision missing from revised seed")
    for line in added.splitlines():
        line = line.strip().lstrip("- ")
        if line and not line.startswith("Clarifications confirmed") and line not in confirmed_statements:
            findings.append(f"{export['case_id']}: unconfirmed text added to seed: {line!r}")

    return {
        "case_id": export["case_id"],
        "condition": export["condition"],
        "clarifications": len(export["clarifications"]),
        "unresolved": len(export["unresolved"]),
        "only_confirmed_decisions": not findings,
        "findings": findings,
    }


def added_facts(export: dict) -> int:
    """How many behavioral facts the clarification stage added to the seed."""
    return len(export["clarifications"])
