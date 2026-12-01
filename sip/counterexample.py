"""Counterexample generator: search small input spaces for inputs on which two alternatives differ."""

import json
from itertools import combinations, product

from .rules import DAY, decide


def validate_example(case, example):
    """Return problems that make an example invalid (malformed input), empty if well-formed."""
    dom = case["domain"]
    state, req = example["state"], example["request"]
    problems = []
    if state.get("today") != dom["today"]:
        problems.append("state.today differs from case domain")
    for label, b in [("request", req)] + [(f"booking[{i}]", b) for i, b in enumerate(state.get("bookings", []))]:
        if b.get("resource") not in dom["resources"]:
            problems.append(f"{label}: unknown resource {b.get('resource')!r}")
        if not (0 <= b.get("start", -1) < DAY and 0 < b.get("end", -1) <= DAY):
            problems.append(f"{label}: time outside 00:00-24:00")
        start, end = b.get("day", 0) * DAY + b.get("start", 0), b.get("end_day", b.get("day", 0)) * DAY + b.get("end", 0)
        if end <= start:
            problems.append(f"{label}: end not after start")
        if b.get("party", 0) < 1:
            problems.append(f"{label}: party must be >= 1")
    if req.get("day", -1) < dom["today"]:
        problems.append("request: booking in the past")
    return problems


def check_counterexample(case, alt_a, alt_b, example):
    """Accept an example only if it is well-formed AND the two alternatives return different results."""
    problems = validate_example(case, example)
    if problems:
        return {"valid": False, "reason": "invalid", "problems": problems}
    out_a = decide(alt_a["rule"], example["state"], example["request"])
    out_b = decide(alt_b["rule"], example["state"], example["request"])
    if out_a == out_b:
        return {"valid": False, "reason": "nondistinguishing", "outputs": {alt_a["id"]: out_a, alt_b["id"]: out_b}}
    return {"valid": True, "outputs": {alt_a["id"]: out_a, alt_b["id"]: out_b}}


def _bk(resource, start, end, party=1, day=0, end_day=None):
    b = {"resource": resource, "day": day, "start": start, "end": end, "party": party}
    if end_day is not None:
        b["end_day"] = end_day
    return b


def candidates(case, templates):
    """Yield candidate examples, simplest first, for the given rule templates."""
    dom = case["domain"]
    res, today = dom["resources"], dom["today"]
    if {"interval_overlap"} & templates:
        for r, start, dur in product(res, range(540, 721, 15), (30, 60)):
            yield {"state": {"today": today, "bookings": [_bk(res[0], 600, 660, day=today)]},
                   "request": _bk(r, start, start + dur, day=today)}
    if {"capacity"} & templates:
        for a, b, rstart, party in product((10, 20, 30), (10, 20, 30), (570, 720), (5, 10, 20, 30)):
            yield {"state": {"today": today, "bookings": [_bk(res[0], 540, 600, a, today), _bk(res[0], 840, 900, b, today)]},
                   "request": _bk(res[0], rstart, rstart + 60, party, today)}
    if {"advance_window"} & templates:
        # Wide enough that each pair has several distinguishing inputs: one is spent asking the
        # owner and the rest are held back for independent reference-intent passes and tests.
        for day, span in product(range(today + 26, today + 35), (0, 1, 2, 3, 5)):
            yield {"state": {"today": today, "bookings": []},
                   "request": _bk(res[0], 540, 1020, 1, day, day + span if span else None)}


def generate(case, alt_a, alt_b):
    """Return the first (simplest) valid distinguishing example plus search statistics."""
    tried = rejected = 0
    for ex in candidates(case, {alt_a["rule"]["template"], alt_b["rule"]["template"]}):
        tried += 1
        verdict = check_counterexample(case, alt_a, alt_b, ex)
        if verdict["valid"]:
            return {"example": ex, "outputs": verdict["outputs"], "tried": tried, "rejected": rejected}
        rejected += 1
    return {"example": None, "outputs": None, "tried": tried, "rejected": rejected}


def distinguishing_examples(case, alt_a, alt_b, limit=5):
    """Up to `limit` distinct valid distinguishing examples, simplest first.

    Lets the study spend different inputs on different jobs: one to ask the owner, one to label the
    reference intent, and others held back for protected tests, so no input does two jobs at once.
    """
    found, seen = [], set()
    for ex in candidates(case, {alt_a["rule"]["template"], alt_b["rule"]["template"]}):
        key = json.dumps(ex, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        if check_counterexample(case, alt_a, alt_b, ex)["valid"]:
            found.append(ex)
            if len(found) == limit:
                break
    return found


def generate_all(case, labeled_alternatives):
    """Generate counterexamples for every pair of supported alternatives; unsupported ones are skipped."""
    supported = [a for a in labeled_alternatives if a["support"] == "supported"]
    return [{"pair": [a["id"], b["id"]], **generate(case, a, b)} for a, b in combinations(supported, 2)]
