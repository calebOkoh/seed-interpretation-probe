# Research Question, Fixed Scope, and Environment Checklist

## 1. Research question

> Does showing behavioral counterexamples improve clarification quality and generated behavior compared with ordinary clarification questions?

This question frames the ambiguity study for P1 Seed Interpretation Probe: when a specification seed is ambiguous, does giving the intent owner a *behavioral counterexample* (a concrete input on which two plausible interpretations disagree) lead to better clarification and better downstream generated behavior than simply asking an ordinary clarification question with no counterexample? The comparison is against a question-only baseline, not against no clarification at all (P1 13 Week Plan, Week 10). The study operationalizes "ambiguity" using the overlapping-booking reservation example that Week 1 instructs reproducing, and resolves it only through confirmed intent-owner decisions, not invented behavior (P1 13 Week Plan, Week 1).

## 2. Fixed scope

**In scope (plan's stated limitation):**
- Text seeds for reservation rules only: dates, intervals and capacity (P1 13 Week Plan, Week 12).
- One model provider, one coding-agent adapter, and a local interface (P1 13 Week Plan, Week 12).

**Out of scope (plan's stated limitation):**
- No screenshot understanding (P1 13 Week Plan, Week 12).
- No general requirements platform (P1 13 Week Plan, Week 12).

**Fixed structural facts:**
- 12 specifications total, split 4 development / 8 final evaluation (P1 13 Week Plan, Week 3).
- Three seed conditions: original, question-only, counterexample (P1 13 Week Plan, Week 2).
- 48 planned builds: 8 (final evaluation) specifications x 3 conditions x 2 starts (P1 13 Week Plan, Week 9).

**Not yet fixed by the Week 1 plan row — fixed in Week 2 (D1):**
- The precise question limits, metrics, and test separation for the three seed conditions — Week 2's objective is explicitly to "define the three seed conditions, question limits, metrics and test separation" (P1 13 Week Plan, Week 2).
- The 48-build feasibility estimate from a small timing check (P1 13 Week Plan, Week 2).
- Hours, risks, and access plan, and the comparison/reference evidence/resources/completion criteria that make up the D1 package (P1 13 Week Plan, Week 2).

Anything not listed above as either an in-scope/out-of-scope limitation or a fixed structural fact is "not fixed by the Week 1 plan row."

## 3. Environment checklist

| Item | Verification |
|---|---|
| Python >= 3.10 | `python3 --version` reports 3.10 or higher |
| stdlib only, no third-party dependencies | No `requirements.txt`/lockfile entries beyond stdlib; `python3 -c "import ast,sys"`-style imports succeed with a bare interpreter |
| Git repository on branch `fresh/weekN` | `git rev-parse --abbrev-ref HEAD` matches `fresh/week1` (this week) |
| `.env` present and git-ignored, no key material committed | `test -f .env` succeeds; `git check-ignore .env` succeeds; `git log --all -- .env` returns no commits |
| `logs/prompt_runs/` exists for model-call records | `test -d logs/prompt_runs` succeeds (create if absent) |
| Tests runnable via unittest discovery | `python3 -m unittest discover -s tests -t .` exits 0 |

This checklist covers only what the Week 1 row requires to "stand up a working Python/Git repository with a verified model request" (P1 13 Week Plan, Week 1); it does not fix metrics, conditions, or build counts, which the plan assigns to Week 2 (D1).
