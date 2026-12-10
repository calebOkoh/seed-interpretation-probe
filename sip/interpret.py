"""Structured alternative interpretations with source excerpts (Week 4).

Standard library only, offline. A case declares an ambiguity: the verbatim excerpt from
its seed and two plain-English readings of it. This module turns that declaration into a
pair of *executable* interpretations by binding each reading to a rule family and a knob
value in `sip.rules`.

Every interpretation must be supported by an excerpt that actually occurs in the seed.
Alternatives whose excerpt is absent are kept but labelled unsupported (P1-04A: "Label
unsupported alternatives").
"""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path

from sip import rules

ROOT = Path(__file__).resolve().parents[1]

#: Dimension names used in the case files, mapped onto rule families. Capacity questions
#: about a multi-day booking's final day are occupancy questions once executed.
DIMENSION_ALIASES = {
    "interval": "interval",
    "capacity": "capacity",
    "date": "date",
    "occupancy": "occupancy",
}


@dataclass(frozen=True)
class Interpretation:
    """One executable reading of one ambiguous clause."""

    case_id: str
    ambiguity_id: str
    label: str              # "a" or "b"
    dimension: str
    rule_family: str
    knob: str
    knob_value: bool
    excerpt: str            # verbatim words from the seed
    reading: str            # plain-English statement from the case file
    supported: bool         # excerpt occurs verbatim in the seed

    def evaluate(self, inp):
        """Run this interpretation's rule on a concrete input."""
        _, func, knob = rules.RULE_FAMILIES[self.dimension]
        return func(inp, **{knob: self.knob_value})

    def to_dict(self) -> dict:
        return asdict(self)


def load_case(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def resolve_dimension(case: dict, ambiguity: dict) -> str:
    """Pick the rule family that can actually execute this ambiguity.

    A capacity ambiguity stated over a multi-day booking is executed as an occupancy
    question; everything else maps straight through.
    """
    dimension = ambiguity.get("dimension", "")
    if dimension not in DIMENSION_ALIASES:
        raise ValueError(f"{case.get('id')}/{ambiguity.get('id')}: unknown dimension {dimension!r}")
    text = f"{case.get('title', '')} {ambiguity.get('excerpt', '')} {ambiguity.get('interpretation_a', '')}".lower()
    if dimension == "capacity" and any(w in text for w in ("day", "night", "return", "departure")):
        return "occupancy"
    return DIMENSION_ALIASES[dimension]


def interpretations_for(case: dict, ambiguity: dict) -> tuple[Interpretation, Interpretation]:
    """Build the two executable readings of one ambiguity."""
    dimension = resolve_dimension(case, ambiguity)
    family, _, knob = rules.RULE_FAMILIES[dimension]
    excerpt = ambiguity.get("excerpt", "")
    supported = bool(excerpt) and excerpt.lower() in case.get("seed", "").lower()
    common = dict(
        case_id=case["id"],
        ambiguity_id=ambiguity["id"],
        dimension=dimension,
        rule_family=family,
        knob=knob,
        excerpt=excerpt,
        supported=supported,
    )
    return (
        Interpretation(label="a", knob_value=True,
                       reading=ambiguity.get("interpretation_a", ""), **common),
        Interpretation(label="b", knob_value=False,
                       reading=ambiguity.get("interpretation_b", ""), **common),
    )


def interpret_case(case: dict) -> list[tuple[Interpretation, Interpretation]]:
    """Every ambiguity in a case, as executable interpretation pairs."""
    return [interpretations_for(case, a) for a in case.get("ambiguities", [])]


def development_cases() -> list[dict]:
    """The four development cases. Never reads cases/final/protected/."""
    return [load_case(p) for p in sorted((ROOT / "cases" / "development").glob("DEV-*.json"))]
