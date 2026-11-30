# Factory note (shared across weeks 5–13)

## Requirements
Independent software factory that produces the weekly P1 deliverables with minimal interruption:

1. A worker pipeline with three stages — **code → validate/review → commit**.
2. Running automation that drives the pipeline week by week, each week on its own branch.
3. A single file that starts it.
4. Real LLM integration: the probing mechanism must call the Anthropic API, using the key in `.env`,
   through a utility class.
5. One commit per feature, with a concise message describing the task done.

## What was built
| Component | Path | Role |
|---|---|---|
| Entry point | `start.py` | `--status`, `--week N`, `--weeks 5-13`, `--live`, `--merge`, `--dry-run` |
| Pipeline | `factory/pipeline.py` | `Feature` = one commit's work; `run_feature` runs code → validate → review → commit and refuses to continue past a failing stage |
| Review worker | `factory/review.py` | Repository invariants a unit test would not catch (below) |
| Git worker | `factory/gitops.py` | Branch, stage, commit, merge, tag — the only git the factory may do |
| Automation | `factory/automation.py` | Per-week branch (`week-NN`, chained off the previous week), ordered feature run, run log, optional merge and tag |
| Week registry | `factory/weeks/weekNN.py` | Each week declares its features; `start.py --status` lists them |
| LLM utility | `sip/llm.py` | `LlmClient`: Messages API over stdlib HTTPS, cache, prompt log, cost accounting |
| Prompt registry | `sip/prompts.py` | Prompts are files under `prompts/`, hashed and rendered at run time |

### Review invariants (block a commit)
- `.env` is never committable; no file may contain an `sk-ant-…` key.
- Every committed JSON artifact parses.
- An artifact claiming a model `provenance` must name a call digest that exists in
  `logs/prompt_runs/` — an artifact cannot assert a model call it cannot evidence.
- Only declared readers (`sip/evaluation.py`, `sip/freeze.py`, the week 9 modules) may reference
  `cases/protected`, which keeps the final evaluation cases away from development code.
- Nothing is committed that the feature did not declare, which is what keeps commits one-per-feature.

## LLM integration
`LlmClient` speaks to `POST https://api.anthropic.com/v1/messages` directly over `urllib`: the
environment has no pip, and the project is stdlib-only by design. Model pinned to `claude-opus-5`.
Sampling parameters are deliberately absent — Opus 5 rejects `temperature`/`top_p`/`top_k` with a
400 — so repeatability comes from the response cache, not from temperature 0.

Two backends, and every artifact records which one served it:
- **`api`** — the study-pinned backend, keyed from `.env` (`claude_api`). The probe runs here only.
- **`cli`** — the local `claude` CLI, same provider, different transport and billing. Used where the
  API key has no credit, and stamped `backend: "cli"` wherever it is used.

**Live state of the API key (checked 2026-11-30):** the key authenticates but the account has no
credit. `POST /v1/messages` returns `400 invalid_request_error`, "Your credit balance is too low to
access the Anthropic API" (`request_id: req_011ChZytKR9udtv3A2yqGhvL`). Failed attempts are logged
like any other call, so the blocker is part of the evidence rather than a gap in it. When the key is
funded, `python3 start.py --weeks 5-13 --live --backend api` re-runs every model-backed feature on
the API path; cached CLI-backed calls are kept and remain distinguishable by their stamp.

Cost control: every call is cached by request digest, so a rerun costs nothing and returns the same
bytes. `--live` is required before any new call is made; without it a cache miss raises rather than
spending.

## Completion criteria
| Criterion | Met by |
|---|---|
| Three-stage pipeline that can actually refuse work | `tests/test_factory.py` — failing tests, build errors, secrets and out-of-scope files each block the commit |
| Automation runs a week on its own branch | `factory/automation.py`; `logs/factory/week-NN.json` per run |
| One file starts it | `start.py` |
| Real API integration through a utility class | `sip/llm.py`; `tests/test_llm.py` asserts request shape, cache replay, prompt logging and credit-failure handling |
| Prompts are recorded | `prompts/` tree + `logs/prompt_runs/` records, linked by digest |

## Verification
- `python3 -m unittest discover -s tests -t .` — 41 tests pass at this commit (13 week 4, 13 LLM, 15 factory).
- `python3 start.py --status` lists declared weeks, their branches and the last run outcome.
- The pipeline's own tests assert the negative cases: a feature whose tests fail, whose build raises,
  whose artifact contains a key, or whose provenance digest is unlogged does **not** reach a commit.
- The live API attempt was made and recorded; the resulting failure is quoted above with its
  `request_id` rather than described as untested.
