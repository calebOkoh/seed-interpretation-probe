"""LlmClient — the project's single model-provider utility (Anthropic Messages API).

Backends
  `api`  HTTPS POST to api.anthropic.com/v1/messages with `claude_api` from .env. The study is
         pinned to this backend: the probe (ambiguity extraction and interpretation generation)
         runs on it and on nothing else.
  `cli`  the local `claude` CLI in non-interactive mode. Same provider and model family, different
         transport and billing. Used only where the API key has no credit; every artifact and log
         record names the backend that served it so the two never mix silently.

Every call is cached by request digest, so a rerun is free and byte-reproducible, and every call
is appended to the prompt log (`logs/prompt_runs/`) with the exact request, response, usage and
cost. Stdlib only: there is no pip in the project environment, so raw HTTPS rather than the SDK.
"""

import hashlib
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENDPOINT = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
MODEL = "claude-opus-5"

# USD per million tokens (input, output), Anthropic first-party API rates.
PRICE_PER_MTOK = {"claude-opus-5": (5.0, 25.0), "claude-sonnet-5": (3.0, 15.0), "claude-haiku-4-5": (1.0, 5.0)}
RETRYABLE = {429, 500, 502, 503, 529}


class LlmError(Exception):
    """Base class for model-provider failures."""


class LlmUnavailable(LlmError):
    """The provider refused or could not serve the call (auth, credit, quota, transport)."""

    def __init__(self, message, *, status=None, error_type=None, request_id=None):
        super().__init__(message)
        self.status, self.error_type, self.request_id = status, error_type, request_id

    def as_record(self):
        return {"error": str(self), "status": self.status, "error_type": self.error_type,
                "request_id": self.request_id}


class LlmInvalidResponse(LlmError):
    """The call succeeded but the body was not the shape the caller requires."""


def load_env(path=None):
    """Read simple KEY=value lines from .env. Never logged, never committed (.gitignore)."""
    path = Path(path) if path else ROOT / ".env"
    if not path.exists():
        return {}
    env = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            env[key.strip()] = value.strip().strip("'\"")
    return env


def cost_usd(model, usage):
    """Estimate USD for one call from its token usage; None when the model price is unknown."""
    if model not in PRICE_PER_MTOK:
        return None
    rate_in, rate_out = PRICE_PER_MTOK[model]
    billed_in = usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0) + \
        usage.get("cache_read_input_tokens", 0)
    return round(billed_in / 1e6 * rate_in + usage.get("output_tokens", 0) / 1e6 * rate_out, 6)


class LlmResponse:
    """One completed model call plus the evidence needed to cite it."""

    def __init__(self, text, *, model, backend, usage, cost, digest, request_id=None, replayed=False):
        self.text, self.model, self.backend = text, model, backend
        self.usage, self.cost_usd, self.digest = usage, cost, digest
        self.request_id, self.replayed = request_id, replayed

    def json(self):
        """Parse the response text as JSON, tolerating a ```json fence."""
        body = self.text.strip()
        if body.startswith("```"):
            body = body.split("\n", 1)[1].rsplit("```", 1)[0]
        try:
            return json.loads(body)
        except json.JSONDecodeError as exc:
            raise LlmInvalidResponse(f"response is not JSON: {exc}") from exc

    def provenance(self):
        """Stamp recorded on every artifact built from this call."""
        return {"backend": self.backend, "model": self.model, "digest": self.digest,
                "request_id": self.request_id, "replayed": self.replayed, "cost_usd": self.cost_usd}


class LlmClient:
    """Single entry point for model calls. One provider, one pinned model, every call logged."""

    def __init__(self, backend="api", *, model=MODEL, max_tokens=4000, effort="high", env_path=None,
                 cache_dir=None, log_dir=None, allow_live=True, transport=None):
        if backend not in ("api", "cli"):
            raise ValueError(f"unknown backend {backend!r}")
        self.backend, self.model, self.max_tokens, self.effort = backend, model, max_tokens, effort
        self.cache_dir = Path(cache_dir) if cache_dir else ROOT / "logs" / "llm_cache"
        self.log_dir = Path(log_dir) if log_dir else ROOT / "logs" / "prompt_runs"
        self.allow_live = allow_live          # False => replay-only; a cache miss raises
        self.transport = transport            # test seam: callable(body) -> (status, payload, request_id)
        self._key = load_env(env_path).get("claude_api") or os.environ.get("ANTHROPIC_API_KEY")

    # ---------------------------------------------------------------- public

    def complete(self, prompt, *, tag, system=None, max_tokens=None, schema=None):
        """Run one prompt and return an LlmResponse. `tag` names the call in cache and log."""
        body = self._body(prompt, system, max_tokens or self.max_tokens, schema)
        digest = hashlib.sha256(
            json.dumps({"backend": self.backend, **body}, sort_keys=True).encode()).hexdigest()[:16]
        cached = self._read_cache(digest)
        if cached:
            return LlmResponse(cached["text"], model=cached["model"], backend=cached["backend"],
                               usage=cached["usage"], cost=cached.get("cost_usd"), digest=digest,
                               request_id=cached.get("request_id"), replayed=True)
        if not self.allow_live:
            raise LlmUnavailable(f"replay-only client: no cached call for {tag} ({digest})",
                                 error_type="cache_miss")
        started = time.time()
        try:
            text, usage, request_id = self._call(body, prompt, system)
        except LlmUnavailable as exc:
            self._log(tag, digest, body, prompt, None, failure=exc.as_record(),
                      seconds=round(time.time() - started, 3))
            raise
        response = LlmResponse(text, model=self.model, backend=self.backend, usage=usage,
                               cost=cost_usd(self.model, usage), digest=digest, request_id=request_id)
        self._write_cache(digest, tag, response)
        self._log(tag, digest, body, prompt, response, seconds=round(time.time() - started, 3))
        return response

    def complete_json(self, prompt, *, tag, schema, system=None, max_tokens=None, attempts=2):
        """Run one prompt that must return JSON matching `schema`; bounded retry on parse failure."""
        last = None
        for attempt in range(attempts):
            response = self.complete(prompt if attempt == 0 else prompt + "\n\nReturn JSON only.",
                                     tag=tag if attempt == 0 else f"{tag}-retry{attempt}",
                                     system=system, max_tokens=max_tokens, schema=schema)
            try:
                return response.json(), response
            except LlmInvalidResponse as exc:
                last = exc
        raise last

    # --------------------------------------------------------------- internal

    def _body(self, prompt, system, max_tokens, schema):
        # No `temperature`: sampling parameters are rejected with a 400 on Claude Opus 5.
        body = {"model": self.model, "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}]}
        if system:
            body["system"] = system
        output_config = {"effort": self.effort}
        if schema:
            output_config["format"] = {"type": "json_schema", "schema": schema}
        body["output_config"] = output_config
        return body

    def _call(self, body, prompt, system):
        return self._call_cli(body, prompt, system) if self.backend == "cli" else self._call_api(body)

    def _call_api(self, body, retries=3):
        if not self._key:
            raise LlmUnavailable("no API key: set `claude_api` in .env", error_type="missing_key")
        for attempt in range(retries):
            status, payload, request_id = (self.transport(body) if self.transport
                                           else self._post(body))
            if status == 200:
                text = "".join(b.get("text", "") for b in payload.get("content", [])
                               if b.get("type") == "text")
                if payload.get("stop_reason") == "refusal":
                    raise LlmUnavailable("model refused the request", status=200,
                                         error_type="refusal", request_id=request_id)
                return text, payload.get("usage", {}), payload.get("id") or request_id
            error = payload.get("error", {}) if isinstance(payload, dict) else {}
            message = error.get("message", str(payload)[:300])
            if status in RETRYABLE and attempt < retries - 1:
                time.sleep(2 ** attempt)
                continue
            raise LlmUnavailable(message, status=status, error_type=error.get("type"),
                                 request_id=payload.get("request_id") or request_id)
        raise LlmUnavailable("retries exhausted", error_type="retries_exhausted")

    def _post(self, body):
        request = urllib.request.Request(
            ENDPOINT, data=json.dumps(body).encode(),
            headers={"x-api-key": self._key, "anthropic-version": API_VERSION,
                     "content-type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return response.status, json.load(response), response.headers.get("request-id")
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode(errors="replace")
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                payload = {"error": {"message": raw[:300]}}
            return exc.code, payload, exc.headers.get("request-id")
        except OSError as exc:
            raise LlmUnavailable(f"transport failure: {exc}", error_type="transport") from exc

    def _call_cli(self, body, prompt, system):
        command = ["claude", "-p", prompt, "--output-format", "json", "--model", self.model]
        if system:
            command += ["--append-system-prompt", system]
        environment = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
        try:
            done = subprocess.run(command, capture_output=True, text=True, timeout=900, env=environment)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise LlmUnavailable(f"cli backend failed: {exc}", error_type="transport") from exc
        if done.returncode != 0:
            raise LlmUnavailable(f"cli exit {done.returncode}: {done.stderr[:300]}",
                                 status=done.returncode, error_type="cli_error")
        try:
            payload = json.loads(done.stdout)
        except json.JSONDecodeError as exc:
            raise LlmUnavailable(f"cli returned non-JSON: {exc}", error_type="cli_error") from exc
        if payload.get("is_error"):
            raise LlmUnavailable(str(payload.get("result"))[:300], error_type="cli_error",
                                 request_id=payload.get("session_id"))
        usage = dict(payload.get("usage", {}))
        usage["reported_cost_usd"] = payload.get("total_cost_usd")
        return payload.get("result", ""), usage, payload.get("session_id")

    # ------------------------------------------------------------ cache / log

    def _cache_path(self, digest):
        return self.cache_dir / self.backend / f"{digest}.json"

    def _read_cache(self, digest):
        path = self._cache_path(digest)
        return json.loads(path.read_text()) if path.exists() else None

    def _write_cache(self, digest, tag, response):
        path = self._cache_path(digest)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"digest": digest, "tag": tag, "backend": response.backend,
                                    "model": response.model, "usage": response.usage,
                                    "cost_usd": response.cost_usd, "request_id": response.request_id,
                                    "text": response.text}, indent=2) + "\n")

    def _log(self, tag, digest, body, prompt, response, *, failure=None, seconds=None):
        """Append the exact prompt and outcome to the prompt log — the project's call evidence."""
        self.log_dir.mkdir(parents=True, exist_ok=True)
        record = {"tag": tag, "digest": digest, "backend": self.backend, "model": self.model,
                  "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": seconds,
                  "request": {k: v for k, v in body.items() if k != "messages"},
                  "prompt": prompt, "system": body.get("system")}
        if response is not None:
            record |= {"outcome": "ok", "usage": response.usage, "cost_usd": response.cost_usd,
                       "request_id": response.request_id, "response_text": response.text}
        else:
            record |= {"outcome": "failed", "failure": failure}
        safe_tag = tag.replace("/", "_")
        (self.log_dir / f"{safe_tag}-{digest}.json").write_text(json.dumps(record, indent=2) + "\n")
