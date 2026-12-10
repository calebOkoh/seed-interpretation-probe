"""Live coding-agent adapter (Week 7, closing the simulated-agent gap).

Standard library only. Sends a seed to the model, asks for an implementation of the
reservation rule it describes, executes the returned code against the public development
checks, and feeds failures back on the next attempt -- the same loop a coding agent runs.

Controls that matter for the study:

* The prompt contains the seed text and nothing else about the case: no interpretation
  list, no intended behavior, no protected content.
* The same prompt template and the same feedback text are used for all three conditions.
  Only the seed differs, which is the independent variable.
* Every call is logged to logs/prompt_runs/ with its request_id, usage and latency.

Generated code is executed locally with a reduced builtins namespace. It is model output
run in a disposable container; treat it accordingly.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "logs" / "prompt_runs"
API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
MODEL = "claude-haiku-5-5"
MAX_TOKENS = 1500

SYSTEM = (
    "You are a coding agent. You implement a reservation rule exactly as the specification "
    "describes it. Reply with a single Python code block and no prose."
)

TEMPLATE = """Specification:
{seed}

Write a Python function with this exact signature:

    def decide(booking: dict) -> str

`booking` has these keys: {keys}.
Return one of: {outputs}.

Rules:
- Use only the standard library.
- Define `decide` at module level. No other output.
{feedback}"""

SAFE_BUILTINS = {
    "abs": abs, "all": all, "any": any, "bool": bool, "dict": dict, "divmod": divmod,
    "enumerate": enumerate, "float": float, "int": int, "len": len, "list": list,
    "max": max, "min": min, "range": range, "round": round, "sorted": sorted,
    "str": str, "sum": sum, "tuple": tuple, "zip": zip, "isinstance": isinstance,
    "__import__": __import__,
}


class AgentCallError(RuntimeError):
    """A live agent call failed. Retained as evidence, never smoothed over."""


@dataclass
class AgentResult:
    code: str
    decide: object
    request_id: str | None
    usage: dict
    latency_seconds: float


def _load_key() -> str:
    from tools.model_request import load_api_key  # type: ignore

    key = load_api_key()
    if key is None:
        raise AgentCallError("no API key found in .env under 'claude_api'")
    return key


def _log(record: dict) -> Path:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = record["timestamp"].replace(":", "").replace("-", "")
    path = LOG_DIR / f"{stamp}_{record['case_id']}_{record['condition']}_a{record['attempt']}.json"
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return path


def extract_code(text: str) -> str:
    blocks = re.findall(r"```(?:python)?\n(.*?)```", text, re.DOTALL)
    return (blocks[0] if blocks else text).strip()


def compile_decide(code: str):
    namespace: dict = {"__builtins__": SAFE_BUILTINS}
    exec(compile(code, "<agent>", "exec"), namespace)  # noqa: S102 - model output, sandboxed container
    fn = namespace.get("decide")
    if not callable(fn):
        raise AgentCallError("generated code does not define a callable `decide`")
    return fn


def call_agent(seed: str, keys: list[str], outputs: list[str], feedback: str,
               *, case_id: str, condition: str, attempt: int, key: str) -> AgentResult:
    prompt = TEMPLATE.format(
        seed=seed,
        keys=", ".join(f"`{k}`" for k in keys),
        outputs=", ".join(f"`{o}`" for o in outputs),
        feedback=("\nThe previous attempt failed these public checks; fix them:\n" + feedback)
        if feedback else "",
    )
    body = json.dumps({
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "system": SYSTEM,
        "messages": [{"role": "user", "content": prompt}],
    }).encode("utf-8")
    req = urllib.request.Request(
        API_URL, data=body, method="POST",
        headers={"content-type": "application/json", "anthropic-version": API_VERSION,
                 "x-api-key": key},
    )
    started = time.monotonic()
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "purpose": "week07 live coding-agent build",
        "case_id": case_id, "condition": condition, "attempt": attempt,
        "model": MODEL, "prompt": prompt,
    }
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        latency = time.monotonic() - started
        text = "".join(b.get("text", "") for b in payload.get("content", []))
        record |= {"status": "ok", "request_id": resp.headers.get("request-id"),
                   "usage": payload.get("usage", {}), "latency_seconds": round(latency, 3),
                   "response_text": text}
        _log(record)
        code = extract_code(text)
        return AgentResult(code=code, decide=compile_decide(code),
                           request_id=record["request_id"], usage=record["usage"],
                           latency_seconds=round(latency, 3))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        record |= {"status": "http_error", "http_status": exc.code,
                   "request_id": exc.headers.get("request-id") if exc.headers else None,
                   "error": detail}
        _log(record)
        raise AgentCallError(f"HTTP {exc.code}: {detail}") from exc
    except AgentCallError:
        record |= {"status": "unusable_output"}
        _log(record)
        raise
    except Exception as exc:
        record |= {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
        _log(record)
        raise AgentCallError(str(exc)) from exc


class LiveAgentAdapter:
    """The real coding agent: one API call per build attempt."""

    simulated = False

    def __init__(self) -> None:
        self.key = _load_key()

    def build(self, ctx, attempt: int, spec: dict, feedback: str = "") -> dict:
        result = call_agent(
            ctx.seed_text, spec["keys"], spec["outputs"], feedback,
            case_id=ctx.case_id, condition=ctx.condition, attempt=attempt, key=self.key,
        )
        return {
            "attempt": attempt,
            "code": result.code,
            "decide": result.decide,
            "request_id": result.request_id,
            "usage": result.usage,
            "latency_seconds": result.latency_seconds,
            "simulated_agent": False,
        }
