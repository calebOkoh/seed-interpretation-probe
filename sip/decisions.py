"""Owner decision capture (Week 5).

Standard library only, offline. Records what the intent owner actually answered about an
ambiguous clause, and refuses to let anything else into the record.

The rule this module enforces: a decision may only resolve an ambiguity that was put to
the owner, and may only state what the owner confirmed. Anything the owner did not answer
is retained as an abstention and marked unresolved -- never silently turned into a
requirement (P1 13 Week Plan, Week 5: "Record answers without silently adding requirements").
"""

from __future__ import annotations

import json
from dataclasses import dataclass, asdict, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CONFIRMED = "confirmed"
ABSTAINED = "abstained"
UNASKED = "unasked"


class SilentRequirementError(ValueError):
    """Raised when a decision would add a requirement the owner never confirmed."""


@dataclass(frozen=True)
class Question:
    """One clarification interaction put to the owner."""

    case_id: str
    ambiguity_id: str
    text: str
    counterexample: dict | None = None   # present only in the counterexample condition

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Decision:
    """The owner's recorded answer to one question."""

    case_id: str
    ambiguity_id: str
    status: str                 # confirmed | abstained | unasked
    chosen: str | None          # "a" | "b" | None
    statement: str              # the behavioral fact, in the owner's terms
    asked_with_counterexample: bool
    source: str = "owner"

    @property
    def resolved(self) -> bool:
        return self.status == CONFIRMED

    def to_dict(self) -> dict:
        return asdict(self) | {"resolved": self.resolved}


@dataclass
class DecisionLog:
    """Everything that was asked, and everything that came back."""

    condition: str
    questions: list[Question] = field(default_factory=list)
    decisions: list[Decision] = field(default_factory=list)

    def ask(self, question: Question) -> None:
        self.questions.append(question)

    def record(self, decision: Decision) -> None:
        """Record an answer, rejecting any that was never asked."""
        asked = [q for q in self.questions
                 if q.case_id == decision.case_id and q.ambiguity_id == decision.ambiguity_id]
        if not asked:
            raise SilentRequirementError(
                f"{decision.case_id}/{decision.ambiguity_id}: recorded an answer to a "
                "question that was never put to the owner"
            )
        if decision.status == CONFIRMED and decision.chosen not in ("a", "b"):
            raise SilentRequirementError(
                f"{decision.case_id}/{decision.ambiguity_id}: confirmed without a chosen "
                "interpretation"
            )
        if decision.status != CONFIRMED and decision.statement.strip():
            raise SilentRequirementError(
                f"{decision.case_id}/{decision.ambiguity_id}: an unconfirmed decision may "
                "not carry a behavioral statement"
            )
        self.decisions.append(decision)

    @property
    def confirmed(self) -> list[Decision]:
        return [d for d in self.decisions if d.resolved]

    @property
    def unanswered(self) -> list[Decision]:
        return [d for d in self.decisions if not d.resolved]

    def to_dict(self) -> dict:
        return {
            "condition": self.condition,
            "interactions": len(self.questions),
            "questions": [q.to_dict() for q in self.questions],
            "decisions": [d.to_dict() for d in self.decisions],
            "confirmed_count": len(self.confirmed),
            "unanswered_count": len(self.unanswered),
        }


def load_owner_answers(path: str | Path | None = None) -> dict:
    """Simulated owner answers used for the Week 5 pilot.

    These stand in for the instructor while the real rulings are deferred. Every entry is
    labelled `simulated: true` so no pilot artifact can be mistaken for a real decision.
    """
    path = Path(path or ROOT / "cases" / "development" / "decisions.json")
    return json.loads(path.read_text(encoding="utf-8"))
