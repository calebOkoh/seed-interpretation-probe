# Week 3 (D1->D2 prep): Case Schema

This documents the JSON schema shared by all 12 reservation specifications
(P1 13 Week Plan, Week 3: "12 distinct reservation specifications, 4
development and 8 final evaluation"). The schema is identical across the
development split (owned here) and the final-evaluation split (owned by a
parallel effort); no field is added or removed between splits.

## Fields

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Case identifier, e.g. `DEV-01`, `FINAL-07`. Stable once assigned. |
| `version` | string | Semantic-ish version string, e.g. `"1.0"`. See the versioning rule below. |
| `split` | string | `"development"` or `"final"`. Fixed per case; never changes after creation. |
| `title` | string | Short human-readable name for the case. |
| `seed` | string | The natural-language reservation specification handed to the coding agent. It is genuinely ambiguous and must read like an ordinary requirement: no meta-commentary, no announcement of its own ambiguity, no hint at where the gap is. This is the text that, per the Week 2 conditions document, is given verbatim to the *original* condition and is the basis for the exported revised seed in the clarified conditions. |
| `ambiguities` | array | One or two genuine ambiguities in the seed (P1-03A: review for ambiguity). Each entry: |
| `ambiguities[].id` | string | Local id, e.g. `A1`. |
| `ambiguities[].dimension` | string | One of `interval`, `capacity`, `date` — the kind of reservation-rule gap (P1 13 Week Plan, Week 12: scope is dates, intervals and capacity only). |
| `ambiguities[].excerpt` | string | Verbatim words copied from `seed` that carry the ambiguity. |
| `ambiguities[].interpretation_a` / `interpretation_b` | string | Two plausible, mutually exclusive plain-English readings of the excerpt. |
| `ambiguities[].separating_input` | string | A concrete input on which interpretation A and interpretation B produce different outcomes (the behavioral counterexample input, per the Week 1 motivating example and Week 4's generator). |
| `intended_behavior` | array | Behavioral facts about the case, labeled **before any tool use** (P1 13 Week Plan, Week 3). Each entry: |
| `intended_behavior[].id` | string | Local id, e.g. `F1`. |
| `intended_behavior[].statement` | string | One checkable behavioral fact. If the fact depends on resolving an ambiguity that the canonical reservation rules do not settle, the statement describes the undecided question rather than asserting an answer — no intended behavior is invented (P1-03A). |
| `intended_behavior[].source` | string | `"canonical_rule"` if the canonical reservation rules settle the fact regardless of any open ambiguity; `"owner_pending"` if the fact depends on a decision the instructor (intent owner) has not yet made. |
| `intended_behavior[].resolves` | array of strings | The `ambiguities[].id` values this fact resolves, if any. A `canonical_rule` fact that is true under every interpretation (i.e. does not touch the ambiguity) has an empty list. |
| `public_acceptance_examples` | array | Concrete input/expected-output pairs visible to the coding agent during development. Each entry: |
| `public_acceptance_examples[].id` | string | Local id, e.g. `E1`. |
| `public_acceptance_examples[].input` | string | A concrete input. |
| `public_acceptance_examples[].expected` | string | The concrete expected outcome on that input. |
| `public_acceptance_examples[].derives_from` | array of strings | The `intended_behavior[].id` values that justify the expected outcome. A public example may only derive from facts already labeled, and in practice only from `canonical_rule` facts — deriving a public example from an `owner_pending` fact would assert an answer nobody has decided, which P1-03A forbids. |

## Versioning rule

`version` bumps (e.g. `"1.0"` -> `"1.1"` -> `"2.0"`) on **any** change to
`seed` or to `intended_behavior` (including turning an `owner_pending` fact
into a `canonical_rule` fact once the owner decides, or editing a
statement's wording). Changes to `title`, to `ambiguities` metadata, or to
`public_acceptance_examples` that do not change `seed` or
`intended_behavior` do not require a bump but should still be visible in
version control history. Once a case has been used in a build (Week 7
onward), its `seed` and `intended_behavior` are frozen for that build's
condition and start; a later correction creates a new version, not a
silent edit (Week 8 freeze manifest: "no tuning on final cases").

## Directory layout

| Path | Contents | Who may read it |
|---|---|---|
| `cases/development/` | The 4 development specifications (`DEV-01.json` ... `DEV-04.json`), their public acceptance examples and their tests | Everyone: clarification stage, runner, coding agent, author |
| `cases/final/public/` | The 8 final specifications' seed text and public acceptance examples only | Clarification stage, runner, coding agent |
| `cases/final/protected/` | **Sealed.** The 8 final specifications' protected tests and expected outputs | The Week 9 scoring harness only |

This mirrors `docs/week02/conditions_and_metrics.md` Section 4 (test
separation) and Section 4's sealing rule: no prompt, seed export,
clarification question, counterexample, public example or build workspace
may contain content read from `cases/final/protected/`; the build
workspace is built from `cases/final/public/` plus the exported seed and
nothing else; scoring reads the sealed directory only after the artifact
is frozen. This document does not create or populate `cases/final/`; that
split is owned separately.

## Development-case-specific note

The 4 development cases in `cases/development/` additionally keep their
public acceptance examples derived **only** from `canonical_rule` facts
(`intended_behavior[].source == "canonical_rule"`). Every `owner_pending`
fact in a development case is a flagged, unresolved gap awaiting the
instructor's decision (tracked in `docs/week03/fact_matrix.md`), not a
silently assumed answer.
