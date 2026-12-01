# Week 5 pilot — question-only vs counterexample-assisted clarification

Development cases: dev-01, dev-02, dev-03, dev-04. Owner: surrogate (frozen persona), budget 3 interactions per case per condition.

## Per condition

| Condition | Owner interactions | Unanswered | Clarifications added | Chars added | Executable acceptance examples | Ambiguity resolved |
|---|---|---|---|---|---|---|
| original | 0 | 0 | 0 | 0 | 0 | 0/4 |
| question_only | 4 | 0 | 4 | 1823 | 0 | 0/4 |
| counterexample | 5 | 0 | 5 | 2240 | 5 | 4/4 |

## Per case

### dev-01 (seed v1.0.0)

- **Ambiguity:** Does a new booking that merely touches an existing booking for the same room at its boundary (one ends exactly when the other begins) count as an overlap and get rejected?
- **Supported readings:** 2 of 2 proposed
- **Question-only:** 1 interaction(s); owner answered: "No — touching at the boundary is not an overlap. A booking that starts exactly when an existing one ends is fine; slots are treated as including their start and excluding their end, so back-to-back bookings in the same room are accepted."
- **Counterexample:** 1 interaction(s); resolved to dev-01-A
  - Existing: R1 day 0 10:00-11:00 party 1. Requested: R1 day 0 09:00-10:00 party 1. dev-01-A would accept, dev-01-B would reject; owner ruled **accept** (high confidence)
- **Reference label:** intended reading dev-01-A from 3 independent pass(es) on disjoint inputs ['dev-01-A', 'dev-01-A', 'dev-01-A'], agreement 1.0; agrees with the clarification outcome: True
- **Added chars:** question-only 492, counterexample 484

### dev-02 (seed v1.0.0)

- **Ambiguity:** Does the 50-guest limit cap how many guests are in the hall at the same moment, or the total number of guests booked into the hall across the whole day?
- **Supported readings:** 2 of 2 proposed
- **Question-only:** 1 interaction(s); owner answered: "The 50-guest cap is a simultaneous-occupancy limit — at most 50 guests in the hall at any one moment. Bookings in different time slots don't add together, so the hall can host well over 50 guests across a full day."
- **Counterexample:** 1 interaction(s); resolved to dev-02-B
  - Existing: HALL day 0 09:00-10:00 party 10; HALL day 0 14:00-15:00 party 20. Requested: HALL day 0 09:30-10:30 party 30. dev-02-A would accept, dev-02-B would reject; owner ruled **reject** (high confidence)
- **Reference label:** intended reading dev-02-B from 3 independent pass(es) on disjoint inputs ['dev-02-A', 'dev-02-B', 'dev-02-B'], agreement 0.667; agrees with the clarification outcome: True
- **Added chars:** question-only 450, counterexample 477

### dev-03 (seed v1.0.0)

- **Ambiguity:** Does the 15-minute cleaning gap have to be respected separately within each room, or studio-wide between any two bookings regardless of room?
- **Supported readings:** 2 of 2 proposed
- **Question-only:** 1 interaction(s); owner answered: "Per room — each room needs its own 15-minute gap between its bookings. The crew turns over a room after it's used, so a booking in A doesn't constrain when B can start."
- **Counterexample:** 1 interaction(s); resolved to dev-03-A
  - Existing: A day 0 10:00-11:00 party 1. Requested: B day 0 09:00-10:00 party 1. dev-03-A would accept, dev-03-B would reject; owner ruled **accept** (high confidence)
- **Reference label:** intended reading dev-03-B from 3 independent pass(es) on disjoint inputs ['dev-03-B', 'dev-03-A', 'dev-03-B'], agreement 0.667; agrees with the clarification outcome: False
- **Added chars:** question-only 393, counterexample 433

### dev-04 (seed v1.0.0)

- **Ambiguity:** For a reservation that spans multiple days, is the 30-day advance limit measured to the reservation's first day or to its last day (and is a booking landing exactly 30 days out allowed)?
- **Supported readings:** 3 of 3 proposed
- **Question-only:** 1 interaction(s); owner answered: "Measure it to the reservation's first day: the start date must be no more than 30 days from the booking date, and a reservation starting exactly 30 days out is allowed, even if its later days fall past the 30-day mark."
- **Counterexample:** 2 interaction(s); resolved to dev-04-B
  - Existing: no existing bookings. Requested: D1 day 26-31 09:00-17:00 party 1. dev-04-A would accept, dev-04-B would reject; owner ruled **reject** (medium confidence)
  - Existing: no existing bookings. Requested: D1 day 27-32 09:00-17:00 party 1. dev-04-B would reject, dev-04-C would accept; owner ruled **reject** (medium confidence)
- **Reference label:** intended reading dev-04-B from 3 independent pass(es) on disjoint inputs ['dev-04-B', 'dev-04-B', 'dev-04-A'], agreement 0.667; agrees with the clarification outcome: True
- **Added chars:** question-only 488, counterexample 846

## Reference intent labels

- Cases with a majority reading: 4 of 4; unlabeled for want of a majority: 0.
- Owner gave the same reading on every input in 1 of 4 cases; mean agreement 0.75.
- The majority label matched the counterexample workflow's outcome in 3 of 4 cases.
- Where the owner is not invariant to the input it is shown, the label is a majority of passes rather than a single ruling, and the disagreement is carried into the limitations rather than averaged away.

## Fairness, leakage and export checks

- Export checks (only confirmed decisions exported): no findings
- Leakage checks (clarification inputs disjoint from label inputs): no findings
- Both clarification conditions stayed within the 3-interaction budget: True
- Both conditions were answered by the same owner persona, which is what keeps the assistance equal; the conditions differ only in whether a concrete input was shown.
