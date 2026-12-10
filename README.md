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

## Tests

```
python3 -m unittest discover -s tests -t .
```

## Repo layout (Week 1)

```
README.md              this file
env_check.py            environment checklist script
docs/                   design notes and write-ups
examples/               small runnable examples
tests/                  unittest test suite
Notes/                  working notes
logs/prompt_runs/       recorded prompt/response runs
supporting documents/   course-provided handbook and project plan
```
