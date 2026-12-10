# Week 1 — Frame the ambiguity study

**Dates:** Sun Oct 25 – Sat Oct 31, 2026 · Phase: Plan (Week 1 of 13)
**Milestone:** weekly checkpoint, no package submitted. Internal note only.
**Branch:** `fresh/week1`

## Requirements (P1 13 Week Plan, Week 1)

Task A, in order:
1. Read P1 and reproduce the overlapping-booking example.
2. Confirm instructor access for intent decisions.
3. Create a repository and run a disposable model request.

Deliverables: runnable environment and instructor-confirmed motivating example;
research question, fixed scope and environment checklist; internal weekly note.

## Completion criterion

"A runnable environment and instructor-confirmed motivating example."

## Work done

| # | Item | Evidence path | Commit |
|---|------|---------------|--------|
| 1 | Overlapping-booking example reproduced: seed passage, ambiguous clause `"may not overlap"`, two executable interpretations, one separating input | `examples/overlapping_booking.py`, `docs/week01/motivating_example.md`, `tests/test_overlapping_booking.py` | `18d4290` |
| 2 | Instructor confirmation as intent owner | **not done — owner action, see Blockers** | — |
| 3 | Runnable repository + automated environment checklist | `env_check.py`, `tests/test_env_check.py`, `README.md` | `145aebd` |
| 4 | Disposable model request, executed live and logged | `tools/model_request.py`, `logs/prompt_runs/` | `08dd147` |
| 5 | Research question, fixed scope, environment checklist | `docs/week01/research_question.md` | `938cfaf` |

## Verification (Task B)

Inspected actual outputs and logs against the completion criterion.

**Runnable environment — MET.**

```
$ python3 env_check.py
PASS    python_version        running 3.14.4 (need >= 3.10)
PASS    git_repo              git available; current directory is a git work tree
PASS    git_branch            branch: fresh/week1
PASS    env_file              .env exists and is ignored by git
PASS    logs_prompt_runs_dir  logs/prompt_runs/ present
PASS    stdlib_only           no third-party imports in 7 .py file(s)
EXIT=0

$ python3 -m unittest discover -s tests -t .
Ran 21 tests in 0.035s
OK
```

**Verified model request — MET.** One disposable live call, logged with provenance:

- `logs/prompt_runs/20261210T214942+0000_f109ec8b0d3a5cb1.json` — `status: http_error`,
  HTTP 404, `request_id: req_011ChtnNrcLGPZ29CPsntDqA`. The first attempt named
  `claude-sonnet-4-5`, which the API reports as **retired on 2026-11-30**. Failure retained,
  not smoothed over.
- `logs/prompt_runs/20261210T214952+0000_f109ec8b0d3a5cb1.json` — `status: ok`, HTTP 200,
  `request_id: req_011ChtnPcfU6BAW8S2gT9aZr`, `response_model: claude-haiku-5-5`,
  usage 43 in / 6 out, response text `"Message received."`

The API key lives only in `.env` (ignored by git, confirmed by `env_check.py`); no key
material appears in any committed file.

**Instructor-confirmed motivating example — NOT MET.** The example is reproduced and
executable, but confirmation is an owner action that has not occurred.
`docs/week01/motivating_example.md` is marked **PENDING instructor confirmation** rather than
asserting a confirmation that did not happen.

## Decisions

- Week 1 fixes only what the Week 1 plan row fixes. Seed conditions, question limits,
  metrics and test separation are deliberately deferred to Week 2 (D1) and are labelled as
  such in `docs/week01/research_question.md`.
- Model id for the environment check is `claude-haiku-5-5`, selected after the planned
  model was found retired. This is an environment-verification call only and carries no
  study-design weight.
- Branch `fresh/week1` is a clean slate. No code was carried over from earlier branches.

## Blockers

1. **Instructor confirmation of the motivating example and of acting as intent owner.**
   Caleb must obtain this. Until then the completion criterion is partially met and the
   example document stays marked pending.

## AI assistance and verification

Implementation was delegated to subagents (one per feature: environment checklist,
motivating example, scope document). Every claim was re-verified here by running
`python3 env_check.py` and `python3 -m unittest discover -s tests -t .` directly and by
reading the committed diffs and log records quoted above.

## Next actions

1. Caleb: get instructor confirmation; then flip the status line in
   `docs/week01/motivating_example.md` and record the confirmation date here.
2. Week 2: define the three seed conditions, question limits, metrics and test separation;
   run a small timing check to support the 48-build estimate; assemble D1.
