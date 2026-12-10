"""Executable reservation rules (Week 4).

Standard library only. Each rule family covers one ambiguity dimension named by the
study scope -- intervals, capacity and dates (P1 13 Week Plan, Week 12 limitation) --
and is parameterised by a single boolean knob. The knob is exactly the thing the
ambiguous wording fails to settle, so running the same rule with both knob values
reproduces the two plausible interpretations.

The rules are deterministic and offline: no model call is involved in deciding what a
rule does, only in proposing which interpretations to try.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

ACCEPT = "accept"
REJECT = "reject"
FREE = "free"
FEE = "fee"


# --------------------------------------------------------------------------- inputs


@dataclass(frozen=True)
class NoticeInput:
    """A cancellation (or similar) submitted some minutes before a start time."""

    threshold_hours: int
    minutes_before_start: int

    def describe(self) -> str:
        return (
            f"submitted {self.minutes_before_start} minutes before start; "
            f"threshold {self.threshold_hours}h"
        )


@dataclass(frozen=True)
class CapacityInput:
    """A new request against a resource that already holds overlapping bookings."""

    limit: int
    existing_overlapping: int

    def describe(self) -> str:
        return (
            f"{self.existing_overlapping} existing overlapping booking(s), "
            f"stated limit {self.limit}"
        )


@dataclass(frozen=True)
class AdvanceWindowInput:
    """A request submitted some time ahead of the intended use time."""

    window_days: int
    submitted_at: datetime
    use_at: datetime

    def describe(self) -> str:
        return (
            f"submitted {self.submitted_at.isoformat()} for use "
            f"{self.use_at.isoformat()}; window {self.window_days} days"
        )


@dataclass(frozen=True)
class OccupancyInput:
    """A stay or loan spanning whole days, where the end day may or may not count."""

    start_day: int
    end_day: int
    counted_day: int

    def describe(self) -> str:
        return (
            f"booking spans day {self.start_day} to day {self.end_day}; "
            f"counting occupancy on day {self.counted_day}"
        )


# ---------------------------------------------------------------------------- rules


def notice_threshold(inp: NoticeInput, *, boundary_inclusive: bool) -> str:
    """Is a cancellation free, given 'at least N hours before'?

    boundary_inclusive=True  -> exactly N hours of notice still counts as 'at least'.
    boundary_inclusive=False -> strictly more than N hours is required.
    """
    threshold_minutes = inp.threshold_hours * 60
    if boundary_inclusive:
        return FREE if inp.minutes_before_start >= threshold_minutes else FEE
    return FREE if inp.minutes_before_start > threshold_minutes else FEE


def interval_overlap(
    a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime, *, closed: bool
) -> bool:
    """Do two intervals conflict?

    closed=False -> half-open [start, end): touching intervals do not conflict.
    closed=True  -> closed [start, end]: touching intervals conflict.
    """
    if closed:
        return a_start <= b_end and b_start <= a_end
    return a_start < b_end and b_start < a_end


def capacity_admits(inp: CapacityInput, *, new_request_counts: bool) -> str:
    """Is a new overlapping request accepted against a stated concurrency limit?

    new_request_counts=True  -> the limit caps total concurrent bookings including
                                the new one.
    new_request_counts=False -> the limit caps the bookings already in place.
    """
    occupancy = inp.existing_overlapping + (1 if new_request_counts else 0)
    return ACCEPT if occupancy <= inp.limit else REJECT


def advance_window(inp: AdvanceWindowInput, *, calendar_days: bool) -> str:
    """Is a request inside an 'N days in advance' booking window?

    calendar_days=True -> the window is counted in whole calendar dates, so any time
                          on the boundary date qualifies.
    calendar_days=False -> the window is an exact duration of N * 24 hours.
    """
    if calendar_days:
        earliest_date = (inp.use_at - timedelta(days=inp.window_days)).date()
        return ACCEPT if inp.submitted_at.date() >= earliest_date else REJECT
    earliest = inp.use_at - timedelta(days=inp.window_days)
    return ACCEPT if inp.submitted_at >= earliest else REJECT


def day_occupied(inp: OccupancyInput, *, end_day_counts: bool) -> bool:
    """Does a multi-day booking occupy a given day?

    end_day_counts=True  -> the final day (return/departure day) is occupied.
    end_day_counts=False -> occupancy ends before the final day.
    """
    if end_day_counts:
        return inp.start_day <= inp.counted_day <= inp.end_day
    return inp.start_day <= inp.counted_day < inp.end_day


# ------------------------------------------------------------------- rule registry

#: dimension -> (rule name, callable, knob name, input builder for the search grid)
RULE_FAMILIES = {
    "interval": ("notice_threshold", notice_threshold, "boundary_inclusive"),
    "capacity": ("capacity_admits", capacity_admits, "new_request_counts"),
    "date": ("advance_window", advance_window, "calendar_days"),
    "occupancy": ("day_occupied", day_occupied, "end_day_counts"),
}


def input_grid(dimension: str) -> list:
    """Concrete inputs to execute a rule family over when hunting for a counterexample.

    The grid deliberately brackets the boundary: values well inside, well outside, and
    exactly on it. Interpretations that differ only at the boundary are found here;
    interpretations that never differ are reported as nondistinguishing.
    """
    if dimension == "interval":
        return [
            NoticeInput(threshold_hours=24, minutes_before_start=minutes)
            for minutes in (2880, 1441, 1440, 1439, 60)
        ]
    if dimension == "capacity":
        return [
            CapacityInput(limit=3, existing_overlapping=existing)
            for existing in (0, 1, 2, 3, 4)
        ]
    if dimension == "date":
        use_at = datetime(2026, 4, 10, 14, 0)
        return [
            AdvanceWindowInput(window_days=30, submitted_at=use_at - timedelta(days=d, hours=h), use_at=use_at)
            for d, h in ((40, 0), (30, 5), (30, 0), (29, 19), (1, 0))
        ]
    if dimension == "occupancy":
        return [
            OccupancyInput(start_day=1, end_day=3, counted_day=day) for day in (0, 1, 2, 3, 4)
        ]
    raise ValueError(f"unknown ambiguity dimension: {dimension!r}")
