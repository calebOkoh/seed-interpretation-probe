#!/usr/bin/env python3
"""Start the Seed Interpretation Probe factory.

    python3 start.py --status              what the factory knows and what has run
    python3 start.py --week 5              run week 5 on branch week-05 (model calls replayed)
    python3 start.py --week 5 --live       allow real model calls (probe uses the Anthropic API)
    python3 start.py --weeks 5-13 --merge  run the remaining weeks, merging and tagging each
    python3 start.py --week 5 --dry-run    run code and validation only; commit nothing
"""

import argparse
import json
import sys

from factory import automation


def parse_weeks(text):
    if "-" in text:
        first, last = (int(part) for part in text.split("-", 1))
        return list(range(first, last + 1))
    return [int(part) for part in text.split(",")]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Seed Interpretation Probe factory")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--status", action="store_true", help="show declared weeks and last runs")
    target.add_argument("--week", type=int, help="run a single week")
    target.add_argument("--weeks", help="run a range or list, e.g. 5-13 or 5,6")
    parser.add_argument("--live", action="store_true",
                        help="permit real model calls; without it every call is replayed from cache")
    parser.add_argument("--backend", default="api", choices=("api", "cli"),
                        help="model backend for this run (the study is pinned to api)")
    parser.add_argument("--merge", action="store_true", help="merge each finished week into master and tag it")
    parser.add_argument("--dry-run", action="store_true", help="do not stage or commit anything")
    args = parser.parse_args(argv)

    if args.status:
        rows = automation.status()
        print(json.dumps(rows, indent=2))
        return 0

    weeks = [args.week] if args.week else parse_weeks(args.weeks)
    summaries = automation.run_weeks(weeks, live=args.live, backend=args.backend,
                                     merge=args.merge, commit=not args.dry_run)
    return 0 if all(s["status"] in ("ok", "no-features") for s in summaries) else 1


if __name__ == "__main__":
    sys.exit(main())
