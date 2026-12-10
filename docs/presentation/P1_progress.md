# Seed Interpretation Probe — Progress Presentation

**Caleb Okoh-Aihe** · CIS-699 Applied Projects in Computer Science · P1

11 slides. Diagrams are Mermaid; they render in GitHub, VS Code and most markdown viewers.

---

## Slide 1 — Title

# Seed Interpretation Probe

**Does showing a behavioral counterexample get you a better answer than just asking a question?**

Caleb Okoh-Aihe
CIS-699 Applied Projects in Computer Science
Progress review — Weeks 1 through 7 of 13

---

## Slide 2 — The problem, in plain words

You write down what you want. Someone builds it. They build the wrong thing — and **nobody made a mistake.**

The words were simply ambiguous, and the builder picked a reading you never considered.

> "Bookings may not overlap."

Does a booking that **ends** at 10:00 collide with one that **starts** at 10:00?

The sentence does not say. Both answers are reasonable English. Only one is what you meant.

**This project asks:** when software needs that gap closed, is it better to *ask a question* — or to *show the behavior that differs*?

---

## Slide 3 — The example everything is built on

```mermaid
flowchart LR
    S["Rule:<br/>'Bookings may not overlap'"] --> A["Reading A<br/>half-open 9:00–10:00<br/><i>touching is fine</i>"]
    S --> B["Reading B<br/>closed 9:00–10:00<br/><i>touching collides</i>"]
    A --> T{"Test input:<br/>9–10 and 10–11"}
    B --> T
    T --> RA["A says: ACCEPT"]
    T --> RB["B says: REJECT"]
    RA --> D(["Same rule.<br/>Same input.<br/>Different behavior."])
    RB --> D
```

The two readings agree on *every ordinary case*. They disagree on exactly one input.

**That one input is the counterexample.** It turns an abstract argument about wording into a concrete choice between two outcomes.

---

## Slide 4 — The research question and the three conditions

**Question:** does showing behavioral counterexamples improve clarification quality and generated behavior, compared with ordinary clarification questions?

Every specification is built three ways. Same agent, same budget, same feedback — only the seed differs.

| Condition | What the builder receives | Role |
|---|---|---|
| **original** | the ambiguous text, unchanged | control — nobody asked anything |
| **question-only** | text + answers to plain questions | **the baseline to beat** |
| **counterexample** | text + answers to the *same* questions, each shown with the input that separates the readings | the treatment |

The only difference between the last two arms is the attachment. Identical question wording, identical limits.

---

## Slide 5 — How the system works, end to end

```mermaid
flowchart TD
    SPEC["Specification<br/>(ambiguous text)"] --> INT["Find the ambiguity<br/>two readings, each tied to<br/>exact words from the text"]
    INT --> RULES["Run both readings<br/>as real code over<br/>a grid of inputs"]
    RULES --> SPLIT{"Do they<br/>disagree?"}
    SPLIT -->|"no — ever"| REJ["REJECTED<br/>not a real ambiguity"]
    SPLIT -->|"yes, on one input"| CE["COUNTEREXAMPLE<br/>the separating input"]
    CE --> OWNER["Ask the intent owner<br/>(max 3 interactions)"]
    OWNER --> DEC{"Answered?"}
    DEC -->|"no"| UNRES["Carried as UNRESOLVED<br/>no requirement invented"]
    DEC -->|"yes"| SEED["Revised seed =<br/>original text + confirmed answers<br/><i>and nothing else</i>"]
    SEED --> BUILD["Coding agent builds<br/>fresh context, 3 attempts,<br/>disposable workspace"]
    UNRES --> BUILD
    BUILD --> SCORE["Score against the<br/>withheld boundary input"]
```

The rejection branch matters as much as the success branch: a tool that calls everything ambiguous is useless.

---

## Slide 6 — The states a build passes through

```mermaid
stateDiagram-v2
    [*] --> FreshContext: new build starts
    FreshContext --> Workspace: temp directory created
    Workspace --> Attempt: attempt 1 of 3
    Attempt --> Generated: agent returns code
    Generated --> PublicChecks: run the SAFE checks
    PublicChecks --> Retry: some failed
    Retry --> Attempt: feedback given, budget decremented
    PublicChecks --> HiddenCheck: all passed
    HiddenCheck --> Scored: compare to the owner's intent
    Attempt --> Exhausted: 3 attempts used
    Scored --> Reset
    Exhausted --> Reset
    Reset --> [*]: workspace destroyed, nothing carried forward
```

**The split that keeps it honest:**

- **Public checks** = the inputs where both readings *agree*. Safe to show the builder — they reveal nothing about the answer. Identical for all three conditions.
- **Hidden check** = the one input where the readings *differ*. Never shown. It is the score.

If the builder could see the hidden check, every condition would pass and the study would measure nothing.

---

## Slide 7 — What exists today (Weeks 1–7)

```mermaid
flowchart LR
    W1["W1 · Frame<br/>example + environment"] --> W2["W2 · D1<br/>conditions, metrics,<br/>48-build estimate"]
    W2 --> W3["W3 · Cases<br/>12 specs, 4 open / 8 sealed"]
    W3 --> W4["W4 · Generator<br/>counterexamples +<br/>rejection"]
    W4 --> W5["W5 · Owner<br/>decisions + seed export"]
    W5 --> W6["W6 · Tool<br/>one entry point"]
    W6 --> W7["W7 · Runner<br/>fair builds, real agent"]
    W7 -.-> W8["W8 · Freeze"]
    W8 -.-> W9["W9 · Final run"]
```

Every week is its own branch, its own note, and its own evidence. One command runs the whole thing:

```
python3 start.py --all
```

Python standard library only. No installs. 28 tests. 12 specifications. 8 of them sealed and never opened.

---

## Slide 8 — Does it actually work? One real run

12 builds against a **real** coding agent — it writes Python, the code is executed, failures are fed back, three attempts each.

```
DEV-01  all three conditions    →  all correct
DEV-02  all three conditions    →  all correct
DEV-03  unscored — the owner declined to answer
DEV-04  original        intended=false  got=true    ✗
DEV-04  question_only   intended=false  got=false   ✓
DEV-04  counterexample  intended=false  got=false   ✓
```

Same agent. Same 3-attempt budget. Same public feedback. **The unclarified seed built the wrong boundary behavior; both clarified seeds built the right one.**

This is the machinery working — **not a result.** Four practice cases, one run each, stand-in owner answers. The real comparison is Week 9 on the eight sealed specifications.

---

## Slide 9 — The difficulties, honestly

| # | What went wrong | What it cost | How it was handled |
|---|---|---|---|
| 1 | The planned model had been **retired** mid-project | first live call died, HTTP 404 | failure kept in the log with its request id; switched to a current model |
| 2 | The first draft seed **announced its own ambiguity** — it told the builder where the gap was | would have destroyed the control condition | caught in review; seeds now read like ordinary requirements |
| 3 | A practice case **rehearsed** one of the sealed cases | weakens the separation the study rests on | flagged, not quietly fixed — it is the owner's call |
| 4 | The rejection path was **fake**: the code always made two readings differ by construction | a "rejected example" would have been theatre | readings are now parsed from their own wording, so two phrasings of one rule genuinely collapse and get rejected |
| 5 | The builder was a **stub**, not a real agent | nothing was actually being built | real agent wired in; every call logged with usage and request id |
| 6 | Running without network produced **36 failures and zero matches** | looks exactly like a catastrophic result | it is a TLS failure, not a finding — being made explicit before it can mislead |
| 7 | The owner's rulings are **still outstanding** | 6 facts unanswered; 1 of 4 cases unscorable | answers are simulated and stamped as such; nothing is presented as confirmed |

The through-line: **a failure that is written down is evidence. A failure that is smoothed over is a lie.**

---

## Slide 10 — The work ahead

| Week | What happens | Why it matters |
|---|---|---|
| **8** | **Freeze.** Lock the prompts, cases, protocol, runner and analysis plan. Tag a release. Stop building. | you cannot tune a study while measuring it |
| **9** | **Run the real comparison.** 48 builds: 8 sealed specs × 3 conditions × 2 starts, randomized order, failures kept. | this is where the answer comes from |
| **10** | **D3.** Compare behavioral success and clarification effort against the question-only baseline. | an improvement must beat *asking*, not beat *nothing* |
| **11–13** | Package, reproduce, report, defend. | |

**Four controls still open before Week 9:** time and token caps per build; randomized condition order; wiring the sealed tests into scoring; and the owner's actual rulings.

**And the honest risk:** the counterexample arm may simply match the question-only arm. That is a publishable answer. It will be reported as it lands.

---

## Slide 11 — Scope, limits, and how to see it

**What this is:** reservation rules in plain text — dates, intervals, capacity. One model provider. One coding-agent adapter. A local command-line tool.

**What this is not:** a general requirements platform. No screenshots, no UI, no other domains.

**Reproduce everything in one command:**

```
python3 start.py --all
```

| Say this | Point at this |
|---|---|
| "The tool finds the ambiguity" | `examples` block — `a=free b=fee` |
| "It refuses fake ambiguities" | `rejected: REJECT-01 identical_interpretations` |
| "All three conditions are treated identically" | `identical_budgets: true`, `identical_public_feedback: true` |
| "Clarification changed what got built" | the DEV-04 rows on slide 8 |
| "Nothing here is a final result yet" | the `PRELIMINARY` banner in the findings block |

**Thank you — questions.**
