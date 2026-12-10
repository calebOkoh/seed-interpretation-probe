"""Human-readable case view (demo output).

Standard library only, offline. Renders, for each development case, the four things a
reader needs to follow the study in one screen:

    the seed  ->  the question  ->  the counterexample  ->  what got built

Everything shown is read from committed artifacts; nothing is recomputed here, so the
view cannot disagree with the evidence. Sources are printed in the footer of each case.

Protected material is never read: this module touches cases/development/ and the artifact
files only.
"""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "artifacts" / "week05" / "pilot_records.json"
LIVE = ROOT / "artifacts" / "week07" / "live_run.json"
DEV = ROOT / "cases" / "development"

WIDTH = 92
TICK, CROSS, DASH = "PASS", "FAIL", "  - "


def rule(char: str = "-") -> str:
    return char * WIDTH


def wrap(text: str, indent: str = "  ", width: int = WIDTH - 4) -> str:
    return "\n".join(textwrap.wrap(text, width=width, initial_indent=indent,
                                   subsequent_indent=indent))


def load(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def case_ids() -> list[str]:
    return [p.stem for p in sorted(DEV.glob("DEV-*.json"))]


def render_case(case_id: str) -> str:
    case = json.loads((DEV / f"{case_id}.json").read_text(encoding="utf-8"))
    pilot = load(PILOT)
    live = load(LIVE)
    ambiguity = case["ambiguities"][0]

    out: list[str] = []
    out.append(rule("="))
    out.append(f"{case['id']}   {case['title']}")
    out.append(f"{'':<4}{ambiguity['dimension']} ambiguity   ·   case version {case['version']}")
    out.append(rule("="))

    # ---- seed
    out.append("")
    out.append("SEED  (what the builder is given)")
    out.append(wrap(case["seed"]))
    out.append("")
    out.append(f"  ambiguous clause:  \"{ambiguity['excerpt']}\"")
    out.append(wrap(f"reading A — {ambiguity['interpretation_a']}", indent="  "))
    out.append(wrap(f"reading B — {ambiguity['interpretation_b']}", indent="  "))

    # ---- question and counterexample, from the pilot record
    record = None
    if pilot:
        record = next((r for r in pilot["records"]
                       if r["case_id"] == case_id and r["condition"] == "counterexample"), None)
    if record and record["decision_log"]["questions"]:
        question = record["decision_log"]["questions"][0]
        out.append("")
        out.append("QUESTION  (identical wording in both clarified conditions)")
        out.append(wrap(question["text"]))

        counterexample = question.get("counterexample")
        out.append("")
        out.append("COUNTEREXAMPLE  (attached in the counterexample condition only)")
        if counterexample:
            out.append(f"  input      {counterexample['input']}")
            out.append(f"  reading A  {str(counterexample['result_a']).upper()}")
            out.append(f"  reading B  {str(counterexample['result_b']).upper()}")
            out.append(f"  separates the two readings:  {counterexample['distinguishing']}")
        else:
            out.append("  none generated — the readings did not distinguish")

        # ---- decision and export numbers
        decisions = record["decision_log"]["decisions"]
        decision = decisions[0] if decisions else None
        out.append("")
        out.append("OWNER DECISION")
        if decision and decision["resolved"]:
            out.append(f"  status     confirmed, chose reading {decision['chosen'].upper()}")
            out.append(wrap(f"statement  {decision['statement']}", indent="  "))
        elif decision:
            out.append(f"  status     {decision['status']} — carried as unresolved, "
                       "no requirement added")
        else:
            out.append("  status     not answered")
        out.append(f"  simulated  {pilot['summary']['simulated_owner']}   "
                   f"(the instructor's rulings are still outstanding)")

        out.append("")
        out.append("CLARIFICATION NUMBERS")
        header = f"  {'condition':<16}{'interactions':>14}{'facts added':>14}{'unresolved':>12}{'counterexamples':>18}"
        out.append(header)
        for condition in ("question_only", "counterexample"):
            r = next((x for x in pilot["records"]
                      if x["case_id"] == case_id and x["condition"] == condition), None)
            if not r:
                continue
            attached = sum(1 for q in r["decision_log"]["questions"] if q["counterexample"])
            out.append(
                f"  {condition:<16}{r['decision_log']['interactions']:>14}"
                f"{r['added_facts']:>14}{r['decision_log']['unanswered_count']:>12}{attached:>18}"
            )

    # ---- build results
    if live:
        rows = [r for r in live["records"] if r["case_id"] == case_id]
        if rows:
            out.append("")
            out.append(f"BUILDS  (live coding agent · {live['model']} · limit "
                       f"{live['build_limit']} attempts)")
            out.append(f"  {'condition':<16}{'attempts':>9}{'public':>9}{'intended':>11}"
                       f"{'built':>9}{'match':>10}{'tokens':>9}")
            for r in rows:
                hidden = r["attempts"][-1]["hidden_boundary_check"] if r["attempts"] else {}
                public = f"{r['attempts'][-1]['public_checks_run'] - len(r['attempts'][-1]['public_checks_failed'])}" \
                         f"/{r['attempts'][-1]['public_checks_run']}" if r["attempts"] else "-"
                match = ("yes" if hidden.get("matches_owner_intent")
                         else ("no" if hidden.get("scored") else "unscored"))
                tokens = r["usage"]["input_tokens"] + r["usage"]["output_tokens"]
                out.append(
                    f"  {r['condition']:<16}{r['attempts_used']:>9}{public:>9}"
                    f"{str(hidden.get('intended', '-')):>11}{str(hidden.get('got', '-')):>9}"
                    f"{match:>10}{tokens:>9}"
                )

    out.append("")
    out.append(f"  sources: cases/development/{case_id}.json · "
               "artifacts/week05/pilot_records.json · artifacts/week07/live_run.json")
    out.append("")
    return "\n".join(out)


def render(selection: str = "all") -> str:
    ids = case_ids() if selection in ("all", "") else [selection.upper()]
    missing = [i for i in ids if not (DEV / f"{i}.json").exists()]
    if missing:
        return f"unknown case(s): {', '.join(missing)}. Available: {', '.join(case_ids())}"
    return "\n".join(render_case(i) for i in ids)
