"""LlmClient tests: request shape, cache replay, prompt logging and provider-failure handling.

Deterministic: every call goes through the `transport` seam, so no test touches the network.
"""

import json
import tempfile
import unittest
from pathlib import Path

from sip.llm import LlmClient, LlmInvalidResponse, LlmUnavailable, cost_usd, load_env


def ok(text, usage=None):
    """A transport that answers 200 with `text` and records the bodies it was given."""
    seen = []

    def transport(body):
        seen.append(body)
        return 200, {"id": "msg_test", "content": [{"type": "text", "text": text}],
                     "stop_reason": "end_turn",
                     "usage": usage or {"input_tokens": 1000, "output_tokens": 200}}, "req_test"
    transport.seen = seen
    return transport


def fails(status, error_type, message):
    def transport(_body):
        return status, {"error": {"type": error_type, "message": message},
                        "request_id": "req_fail"}, "req_fail"
    return transport


class Client(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        (root / ".env").write_text("claude_api=test-key\n")
        self.kwargs = {"env_path": root / ".env", "cache_dir": root / "cache", "log_dir": root / "log"}

    def client(self, transport, **extra):
        return LlmClient(transport=transport, **self.kwargs, **extra)

    def test_request_omits_sampling_params_and_pins_model(self):
        # Claude Opus 5 rejects temperature/top_p/top_k with a 400, so they must never be sent.
        transport = ok("hello")
        self.client(transport).complete("hi", tag="t/one", system="be brief")
        body = transport.seen[0]
        self.assertEqual(body["model"], "claude-opus-5")
        self.assertEqual(body["messages"], [{"role": "user", "content": "hi"}])
        self.assertEqual(body["system"], "be brief")
        self.assertEqual(body["output_config"]["effort"], "high")
        for banned in ("temperature", "top_p", "top_k"):
            self.assertNotIn(banned, body)

    def test_schema_is_sent_as_structured_output_format(self):
        transport = ok('{"a": 1}')
        schema = {"type": "object", "properties": {"a": {"type": "integer"}}, "required": ["a"],
                  "additionalProperties": False}
        data, response = self.client(transport).complete_json("hi", tag="t/json", schema=schema)
        self.assertEqual(data, {"a": 1})
        self.assertEqual(transport.seen[0]["output_config"]["format"],
                         {"type": "json_schema", "schema": schema})
        self.assertFalse(response.replayed)

    def test_second_identical_call_is_replayed_not_re_billed(self):
        transport = ok("cached")
        client = self.client(transport)
        first = client.complete("same", tag="t/cache")
        second = client.complete("same", tag="t/cache")
        self.assertEqual(len(transport.seen), 1, "second call must come from cache")
        self.assertFalse(first.replayed)
        self.assertTrue(second.replayed)
        self.assertEqual((first.text, first.digest), (second.text, second.digest))

    def test_replay_only_client_refuses_a_cache_miss(self):
        with self.assertRaises(LlmUnavailable) as caught:
            self.client(ok("x"), allow_live=False).complete("unseen", tag="t/miss")
        self.assertEqual(caught.exception.error_type, "cache_miss")

    def test_prompt_log_records_the_exact_prompt_and_usage(self):
        self.client(ok("answer")).complete("the exact prompt text", tag="week05/probe")
        logs = list(Path(self.kwargs["log_dir"]).glob("*.json"))
        self.assertEqual(len(logs), 1)
        record = json.loads(logs[0].read_text())
        self.assertEqual(record["prompt"], "the exact prompt text")
        self.assertEqual(record["outcome"], "ok")
        self.assertEqual(record["response_text"], "answer")
        self.assertEqual(record["backend"], "api")
        self.assertEqual(record["usage"]["output_tokens"], 200)
        self.assertIsNotNone(record["cost_usd"])

    def test_insufficient_credit_raises_and_is_logged_as_a_failed_attempt(self):
        message = "Your credit balance is too low to access the Anthropic API."
        with self.assertRaises(LlmUnavailable) as caught:
            self.client(fails(400, "invalid_request_error", message)).complete("hi", tag="t/credit")
        self.assertEqual(caught.exception.status, 400)
        self.assertEqual(caught.exception.request_id, "req_fail")
        record = json.loads(next(Path(self.kwargs["log_dir"]).glob("*.json")).read_text())
        self.assertEqual(record["outcome"], "failed")
        self.assertIn("credit balance", record["failure"]["error"])

    def test_non_retryable_failure_is_not_retried(self):
        calls = []

        def transport(body):
            calls.append(body)
            return 401, {"error": {"type": "authentication_error", "message": "bad key"}}, None
        with self.assertRaises(LlmUnavailable):
            self.client(transport).complete("hi", tag="t/auth")
        self.assertEqual(len(calls), 1)

    def test_missing_key_fails_before_any_transport_call(self):
        calls = []
        client = LlmClient(transport=lambda body: calls.append(body), env_path="/nonexistent/.env",
                           cache_dir=self.kwargs["cache_dir"], log_dir=self.kwargs["log_dir"])
        client._key = None
        with self.assertRaises(LlmUnavailable) as caught:
            client.complete("hi", tag="t/nokey")
        self.assertEqual(caught.exception.error_type, "missing_key")
        self.assertEqual(calls, [])

    def test_fenced_json_is_parsed_and_junk_is_rejected(self):
        data, _ = self.client(ok('```json\n{"ok": true}\n```')).complete_json(
            "hi", tag="t/fence", schema={"type": "object"})
        self.assertEqual(data, {"ok": True})
        with self.assertRaises(LlmInvalidResponse):
            self.client(ok("not json at all")).complete_json("different prompt", tag="t/junk",
                                                             schema={"type": "object"}, attempts=1)

    def test_provenance_names_the_backend_that_served_the_call(self):
        response = self.client(ok("x")).complete("hi", tag="t/prov")
        self.assertEqual(response.provenance()["backend"], "api")
        self.assertEqual(response.provenance()["model"], "claude-opus-5")

    def test_cache_is_partitioned_by_backend(self):
        api = self.client(ok("from api"))
        api.complete("same prompt", tag="t/split")
        cli = LlmClient(backend="cli", transport=ok("unused"), **self.kwargs, allow_live=False)
        with self.assertRaises(LlmUnavailable):
            cli.complete("same prompt", tag="t/split")  # api cache must not serve cli


class Helpers(unittest.TestCase):
    def test_cost_counts_cached_input_tokens(self):
        usage = {"input_tokens": 1_000_000, "cache_read_input_tokens": 1_000_000,
                 "output_tokens": 1_000_000}
        self.assertEqual(cost_usd("claude-opus-5", usage), 35.0)  # (1+1)*$5 + 1*$25
        self.assertIsNone(cost_usd("unknown-model", usage))

    def test_load_env_strips_quotes_and_ignores_comments(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            path.write_text("# comment\nclaude_api='abc'\nOTHER = \"x\"\nbroken\n")
            self.assertEqual(load_env(path), {"claude_api": "abc", "OTHER": "x"})


if __name__ == "__main__":
    unittest.main()
