# Week 3 — Prepare specifications and reference behavior

**Dates:** Sun Nov 8 – Sat Nov 14, 2026 · Phase: Prototype (Week 3 of 13)
**Milestone:** weekly checkpoint, no package submitted.
**Branch:** `fresh/week3` (based on `fresh/week2`)

## Requirements (P1 13 Week Plan, Week 3)

1. Write 12 distinct specifications; assign 4 to development and 8 to final evaluation.
2. Label intended behavior before tool use.
3. Separate public examples from protected tests.

## Completion criterion

"Versioned cases, fixed split and verified intended outcomes."

## Work done

| # | Item | Evidence path | Commit |
|---|------|---------------|--------|
| 1 | Case schema, 4 development specifications, fact matrix | `docs/week03/case_schema.md`, `cases/development/DEV-01..04.json`, `docs/week03/fact_matrix.md` | `ab86720` |
| 2 | 8 final-evaluation specifications, answers sealed | `cases/final/public/FINAL-01..08.json`, `cases/final/protected/`, `cases/final/protected/README.md` | `9e82dc6` |
| 3 | Manifest verifying split, schema and separation | `tools/cases_manifest.py`, `cases/MANIFEST.json` | `12fee68` |

Ambiguity dimensions — development: interval (DEV-01), capacity (DEV-02), date (DEV-03),
capacity over a multi-day interval (DEV-04). Final: interval (FINAL-01, 02, 03), capacity
(FINAL-04, 05, 06), date (FINAL-07, 08). All distinct from the Week 1 overlapping-booking
example.

## Verification (Task B)

```
$ python3 tools/cases_manifest.py --write
development cases : 4
final public cases: 8
protected answers : 8
owner_pending dev facts: 4

All checks passed: fixed 4/8 split, schema valid, no public leakage.
manifest -> cases/MANIFEST.json
EXIT=0
```

- **Versioned — MET.** Every case carries `version: "1.0"`; `cases/MANIFEST.json` records a
  sha256 digest per case and per protected answer file, so any later edit is detectable.
- **Fixed split — MET.** 4 development / 8 final, enforced by the manifest check, which exits
  non-zero on any other count.
- **Verified intended outcomes — PARTIALLY MET.** Intended behavior is labelled per case and
  separated from the seeds, but every fact that the canonical reservation rules do not settle
  is marked `owner_pending`, not invented (P1-03A: "Do not invent intended behavior"). Four
  development facts and two final facts (FINAL-01, FINAL-06) await the instructor.
- **Separation — MET.** The manifest fails if any public final file contains
  `intended_behavior`, `protected_tests`, `expected` or `answers`; a grep over
  `cases/final/public/` returns none of these. All final answers live only in
  `cases/final/protected/`, whose README declares the directory sealed to everything except
  the Week 9 scoring harness.

## Open items requiring the owner

1. **Six `owner_pending` facts** (4 development, 2 final) — the study cannot score these
   until the intent owner rules on them. Listed in `docs/week03/fact_matrix.md`.
2. **DEV-01 and FINAL-02 are both cancellation-window cases** in different wording. The
   dimensions differ in detail, but a development case that rehearses a final case weakens
   the separation the study depends on. Recommend reworking DEV-01 onto a different
   ambiguity before Week 5 pilots run. Not changed unilaterally.
3. Carried forward and still open: the question limit of 3, the Week 1 seed-passage
   commentary, and instructor confirmation of the motivating example.

## Decisions

- No tests written; the Week 3 plan row does not ask for them. Verification is the manifest
  tool, which is a check over committed artifacts rather than a unit-test suite.
- Seeds deliberately contain no meta-commentary and never announce their own ambiguity, so
  the `original` condition remains a clean unclarified control.
- The manifest digests protected files without reading their contents into output; it is not
  a protected reader.

## AI assistance and verification

Two subagents worked disjoint file sets in parallel (development schema/cases, final
cases) against a schema fixed here in advance. Neither read the other's output; the final-case
agent was barred from `cases/development/`. All claims were re-verified here by running
`tools/cases_manifest.py` and grepping the public files directly.

## Next actions

1. Caleb: rule on the six `owner_pending` facts and on reworking DEV-01.
2. Week 4 (`fresh/week4`): implement structured alternative interpretations with source
   excerpts, execute interval and capacity rules to find distinguishing inputs, and reject
   examples where both alternatives agree.
