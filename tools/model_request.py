"""Disposable model request (Week 1).

Standard library only. Sends one small request to the Anthropic Messages API to
verify that the environment can reach a model, and writes a provenance record to
logs/prompt_runs/. The API key is read from .env (key name: claude_api) and is
never printed, logged, or committed.

Usage:
    python3 tools/model_request.py            # dry run, no network, no cost
    python3 tools/model_request.py --live     # performs one real request
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = REPO_ROOT / ".env"
LOG_DIR = REPO_ROOT / "logs" / "prompt_runs"
ENV_KEY_NAME = "claude_api"
API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
MODEL = "claude-haiku-5-5"
MAX_TOKENS = 64

PROMPT = (
    "Reply with exactly one short sentence confirming you received this message. "
    "This is a disposable environment check for a research repository."
)


def load_api_key() -> str | None:
    """Read the API key from .env without echoing it anywhere."""
    if not ENV_PATH.exists():
        return None
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        if name.strip() == ENV_KEY_NAME:
            return value.strip().strip("'\"") or None
    return os.environ.get(ENV_KEY_NAME) or None


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def write_record(record: dict) -> Path:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = record["timestamp"].replace(":", "").replace("-", "")
    path = LOG_DIR / f"{stamp}_{record['digest']}.json"
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live",
        action="store_true",
        help="perform one real API request (costs money); otherwise dry run",
    )
    args = parser.parse_args()

    key = load_api_key()
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "purpose": "week01 disposable model request",
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "prompt": PROMPT,
        "digest": digest(PROMPT),
        "key_present": key is not None,
        "key_source": f".env:{ENV_KEY_NAME}" if key else None,
        "mode": "live" if args.live else "dry-run",
    }

    if not args.live:
        record["status"] = "dry-run"
        record["note"] = "No network call made. Re-run with --live to verify reachability."
        path = write_record(record)
        print(f"dry run: key_present={record['key_present']}; record -> {path}")
        return 0

    if key is None:
        record["status"] = "error"
        record["error"] = f"no API key found in {ENV_PATH.name} under '{ENV_KEY_NAME}'"
        path = write_record(record)
        print(f"ERROR: {record['error']}; record -> {path}", file=sys.stderr)
        return 1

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

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            record["status"] = "ok"
            record["http_status"] = resp.status
            record["request_id"] = resp.headers.get("request-id")
            record["response_id"] = payload.get("id")
            record["response_model"] = payload.get("model")
            record["usage"] = payload.get("usage")
            record["response_text"] = "".join(
                block.get("text", "") for block in payload.get("content", [])
            ).strip()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        record["status"] = "http_error"
        record["http_status"] = exc.code
        record["request_id"] = exc.headers.get("request-id") if exc.headers else None
        record["error"] = detail[:1000]
    except Exception as exc:  # noqa: BLE001 - record whatever actually happened
        record["status"] = "error"
        record["error"] = f"{type(exc).__name__}: {exc}"

    path = write_record(record)
    print(json.dumps({k: v for k, v in record.items() if k != "prompt"}, indent=2))
    print(f"record -> {path}")
    return 0 if record["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
