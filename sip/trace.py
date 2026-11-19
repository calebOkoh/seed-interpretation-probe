"""Build traces from seed passage to differing outputs for all development cases.

Usage: python -m sip.trace   (writes outputs/traces/*.json and outputs/trace_report.md)
"""

import json
from pathlib import Path

from .counterexample import generate_all
from .interpretation import validate_interpretation_set

ROOT = Path(__file__).resolve().parent.parent


def hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def describe(b):
    days = f"day {b['day']}" + (f"-{b['end_day']}" if "end_day" in b else "")
    return f"{b['resource']} {days} {hhmm(b['start'])}-{hhmm(b['end'])} party {b['party']}"


def build_trace(case, interp):
    labeled, errors = validate_interpretation_set(case, interp)
    return {
        "case_id": case["case_id"], "seed_version": case["version"], "seed_text": case["seed_text"],
        "ambiguity": interp["ambiguity"], "schema_errors": errors, "alternatives": labeled,
        "counterexamples": [] if errors else generate_all(case, labeled),
    }


def render(trace):
    lines = [f"## {trace['case_id']} (seed v{trace['seed_version']})", "", f"> {trace['seed_text']}", "",
             f"**Ambiguity:** {trace['ambiguity']}", ""]
    for a in trace["alternatives"]:
        tag = "SUPPORTED" if a["support"] == "supported" else "UNSUPPORTED (" + "; ".join(a["support_reasons"]) + ")"
        lines.append(f"- **{a['id']}** {a['label']} — excerpt: \"{a['source_excerpt']}\" — "
                     f"`{a['rule']['template']} {json.dumps(a['rule']['params'])}` — {tag}")
    lines.append("")
    for c in trace["counterexamples"]:
        if c["example"] is None:
            lines.append(f"- {c['pair'][0]} vs {c['pair'][1]}: no distinguishing input found ({c['tried']} tried)")
            continue
        ex = c["example"]
        existing = "; ".join(describe(b) for b in ex["state"]["bookings"]) or "none"
        outs = ", ".join(f"{k} → {v}" for k, v in c["outputs"].items())
        lines.append(f"- {c['pair'][0]} vs {c['pair'][1]}: existing [{existing}], request [{describe(ex['request'])}] "
                     f"⇒ {outs} (candidate #{c['tried']}, {c['rejected']} nondistinguishing rejected)")
    return "\n".join(lines) + "\n"


def main():
    out = ROOT / "outputs" / "traces"
    out.mkdir(parents=True, exist_ok=True)
    report = ["# Week 4 trace report: seed passage → alternatives → differing outputs", ""]
    for path in sorted((ROOT / "cases" / "development").glob("*.json")):
        case = json.loads(path.read_text())
        interp = json.loads((ROOT / "interpretations" / path.name).read_text())
        trace = build_trace(case, interp)
        (out / path.name).write_text(json.dumps(trace, indent=2) + "\n")
        report.append(render(trace))
        print(f"{case['case_id']}: {len(trace['counterexamples'])} pair(s), errors={trace['schema_errors']}")
    (ROOT / "outputs" / "trace_report.md").write_text("\n".join(report))


if __name__ == "__main__":
    main()
