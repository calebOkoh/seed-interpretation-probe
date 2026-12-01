"""Rule interpreter: executes interval, capacity and advance-window rule templates.

Times are minutes after midnight; days are integer offsets from `today` (day 0).
A booking is {"resource", "day", "start", "end", "party", optional "end_day"}.
"""

DAY = 1440

TEMPLATES = {
    "interval_overlap": {"mode": {"half_open", "closed"}, "buffer_min": int, "scope": {"per_resource", "global"}},
    "capacity": {"limit": int, "aggregation": {"peak_concurrent", "daily_total"}, "comparison": {"le", "lt"}},
    "advance_window": {"max_days": int, "anchor": {"start", "end"}, "inclusive": bool},
}


TEMPLATE_NOTES = {
    "interval_overlap": "a new booking clashes with an existing one. `mode` half_open treats "
                        "touching bookings as not overlapping, closed treats them as overlapping; "
                        "`buffer_min` is a required gap in minutes; `scope` is per_resource or global.",
    "capacity": "a limit on people. `limit` is the number; `aggregation` peak_concurrent counts "
                "people present at the same moment, daily_total counts everyone booked that day; "
                "`comparison` le means at most the limit, lt means strictly fewer.",
    "advance_window": "how far ahead a booking may be made. `max_days` is the window; `anchor` "
                      "start measures to the first day, end to the last day; `inclusive` true "
                      "means exactly max_days ahead is allowed.",
}


def describe_templates():
    """Human-readable template catalogue for prompts: names, meanings and permitted values."""
    lines = []
    for name, spec in TEMPLATES.items():
        params = ", ".join(
            f"{key}: one of {sorted(allowed)}" if isinstance(allowed, set) else f"{key}: {allowed.__name__}"
            for key, allowed in spec.items())
        lines.append(f"- `{name}` — {TEMPLATE_NOTES[name]}\n  params: {params}")
    return "\n".join(lines)


def check_params(template, params):
    """Return a list of problems with a rule template/params pair (empty if valid)."""
    if template not in TEMPLATES:
        return [f"unknown template '{template}'"]
    problems = []
    spec = TEMPLATES[template]
    for key, allowed in spec.items():
        if key not in params:
            problems.append(f"missing param '{key}'")
        elif isinstance(allowed, set) and params[key] not in allowed:
            problems.append(f"param '{key}'={params[key]!r} not in {sorted(allowed)}")
        elif isinstance(allowed, type) and type(params[key]) is not allowed:
            problems.append(f"param '{key}' must be {allowed.__name__}")
    problems += [f"unexpected param '{k}'" for k in params if k not in spec]
    return problems


def _span(b):
    return b["day"] * DAY + b["start"], b.get("end_day", b["day"]) * DAY + b["end"]


def _overlaps(a, b, mode, buffer):
    (s1, e1), (s2, e2) = _span(a), _span(b)
    if mode == "half_open":
        return s1 < e2 + buffer and s2 < e1 + buffer
    return s1 <= e2 + buffer and s2 <= e1 + buffer


def _interval_overlap(p, state, req):
    for b in state["bookings"]:
        if p["scope"] == "per_resource" and b["resource"] != req["resource"]:
            continue
        if _overlaps(b, req, p["mode"], p["buffer_min"]):
            return "reject"
    return "accept"


def _capacity(p, state, req):
    if p["aggregation"] == "daily_total":
        total = req["party"] + sum(b["party"] for b in state["bookings"] if b["day"] == req["day"])
    else:
        rs, re_ = _span(req)
        others = [b for b in state["bookings"] if _overlaps(b, req, "half_open", 0)]
        points = {rs} | {max(_span(b)[0], rs) for b in others}
        total = req["party"] + max(
            (sum(b["party"] for b in others if _span(b)[0] <= t < _span(b)[1]) for t in points), default=0
        )
    ok = total <= p["limit"] if p["comparison"] == "le" else total < p["limit"]
    return "accept" if ok else "reject"


def _advance_window(p, state, req):
    anchor = req["day"] if p["anchor"] == "start" else req.get("end_day", req["day"])
    ahead = anchor - state["today"]
    ok = ahead <= p["max_days"] if p["inclusive"] else ahead < p["max_days"]
    return "accept" if ok else "reject"


_RUNNERS = {"interval_overlap": _interval_overlap, "capacity": _capacity, "advance_window": _advance_window}


def decide(rule, state, request):
    """Execute one rule ({"template", "params"}) on a state and request -> 'accept' | 'reject'."""
    problems = check_params(rule["template"], rule["params"])
    if problems:
        raise ValueError("; ".join(problems))
    return _RUNNERS[rule["template"]](rule["params"], state, request)
