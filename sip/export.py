"""Seed export: turn recorded owner decisions into a revised seed and acceptance examples.

The completion criterion for Week 5 is that an exported seed contains only confirmed decisions, so
the clarification text is a **pure deterministic function of the decision record** — no model call,
no paraphrase, no inference. `verify_export` re-derives the text from the record and reports any
line that does not come from a decision, which is what makes the criterion checkable rather than
asserted.
"""

import json
from pathlib import Path

from .owner import STATUS, render_example

ROOT = Path(__file__).resolve().parent.parent
CONDITIONS = ("original", "question_only", "counterexample")
HEADER = "Clarifications confirmed by the specification owner:"


def clarification_line(interaction):
    """The one sentence an interaction licenses. Only the interaction's own fields are used."""
    if not interaction["decided"]:
        return None
    if interaction["form"] == "question":
        return f'Asked "{interaction["asked"]}" — owner answered: {interaction["answer"]}'
    return (f'{render_example(interaction["example"])} The owner ruled: '
            f'{interaction["verdict"]}. Reason: {interaction["reasoning"]}')


def clarifications(record):
    """Every clarification the record licenses, each tagged with the interaction it came from."""
    lines = []
    for index, interaction in enumerate(record["interactions"]):
        text = clarification_line(interaction)
        if text:
            lines.append({"from_interaction": index, "form": interaction["form"], "text": text,
                          "call_digest": interaction["provenance"]["digest"]})
    return lines


def revised_seed_text(seed_text, lines):
    if not lines:
        return seed_text
    bullets = "\n".join(f"- {line['text']}" for line in lines)
    return f"{seed_text}\n\n{HEADER}\n{bullets}"


def _example_key(example):
    return json.dumps({"state": example["state"], "request": example["request"]}, sort_keys=True)


def acceptance_examples(record, public_examples):
    """Examples shipped with the revised seed.

    Public examples are safe in every condition: all supported readings agree on them. A decided
    counterexample becomes an acceptance example only in the counterexample condition, because only
    there did the owner actually rule on that input.
    """
    examples = [{"source": "public_example", **example} for example in public_examples]
    seen = {_example_key(example) for example in examples}
    for index, interaction in enumerate(record["interactions"]):
        if interaction["form"] != "counterexample" or not interaction["decided"]:
            continue
        candidate = {"source": f"owner_decision:{index}",
                     "state": interaction["example"]["state"],
                     "request": interaction["example"]["request"],
                     "expected": interaction["verdict"],
                     "why": "owner ruling recorded during clarification"}
        key = _example_key(candidate)
        if key in seen:          # the same booking ruled on twice earns one acceptance example
            continue
        seen.add(key)
        examples.append(candidate)
    return examples


def export_seed(case, record, public_examples):
    """Build the export for one case under one condition."""
    if record["condition"] not in CONDITIONS:
        raise ValueError(f"unknown condition {record['condition']!r}")
    lines = [] if record["condition"] == "original" else clarifications(record)
    examples = ([{"source": "public_example", **example} for example in public_examples]
                if record["condition"] == "original" else acceptance_examples(record, public_examples))
    revised = revised_seed_text(case["seed_text"], lines)
    return {
        "case_id": case["case_id"], "seed_version": case["version"],
        "condition": record["condition"], "owner_status": STATUS,
        "seed_text": case["seed_text"], "revised_seed_text": revised,
        "clarifications": lines, "acceptance_examples": examples,
        "interactions_used": record["interactions_used"],
        "unanswered": len(record["unanswered"]),
        "added_chars": len(revised) - len(case["seed_text"]),
    }


def verify_export(export, case, record):
    """Findings that would mean the export carries something the owner did not confirm."""
    findings = []
    if not export["revised_seed_text"].startswith(case["seed_text"]):
        findings.append("revised seed does not begin with the original seed text")
    expected = [] if record["condition"] == "original" else clarifications(record)
    if export["clarifications"] != expected:
        findings.append("clarifications do not match the decision record")
    if export["revised_seed_text"] != revised_seed_text(case["seed_text"], expected):
        findings.append("revised seed text is not the record's clarifications applied to the seed")

    licensed = {line["text"] for line in expected}
    body = export["revised_seed_text"][len(case["seed_text"]):].strip()
    for raw in body.splitlines():
        line = raw.strip()
        if line in ("", HEADER):
            continue
        if not line.startswith("- ") or line[2:] not in licensed:
            findings.append(f"unlicensed line in revised seed: {line[:80]!r}")

    decided_inputs = [json.dumps(i["example"], sort_keys=True) for i in record["interactions"]
                      if i["form"] == "counterexample" and i["decided"]]
    for example in export["acceptance_examples"]:
        if example["source"] == "public_example":
            continue
        if json.dumps({"state": example["state"], "request": example["request"]},
                      sort_keys=True) not in decided_inputs:
            findings.append(f"acceptance example {example['source']} has no owner ruling")
    if record["condition"] == "original" and (export["clarifications"] or export["added_chars"]):
        findings.append("original condition must carry no clarifications")

    keys = [_example_key(example) for example in export["acceptance_examples"]]
    if len(keys) != len(set(keys)):
        findings.append("acceptance examples contain the same input more than once")
    return findings


def write_export(export, *, root=ROOT, directory="seeds"):
    path = Path(root) / directory / export["condition"] / f"{export['case_id']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(export, indent=2) + "\n")
    return path
