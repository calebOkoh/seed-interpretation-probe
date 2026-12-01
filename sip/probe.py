"""The probe: ask the model for a seed's consequential ambiguity and its plausible readings.

This is the one component the study pins to the Anthropic API (`LlmClient` backend `api`). The model
proposes; it never decides. Every proposal goes through the Week 4 validator before it is kept, so a
reading whose excerpt is not in the seed, or whose rule is not executable, is labeled `unsupported`
and excluded from counterexample generation rather than silently used.
"""

import json
from pathlib import Path

from . import prompts
from .interpretation import validate_interpretation_set
from .rules import TEMPLATES, describe_templates

ROOT = Path(__file__).resolve().parent.parent

SCHEMA = {
    "type": "object",
    "properties": {
        "ambiguity": {"type": "string"},
        "alternatives": {
            "type": "array",
            "minItems": 2,
            "maxItems": 4,
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "label": {"type": "string"},
                    "source_excerpt": {"type": "string"},
                    "rationale": {"type": "string"},
                    "rule": {
                        "type": "object",
                        "properties": {
                            "template": {"type": "string", "enum": sorted(TEMPLATES)},
                            "params": {"type": "object"},
                        },
                        "required": ["template", "params"],
                        "additionalProperties": False,
                    },
                },
                "required": ["id", "label", "source_excerpt", "rationale", "rule"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["ambiguity", "alternatives"],
    "additionalProperties": False,
}


def build_prompt(case):
    """The exact prompt sent for one case. The seed text is all the model is told about it."""
    return prompts.render("shared/probe-interpretations", with_shared_instruction=True,
                          case_id=case["case_id"], seed_version=case["version"],
                          seed_text=case["seed_text"], templates=describe_templates())


def probe_case(case, client):
    """Generate and validate an interpretation set for one case.

    Returns (interpretation, labeled_alternatives, errors). The interpretation is written in the
    Week 4 schema with a `provenance` stamp naming the call that produced it.
    """
    prompt, prompt_provenance = build_prompt(case)
    system = prompts.load("shared/probe-system")
    data, response = client.complete_json(prompt, tag=f"probe/{case['case_id']}", schema=SCHEMA,
                                          system=system)
    interpretation = {
        "case_id": case["case_id"],
        "seed_version": case["version"],
        "ambiguity": data["ambiguity"],
        "proposed_by": "probe (model-generated, validated by sip.interpretation)",
        "provenance": {**response.provenance(), **prompt_provenance},
        "alternatives": [{"id": alt["id"], "label": alt["label"],
                          "source_excerpt": alt["source_excerpt"], "rule": alt["rule"],
                          "rationale": alt["rationale"]} for alt in data["alternatives"]],
    }
    labeled, errors = validate_interpretation_set(case, interpretation)
    return interpretation, labeled, errors


def load_case(case_id, *, root=ROOT, split="development"):
    return json.loads((Path(root) / "cases" / split / f"{case_id}.json").read_text())


def write_interpretation(interpretation, *, root=ROOT, directory="interpretations"):
    path = Path(root) / directory / f"{interpretation['case_id']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(interpretation, indent=2) + "\n")
    return path


def probe_all(case_ids, client, *, root=ROOT, split="development", directory="interpretations"):
    """Probe every case, keeping the model's own output and the validator's verdict side by side."""
    results = []
    for case_id in case_ids:
        case = load_case(case_id, root=root, split=split)
        interpretation, labeled, errors = probe_case(case, client)
        write_interpretation(interpretation, root=root, directory=directory)
        results.append({"case_id": case_id, "errors": errors,
                        "alternatives": len(labeled),
                        "supported": sum(a["support"] == "supported" for a in labeled),
                        "unsupported": [{"id": a["id"], "reasons": a["support_reasons"]}
                                        for a in labeled if a["support"] == "unsupported"],
                        "backend": interpretation["provenance"]["backend"],
                        "digest": interpretation["provenance"]["digest"]})
    return results
