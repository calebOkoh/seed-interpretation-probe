"""Small timing check for the 48-build feasibility estimate (Week 2).

Standard library only. Runs a few representative model calls, measures wall-clock
latency and token usage, and extrapolates to the predeclared 48 balanced builds
(8 specifications x 3 conditions x 2 starts; P1 13 Week Plan, Week 9).

The API key is read from .env (key name: claude_api) and is never printed or logged.

Usage:
    python3 tools/timing_check.py                 # dry run, no network, no cost
    python3 tools/timing_check.py --live          # 3 real calls
    python3 tools/timing_check.py --live -n 5     # 5 real calls
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = REPO_ROOT / "logs" / "timing"
API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
MODEL = "claude-haiku-5-5"
MAX_TOKENS = 600

sys.path.insert(0, str(REPO_ROOT / "tools"))
from model_request import load_api_key  # noqa: E402  (stdlib-only local import)

# A representative clarification-stage prompt: the Week 1 seed passage, asked for
# structured alternative interpretations. Sized like a real development case.
SEED = (
    "Reservations are made for a single contiguous time interval on a shared "
    "resource. A new booking request is accepted only if its interval may not "
    "overlap any existing, already accepted booking on that resource. Bookings "
    "are made in whole minutes. The resource has a capacity of one concurrent "
    "booking unless stated otherwise."
)
PROMPT = (
    "You are analysing an ambiguous software requirement.\n\n"
    f"Requirement:\n{SEED}\n\n"
    "Identify the single most consequential ambiguity. Give two plausible "
    "interpretations, each with the exact excerpt from the requirement that "
    "supports it, and one concrete input on which the two interpretations "
    "produce different behaviour. Answer as JSON with keys: ambiguity, "
    "interpretation_a, interpretation_b, separating_input."
)

# One build's model work, as currently understood. Stated as an assumption so the
# estimate can be corrected when the Week 7 runner exists.
CALLS_PER_BUILD = {
    "original": 1,
    "question_only": 3,
    "counterexample": 4,
}
BUILDS_PER_CONDITION = 16  # 8 specifications x 2 starts (P1 13 Week Plan, Week 9)


def one_call(key: str) -> dict:
    body = json.dumps(
        {
            "model": MODEL,
            "max_tokens": MAX_TOKENS,
            "messages": [{"role": "user", "content": PROMPT}],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "content-type": "application/json",
            "anthropic-version": API_VERSION,
            "x-api-key": key,
        },
        method="POST",
    )
    started = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            elapsed = time.monotonic() - started
            usage = payload.get("usage", {})
            return {
                "status": "ok",
                "seconds": round(elapsed, 3),
                "request_id": resp.headers.get("request-id"),
                "input_tokens": usage.get("input_tokens"),
                "output_tokens": usage.get("output_tokens"),
            }
    except urllib.error.HTTPError as exc:
        return {
            "status": "http_error",
            "seconds": round(time.monotonic() - started, 3),
            "http_status": exc.code,
            "request_id": exc.headers.get("request-id") if exc.headers else None,
            "error": exc.read().decode("utf-8", errors="replace")[:500],
        }
    except Exception as exc:  # noqa: BLE001 - record what actually happened
        return {
            "status": "error",
            "seconds": round(time.monotonic() - started, 3),
            "error": f"{type(exc).__name__}: {exc}",
        }


def extrapolate(median_seconds: float, median_in: float, median_out: float) -> dict:
    total_calls = sum(n * BUILDS_PER_CONDITION for n in CALLS_PER_BUILD.values())
    return {
        "calls_per_build_assumed": CALLS_PER_BUILD,
        "builds_per_condition": BUILDS_PER_CONDITION,
        "total_builds": BUILDS_PER_CONDITION * len(CALLS_PER_BUILD),
        "total_model_calls": total_calls,
        "median_seconds_per_call": median_seconds,
        "estimated_serial_minutes": round(total_calls * median_seconds / 60, 1),
        "estimated_input_tokens": int(total_calls * median_in),
        "estimated_output_tokens": int(total_calls * median_out),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="perform real calls (costs money)")
    parser.add_argument("-n", "--trials", type=int, default=3, help="number of calls (default 3)")
    args = parser.parse_args()

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "purpose": "week02 small timing check for 48-build feasibility",
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "trials_requested": args.trials,
        "prompt_chars": len(PROMPT),
        "mode": "live" if args.live else "dry-run",
    }

    if not args.live:
        record["status"] = "dry-run"
        record["note"] = "No network call made. Re-run with --live to measure."
        print(json.dumps(record, indent=2))
        return 0

    key = load_api_key()
    if key is None:
        print("ERROR: no API key found in .env under 'claude_api'", file=sys.stderr)
        return 1

    trials = [one_call(key) for _ in range(args.trials)]
    record["trials"] = trials
    ok = [t for t in trials if t["status"] == "ok"]
    record["ok_count"] = len(ok)
    record["failed_count"] = len(trials) - len(ok)

    if ok:
        record["median_seconds"] = statistics.median(t["seconds"] for t in ok)
        record["median_input_tokens"] = statistics.median(t["input_tokens"] for t in ok)
        record["median_output_tokens"] = statistics.median(t["output_tokens"] for t in ok)
        record["extrapolation"] = extrapolate(
            record["median_seconds"],
            record["median_input_tokens"],
            record["median_output_tokens"],
        )
        record["status"] = "ok"
    else:
        record["status"] = "no_successful_trials"

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = record["timestamp"].replace(":", "").replace("-", "")
    path = LOG_DIR / f"{stamp}_timing.json"
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))
    print(f"record -> {path}")
    return 0 if record["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
