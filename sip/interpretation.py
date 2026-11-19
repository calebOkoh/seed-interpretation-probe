"""Interpretation schema: structured alternatives grounded in source excerpts of the seed."""

from .rules import check_params

REQUIRED = ("id", "label", "source_excerpt", "rule")


def _norm(text):
    return " ".join(text.lower().split())


def validate_interpretation_set(case, interp):
    """Validate an interpretation set against its case.

    Returns (labeled_alternatives, errors). Each alternative gets a `support` label:
    'supported' when its excerpt appears verbatim in the seed and its rule is executable,
    otherwise 'unsupported' with `support_reasons`. Structural problems go in `errors`.
    """
    errors = []
    if interp.get("case_id") != case["case_id"]:
        errors.append(f"case_id mismatch: {interp.get('case_id')} != {case['case_id']}")
    if interp.get("seed_version") != case["version"]:
        errors.append(f"seed_version {interp.get('seed_version')} != case version {case['version']}")
    alts = interp.get("alternatives", [])
    ids = [a.get("id") for a in alts]
    if len(set(ids)) != len(ids):
        errors.append("duplicate alternative ids")

    labeled = []
    for alt in alts:
        missing = [k for k in REQUIRED if k not in alt]
        if missing:
            errors.append(f"{alt.get('id', '?')}: missing {missing}")
            continue
        reasons = []
        if _norm(alt["source_excerpt"]) not in _norm(case["seed_text"]):
            reasons.append("source excerpt not found in seed text")
        reasons += [f"rule: {p}" for p in check_params(alt["rule"].get("template"), alt["rule"].get("params", {}))]
        labeled.append({**alt, "support": "unsupported" if reasons else "supported", "support_reasons": reasons})

    if sum(a["support"] == "supported" for a in labeled) < 2:
        errors.append("fewer than two supported alternatives; no ambiguity to probe")
    return labeled, errors
