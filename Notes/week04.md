# Week 4 — Implement interpretation and counterexample generation

**Dates:** Sun Nov 15 – Sat Nov 21, 2026 · Phase: Prototype (Week 4 of 13)
**Branch:** `fresh/week4` (based on `fresh/week3`)

## Requirements (P1 13 Week Plan, Week 4)

1. Implement structured alternatives with source excerpts.
2. Execute interval and capacity rules to find distinguishing inputs.
3. Reject examples where both alternatives return the same result.

## Completion criterion

"Tests detect invalid or nondistinguishing examples."

## Work done

| # | Item | Evidence | Commit |
|---|---|---|---|
| 1 | Executable rules for interval, capacity, date and occupancy, each with one boolean knob | `sip/rules.py` | `113251c` |
| 2 | Interpretation schema binding each reading to a rule and knob value, with verbatim seed excerpt and `supported` flag | `sip/interpret.py` | `28e9ea3` |
| 3 | Counterexample generator and four rejection paths | `sip/counterexample.py`, `tests/test_counterexample.py` | `f2e9548` |
| 4 | Trace from seed passage to differing outputs | `docs/week04/trace_DEV-01.md` | `1ae1b73` |

## Verification (Task B)

```
$ python3 -m unittest discover -s tests -t .
Ran 11 tests in 0.005s
OK
```

All four development cases produce a distinguishing counterexample:

```
DEV-01 submitted 1440 minutes before start; threshold 24h -> a=free b=fee
DEV-02 3 existing overlapping booking(s), stated limit 3  -> a=reject b=accept
DEV-03 submitted 2026-03-11T09:00 for use 2026-04-10T14:00 -> a=accept b=reject
DEV-04 booking spans day 1 to day 3; counting day 3        -> a=True b=False
```

**Completion criterion — MET.** Four rejection reasons are implemented and each has a test
that forces it:

| Reason | Detected when | Test |
|---|---|---|
| `nondistinguishing` | both readings agree on every grid input | `test_rejects_when_rule_outputs_agree_on_every_grid_input` |
| `identical_interpretations` | the two readings bind the rule to the same value | `test_rejects_nondistinguishing_alternatives` |
| `unsupported_excerpt` | the excerpt does not occur in the seed | `test_rejects_excerpt_not_present_in_the_seed` |
| `mismatched_pair` | the pair describes different ambiguities | `test_rejects_pair_describing_different_ambiguities` |

Unsupported alternatives are labelled, not silently dropped (P1-04A).

## Decisions

- Offline by instruction: rules execute deterministically, no model call. Nothing in this
  week consumes API credit or needs replay.
- Capacity ambiguities stated over whole days execute as `occupancy`; the knob is whether
  the final day counts. Recorded in `sip/interpret.py` as an explicit alias.
- The input grid brackets each boundary (well inside, exactly on, well outside), so
  interpretations that differ only at the boundary are still found.
- `cases/final/protected/` was never read by any module in this week.

## Open items

Unchanged from Week 3: six `owner_pending` facts, the question limit of 3, DEV-01's overlap
with FINAL-02, and instructor confirmation of the motivating example.

## Next actions

Week 5 (`fresh/week5`): decision capture that adds no requirements silently, seed export with
public acceptance examples, and a pilot of both clarification workflows on the development
cases.
