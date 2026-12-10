# Seed Interpretation Probe

CISC 699 P1. Research question: does showing behavioral counterexamples improve
clarification quality and generated behavior compared with ordinary
clarification questions?

## Policy

- Python >= 3.10, standard library only. No pip installs, no third-party
  dependencies anywhere in this repo.
- Secrets live in `.env`, which is git-ignored and must never be printed,
  read into logs, or committed.

## Environment checklist

```
python3 env_check.py          # human-readable table, exit 0 if all checks pass
python3 env_check.py --json   # same checks as JSON
```

## How to run

```
python3 start.py --view       seed, question, counterexample and build results per case
python3 start.py --view DEV-01   the same, for one case
python3 start.py --status     environment, case set, split and leakage checks
python3 start.py --examples   one valid and one rejected counterexample
python3 start.py --pilot      both clarification workflows, exports revised seeds
python3 start.py --run        controlled builds, offline stand-in agent (free)
python3 start.py --findings   preliminary cost and clarification findings
python3 start.py --all        everything above
python3 start.py --live       controlled builds against the real agent (costs API credit)

python3 -m unittest discover -s tests -t .
```

`--live` is the only command that spends money; it is excluded from `--all`.

## Repo layout

```
start.py                single entry point
env_check.py            environment checklist
sip/                    rules, interpretation, counterexamples, decisions, export, runner, agent
cases/development/      4 development cases (public)
cases/final/public/     8 final specifications, seeds only
cases/final/protected/  SEALED answers; Week 9 scoring harness only
artifacts/              pilot, example and run outputs
logs/prompt_runs/       every model call, with request_id and usage
docs/, Notes/           write-ups and weekly notes
supporting documents/   course handbook and project plan
```
