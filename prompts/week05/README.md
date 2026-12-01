# Week 5 prompts

| File | Role | Executed |
|---|---|---|
| `P1-05A.md` | Handbook Task A prompt, placeholders resolved to the actual pilot records | Framed the week's implementation; not sent as a single call |
| `P1-05B.md` | Handbook Task B verification prompt, placeholders resolved to the actual outputs and logs | **Yes** — `logs/prompt_runs/week05_P1-05B-889deaa61e121873.json` |

Shared prompts this week ran on (`../shared/`): `00-shared-instruction` (prepended to every project
prompt, per the handbook), `probe-system` and `probe-interpretations` (the probe, 4 calls),
`owner-surrogate-system` with `owner-question` and `owner-counterexample` (decision capture and
reference labels, 28 calls).

Every executed call is recorded in `../../logs/prompt_runs/` with its exact prompt, response, token
usage, cost and backend. Join those records to artifacts by **call digest**, not by tag: a replayed
call writes no new record, and tags from superseded protocol iterations remain in the directory
because the handbook requires original evidence to be preserved rather than replaced.
