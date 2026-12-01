"""Intent-owner decision capture.

The handbook assigns the intent-owner role to the instructor. No instructor decision was obtainable
for this project, so a surrogate owner answers from the frozen persona in
`prompts/shared/owner-surrogate-system.md`. Every decision it gives is recorded as
`surrogate_confirmed` — never `confirmed` — so no downstream artifact can mistake it for a human
label.

Two interaction forms, one per study condition:

  `ask_question`        the ordinary clarification question (baseline). The owner answers in prose.
  `ask_counterexample`  a concrete booking on which two readings differ. The owner rules accept or
                        reject, which resolves to exactly one of the two readings.

Both forms are capped by the same budget (D1: three owner interactions per specification) and both
are answered by the same persona, so the conditions differ only in what the owner is shown.
"""

import json
from pathlib import Path

from . import prompts
from .rules import decide
from .trace import describe

ROOT = Path(__file__).resolve().parent.parent
INTERACTION_BUDGET = 3           # D1: max owner interactions per specification, both conditions
STATUS = "surrogate_confirmed"   # never "confirmed": no human owner ruled on these

QUESTION_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "decided": {"type": "boolean"},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
    },
    "required": ["answer", "decided", "confidence"],
    "additionalProperties": False,
}

VERDICT_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["accept", "reject", "undecided"]},
        "reasoning": {"type": "string"},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
    },
    "required": ["verdict", "reasoning", "confidence"],
    "additionalProperties": False,
}


def render_example(example):
    """Plain-English rendering of a booking request and the state it lands in."""
    existing = "; ".join(describe(b) for b in example["state"]["bookings"]) or "no existing bookings"
    return f"Existing: {existing}. Requested: {describe(example['request'])}."


def _system():
    return prompts.load("shared/owner-surrogate-system")


def ask_question(case, ambiguity, client, *, tag):
    """Baseline interaction: an ordinary clarification question, no example shown."""
    prompt, provenance = prompts.render("shared/owner-question", with_shared_instruction=False,
                                        seed_text=case["seed_text"], question=ambiguity)
    data, response = client.complete_json(prompt, tag=tag, schema=QUESTION_SCHEMA,
                                          system=_system(), max_tokens=800)
    return {"form": "question", "asked": ambiguity, "prompt_provenance": provenance,
            "answer": data["answer"], "decided": data["decided"], "confidence": data["confidence"],
            "resolves_to": None, "provenance": response.provenance()}


def ask_counterexample(case, pair, example, client, *, tag):
    """Treatment interaction: a concrete input on which the two readings disagree."""
    alt_a, alt_b = pair
    outcome_a = decide(alt_a["rule"], example["state"], example["request"])
    outcome_b = decide(alt_b["rule"], example["state"], example["request"])
    prompt, provenance = prompts.render(
        "shared/owner-counterexample", with_shared_instruction=False,
        seed_text=case["seed_text"], scenario=render_example(example),
        outcome_a=outcome_a, outcome_b=outcome_b)
    data, response = client.complete_json(prompt, tag=tag, schema=VERDICT_SCHEMA,
                                          system=_system(), max_tokens=800)
    verdict = data["verdict"]
    resolved = [alt["id"] for alt, outcome in ((alt_a, outcome_a), (alt_b, outcome_b))
                if outcome == verdict]
    return {"form": "counterexample", "pair": [alt_a["id"], alt_b["id"]], "example": example,
            "outcomes": {alt_a["id"]: outcome_a, alt_b["id"]: outcome_b},
            "prompt_provenance": provenance, "verdict": verdict, "reasoning": data["reasoning"],
            "confidence": data["confidence"], "decided": verdict != "undecided",
            "resolves_to": resolved[0] if len(resolved) == 1 else None,
            "eliminates": [alt["id"] for alt in (alt_a, alt_b) if alt["id"] not in resolved],
            "provenance": response.provenance()}


def write_json(payload, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path


def decision_record(case, condition, interactions):
    """One case's interactions under one condition, with the budget accounted for.

    Carries no wall-clock field: a decision record must be byte-identical when the same calls are
    replayed, so that re-running the week produces no spurious diff. When each call happened is in
    its `logs/prompt_runs/` record, reachable from the provenance digest.
    """
    return {
        "case_id": case["case_id"], "seed_version": case["version"], "condition": condition,
        "owner": "surrogate", "status": STATUS, "budget": INTERACTION_BUDGET,
        "interactions_used": len(interactions),
        "within_budget": len(interactions) <= INTERACTION_BUDGET,
        "unanswered": [i for i, record in enumerate(interactions) if not record["decided"]],
        "interactions": interactions,
    }
