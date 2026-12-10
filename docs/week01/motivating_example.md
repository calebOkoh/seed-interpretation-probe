# Week 1 motivating example: the overlapping-booking ambiguity

**Status: PENDING instructor confirmation.** The instructor is the intent
owner for this study (per the P1 plan, Week 1 objective: "confirm that the
instructor will act as intent owner"). The instructor has not yet confirmed
that this is the correct motivating example. Everything below is a proposal,
not a settled fact.

## Seed passage

> Reservations are made for a single contiguous time interval on a shared
> resource (e.g. a meeting room or equipment slot). A new booking request is
> accepted only if its interval **"may not overlap"** any existing, already
> accepted booking on that resource. The policy does not say whether a
> booking's interval includes its end time -- that is, whether a booking
> ending at a given clock time conflicts with a different booking that
> starts at that same clock time.

Reproduced verbatim (including the ambiguous clause) in
`examples/overlapping_booking.py` as `SEED_PASSAGE` / `AMBIGUOUS_CLAUSE`.

## The ambiguous clause

> "may not overlap"

This phrase constrains booking intervals relative to one another, but says
nothing about whether an interval is **closed** at its endpoints. A rule
that two bookings "may not overlap" is compatible with at least two
different readings of what counts as overlap at a shared boundary instant.

## Two plausible interpretations

1. **Half-open intervals `[start, end)`** -- `conflicts_half_open(a, b)`.
   A booking does not occupy the instant of its own end time. Under this
   reading, a booking ending at 10:00 and a booking starting at 10:00 do
   **not** conflict: back-to-back bookings are allowed, matching how most
   calendar tools treat consecutive meetings.

2. **Closed intervals `[start, end]`** -- `conflicts_closed(a, b)`.
   A booking occupies its end instant as much as any other instant in its
   range. Under this reading, a booking ending at 10:00 and a booking
   starting at 10:00 **do** conflict: no two bookings may ever share even a
   single instant, matching a stricter "resource is occupied until it is
   fully released" reading.

Both readings are reasonable English-language interpretations of "may not
overlap." Nothing in the seed passage resolves which one is intended.

## Separating input and differing outputs

The behavioral counterexample is the touching-endpoint case: one booking
ends exactly when another begins.

```python
SEPARATING_INPUT = (
    Booking(start=datetime(2026, 1, 5, 9, 0),  end=datetime(2026, 1, 5, 10, 0)),
    Booking(start=datetime(2026, 1, 5, 10, 0), end=datetime(2026, 1, 5, 11, 0)),
)
```

On this input:

| Interpretation          | Result (conflict?) |
|--------------------------|---------------------|
| `conflicts_half_open`    | `False`             |
| `conflicts_closed`       | `True`              |

The two interpretations agree on every "clearly overlapping" or "clearly
disjoint" pair of bookings; they diverge only at the touching-endpoint
boundary. That is exactly the behavior a single ambiguous clause should
produce: agreement everywhere except the one case the wording left open.

## Why a counterexample beats an ordinary clarification question

An ordinary clarification question -- "Should bookings be allowed to touch
at the endpoint, or not?" -- asks the reader to reason abstractly about a
rule they have not yet seen violated. It requires them to:

- notice, unprompted, that the rule is ambiguous in the first place;
- imagine the touching-endpoint case themselves; and
- translate an abstract yes/no answer back into the concrete behavior they
  actually want.

Any of these steps can fail silently: a stakeholder who skims the question
may answer it without picturing the concrete 10:00/10:00 case, and an
answer phrased as "no overlaps allowed" does not, by itself, disambiguate
`[start, end)` from `[start, end]`.

Showing the behavioral counterexample instead -- "here are two bookings
that touch at 10:00; interpretation A accepts both, interpretation B
rejects the second one; which behavior do you want?" -- replaces abstract
reasoning with a concrete, checkable decision. The stakeholder is judging
an actual pair of outputs rather than restating policy in their own words,
which is the central hypothesis this research project (P1) sets out to
test: that showing behavioral counterexamples improves clarification
quality and generated behavior compared with ordinary clarification
questions.

## Pointers

- Implementation: `examples/overlapping_booking.py`
- Tests: `tests/test_overlapping_booking.py`
