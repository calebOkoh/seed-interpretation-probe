# Week 3: Fact Matrix (Development Cases)

Matrix over the 4 development cases' `intended_behavior` facts, per the
schema in `docs/week03/case_schema.md`. Covers `cases/development/DEV-01.json`
through `DEV-04.json` only.

| Fact | Case | Ambiguity resolved | Source | Public example coverage |
|---|---|---|---|---|
| F1 | DEV-01 (Cancellation Window) | none (holds under both interpretations) | canonical_rule | Yes — E1, E2 |
| F2 | DEV-01 (Cancellation Window) | A1 (interval: 24h cancellation boundary, closed vs. open) | **owner_pending** | No |
| F1 | DEV-02 (Shared Equipment Pool) | none (holds under both interpretations) | canonical_rule | Yes — E1 |
| F2 | DEV-02 (Shared Equipment Pool) | A1 (capacity: whether the new request counts toward the "three" limit) | **owner_pending** | No |
| F1 | DEV-03 (Advance Booking Window) | none (holds under both interpretations) | canonical_rule | Yes — E1 |
| F2 | DEV-03 (Advance Booking Window) | A1 (date: calendar-day window vs. 720-hour rolling window) | **owner_pending** | No |
| F1 | DEV-04 (Multi-Day Equipment Loan) | none (holds under both interpretations) | canonical_rule | Yes — E1 |
| F2 | DEV-04 (Multi-Day Equipment Loan) | A1 (capacity: whether the loan's return day counts toward the two-laptop daily limit) | **owner_pending** | No |

## Ambiguity dimension coverage

| Case | Dimension | Excerpt |
|---|---|---|
| DEV-01 | interval | "at least 24 hours before" |
| DEV-02 | capacity | "no more than three reservations overlap at the same time" |
| DEV-03 | date | "no more than 30 days before the date of use" |
| DEV-04 | capacity (interval-driven: overlap-with-capacity across a multi-day span) | "every day the loan covers" |

All 4 cases carry distinct intent: a duration-threshold boundary (DEV-01),
an instantaneous overlap-capacity count (DEV-02), an advance-booking date
window (DEV-03), and a multi-day interval interacting with a daily
capacity count (DEV-04). No two cases test the same gap.

## Owner_pending facts requiring instructor confirmation

**4 facts** are `owner_pending` — one per case (DEV-01 F2, DEV-02 F2,
DEV-03 F2, DEV-04 F2). Each marks a boundary the canonical reservation
rules do not settle; per `docs/week03/case_schema.md` and P1-03A, no
intended behavior was invented to fill these gaps, and no public
acceptance example derives from them. These 4 are exactly the ambiguities
(`A1` in each case) that the Week 4 counterexample generator should target
and the Week 5 decision-capture stage should present to the instructor
(intent owner) for a confirmed decision before any export.

## Public acceptance example coverage summary

- 4 of 8 facts (one `canonical_rule` fact per case) have public acceptance
  example coverage.
- 4 of 8 facts (one `owner_pending` fact per case) have **no** public
  acceptance example, by design: asserting an expected outcome for an
  undecided boundary would invent intended behavior.
