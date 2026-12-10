"""Week 1 motivating example: the overlapping-booking ambiguity.

This module reproduces the canonical ambiguous seed for the Seed
Interpretation Probe (CISC 699 P1): a natural-language reservation rule
that says bookings "may not overlap" without specifying whether a
booking interval is half-open ``[start, end)`` or closed ``[start,
end]``. That single wording gap means reasonable readers disagree on
whether a booking ending at 10:00 and a booking starting at 10:00
conflict.

Standard library only. Python >= 3.10.

NOTE: per the Week 1 task, this example is PENDING instructor
confirmation. The instructor is the intent owner for this study and
has not yet confirmed that this is the correct motivating ambiguity.
See docs/week01/motivating_example.md.
"""

from __future__ import annotations

from datetime import datetime
from typing import NamedTuple

# ---------------------------------------------------------------------------
# The seed passage
# ---------------------------------------------------------------------------

# The exact wording that is ambiguous. Kept as its own constant so it can be
# quoted directly (e.g. in write-ups or prompts) without retyping it.
AMBIGUOUS_CLAUSE = "may not overlap"

# The ambiguous natural-language reservation rule (the "seed"). The
# AMBIGUOUS_CLAUSE text appears verbatim inside it.
SEED_PASSAGE = (
    "Reservations are made for a single contiguous time interval on a shared "
    "resource (e.g. a meeting room or equipment slot). A new booking request "
    "is accepted only if its interval \"{clause}\" any existing, already "
    "accepted booking on that resource. The policy does not say whether a "
    "booking's interval includes its end time -- that is, whether a booking "
    "ending at a given clock time conflicts with a different booking that "
    "starts at that same clock time."
).format(clause=AMBIGUOUS_CLAUSE)


class Booking(NamedTuple):
    """A single reservation interval on a shared resource."""

    start: datetime
    end: datetime


# ---------------------------------------------------------------------------
# Two executable interpretations of the single ambiguity
# ---------------------------------------------------------------------------


def conflicts_half_open(a: Booking, b: Booking) -> bool:
    """Interpretation 1: intervals are half-open ``[start, end)``.

    A booking does not occupy its own end instant, so a booking ending
    exactly when another begins does NOT conflict (back-to-back bookings
    are allowed).
    """
    return a.start < b.end and b.start < a.end


def conflicts_closed(a: Booking, b: Booking) -> bool:
    """Interpretation 2: intervals are closed ``[start, end]``.

    A booking occupies its end instant, so a booking ending exactly when
    another begins DOES conflict (no two bookings may ever share an
    instant).
    """
    return a.start <= b.end and b.start <= a.end


# ---------------------------------------------------------------------------
# The behavioral counterexample
# ---------------------------------------------------------------------------

# One concrete pair of bookings -- the touching-endpoint case -- on which
# the two interpretations above return different results. Booking A ends
# exactly when Booking B starts.
SEPARATING_INPUT: tuple[Booking, Booking] = (
    Booking(start=datetime(2026, 1, 5, 9, 0), end=datetime(2026, 1, 5, 10, 0)),
    Booking(start=datetime(2026, 1, 5, 10, 0), end=datetime(2026, 1, 5, 11, 0)),
)


def demonstrate() -> dict:
    """Build a structured record demonstrating the ambiguity.

    Returns a dict with:
      - ``seed_excerpt``: the ambiguous seed passage (str)
      - ``ambiguous_clause``: the exact ambiguous wording (str)
      - ``interpretations``: the two interpretation function names (list[str])
      - ``separating_input``: the touching-endpoint booking pair (tuple)
      - ``results``: mapping of interpretation name -> its result (bool) on
        ``SEPARATING_INPUT``
    """
    a, b = SEPARATING_INPUT
    return {
        "seed_excerpt": SEED_PASSAGE,
        "ambiguous_clause": AMBIGUOUS_CLAUSE,
        "interpretations": [
            conflicts_half_open.__name__,
            conflicts_closed.__name__,
        ],
        "separating_input": SEPARATING_INPUT,
        "results": {
            conflicts_half_open.__name__: conflicts_half_open(a, b),
            conflicts_closed.__name__: conflicts_closed(a, b),
        },
    }


if __name__ == "__main__":
    record = demonstrate()
    print("Seed excerpt:")
    print(f"  {record['seed_excerpt']}")
    print()
    print(f"Ambiguous clause: {record['ambiguous_clause']!r}")
    print()
    a, b = record["separating_input"]
    print("Separating input (touching endpoints):")
    print(f"  Booking A: {a.start} -- {a.end}")
    print(f"  Booking B: {b.start} -- {b.end}")
    print()
    print("Results on the separating input:")
    for name in record["interpretations"]:
        print(f"  {name}: {record['results'][name]}")
