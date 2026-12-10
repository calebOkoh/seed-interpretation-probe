"""Counterexample generation and validation (Week 4).

Standard library only, offline. Given two executable interpretations of one ambiguous
clause, execute both over a grid of concrete inputs and return the first input on which
they disagree. That input is the behavioral counterexample shown to the intent owner.

An example is produced only if it is both valid and distinguishing. Examples where both
alternatives return the same result are rejected (P1 13 Week Plan, Week 4), as are
examples resting on an excerpt that does not occur in the seed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sip import rules
from sip.interpret import Interpretation

# Rejection reasons, in the order they are checked.
UNSUPPORTED_EXCERPT = "unsupported_excerpt"
MISMATCHED_PAIR = "mismatched_pair"
IDENTICAL_INTERPRETATIONS = "identical_interpretations"
NONDISTINGUISHING = "nondistinguishing"


@dataclass
class Counterexample:
    """A concrete input on which two interpretations of one clause differ."""

    case_id: str
    ambiguity_id: str
    excerpt: str
    input_description: str
    result_a: Any
    result_b: Any
    trace: list[str] = field(default_factory=list)

    @property
    def distinguishing(self) -> bool:
        return self.result_a != self.result_b

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "ambiguity_id": self.ambiguity_id,
            "excerpt": self.excerpt,
            "input": self.input_description,
            "result_a": self.result_a,
            "result_b": self.result_b,
            "distinguishing": self.distinguishing,
            "trace": self.trace,
        }


@dataclass
class Rejection:
    """Why no counterexample could be produced."""

    case_id: str
    ambiguity_id: str
    reason: str
    detail: str

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "ambiguity_id": self.ambiguity_id,
            "rejected": True,
            "reason": self.reason,
            "detail": self.detail,
        }


def validate_pair(a: Interpretation, b: Interpretation) -> Rejection | None:
    """Structural checks that must hold before any input is executed."""
    if a.case_id != b.case_id or a.ambiguity_id != b.ambiguity_id:
        return Rejection(a.case_id, a.ambiguity_id, MISMATCHED_PAIR,
                         "the two interpretations do not describe the same ambiguity")
    if not (a.supported and b.supported):
        return Rejection(a.case_id, a.ambiguity_id, UNSUPPORTED_EXCERPT,
                         f"excerpt {a.excerpt!r} does not occur in the seed")
    if a.knob_value == b.knob_value:
        return Rejection(a.case_id, a.ambiguity_id, IDENTICAL_INTERPRETATIONS,
                         "both alternatives bind the rule to the same value")
    return None


def generate(a: Interpretation, b: Interpretation) -> Counterexample | Rejection:
    """Execute both interpretations over the grid and return the first disagreement."""
    invalid = validate_pair(a, b)
    if invalid is not None:
        return invalid

    trace = [
        f"seed excerpt: {a.excerpt!r}",
        f"interpretation a: {a.reading}",
        f"interpretation b: {b.reading}",
        f"rule {a.rule_family}({a.knob}=True) vs {b.rule_family}({b.knob}=False)",
    ]
    agreed: list[str] = []
    for inp in rules.input_grid(a.dimension):
        result_a = a.evaluate(inp)
        result_b = b.evaluate(inp)
        if result_a != result_b:
            trace.append(f"differs on: {inp.describe()} -> a={result_a!r}, b={result_b!r}")
            return Counterexample(
                case_id=a.case_id,
                ambiguity_id=a.ambiguity_id,
                excerpt=a.excerpt,
                input_description=inp.describe(),
                result_a=result_a,
                result_b=result_b,
                trace=trace,
            )
        agreed.append(f"{inp.describe()} -> both {result_a!r}")

    return Rejection(
        a.case_id, a.ambiguity_id, NONDISTINGUISHING,
        f"both alternatives agreed on all {len(agreed)} grid inputs: " + "; ".join(agreed),
    )


def generate_for_case(case: dict) -> list[dict]:
    """Every ambiguity in a case, as a counterexample record or a rejection record."""
    from sip.interpret import interpret_case

    return [generate(a, b).to_dict() for a, b in interpret_case(case)]
