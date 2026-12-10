# SEALED — do not read into any prompt, seed, or agent context

This directory (`cases/final/protected/`) holds the intended behavior and
protected test expectations for the 8 final-evaluation reservation
specifications (`FINAL-01` through `FINAL-08`). It is the answer key referred
to in `docs/week02/conditions_and_metrics.md`, Section 4.

## Rule

- **This directory is SEALED.** Its contents must never enter any prompt, any
  seed export, any clarification question or counterexample shown to the
  intent owner, any coding-agent context, or any build workspace.
- **Only the Week 9 scoring harness may read it**, and only after a build's
  artifact has been frozen. Scoring reads this directory, runs the protected
  tests, and writes back pass/fail results — never test content — to the run
  record.
- Final-evaluation answers are **never exposed to development**. Nothing here
  may be copied, summarized, or referenced while developing the clarification
  generator, the runner, or the 4 development cases in `cases/development/`.
- The public counterpart for each case — seed text and ambiguity list only,
  with no hint of which interpretation is intended — lives in
  `cases/final/public/<ID>.json`.

## Contents

- `FINAL-01.answers.json` … `FINAL-08.answers.json`: `intended_behavior`
  facts (each labeled `canonical_rule` or `owner_pending`, per the Week 3
  instruction not to invent behavior the canonical reservation rules do not
  settle) and the `protected_tests` derived from them.

## Enforcement

Any runner, generator, or agent code path that would read a file under this
directory outside of the Week 9 scoring step is a path-guard violation per
`docs/week02/conditions_and_metrics.md` Section 4, item 4, and must be
recorded as an `assistance_flags` leak (M11), not silently repaired.
