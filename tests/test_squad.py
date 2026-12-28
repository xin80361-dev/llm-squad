import io
import json
import os
import sys
import time
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from llm_squad import client
from llm_squad.config import default_providers, load_config, resolve_providers
from llm_squad.providers import PROVIDERS, get_provider


class ProviderTests(unittest.TestCase):
    def test_known_providers(self):
        for name in ("deepseek", "gemini", "qwen", "kimi", "glm", "openai", "grok", "doubao"):
            self.assertIn(name, PROVIDERS)

    def test_unknown_provider(self):
        with self.assertRaises(ValueError):
            get_provider("nope")

    def test_missing_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(client.ProviderError):
                client.chat("deepseek", "hi")

    def test_openai_wire(self):
        fake = {"choices": [{"message": {"content": "hello"}}]}
        with mock.patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test"}), \
                mock.patch.object(client, "_request", return_value=fake) as req:
            self.assertEqual(client.chat("deepseek", "hi"), "hello")
            url = req.call_args[0][0]
            self.assertTrue(url.endswith("/chat/completions"))

    def test_gemini_wire(self):
        fake = {"candidates": [{"content": {"parts": [{"text": "hi "}, {"text": "there"}]}}]}
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test"}), \
                mock.patch.object(client, "_request", return_value=fake) as req:
            self.assertEqual(client.chat("gemini", "hi"), "hi there")
            self.assertIn(":generateContent", req.call_args[0][0])


def _http_error(code):
    return urllib.error.HTTPError(
        "https://example.test", code, "err", None, io.BytesIO(b"detail"))


class _FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return json.dumps({"ok": True}).encode()


class RetryTests(unittest.TestCase):
    def test_retries_rate_limit_then_succeeds(self):
        calls = {"n": 0}

        def flaky(req, timeout=None):
            calls["n"] += 1
            if calls["n"] < 3:
                raise _http_error(429)
            return _FakeResponse()

        with mock.patch.object(client.urllib.request, "urlopen", flaky):
            data = client._request("https://example.test", "k", {"a": 1},
                                   retries=2, _sleep=lambda s: None)
        self.assertEqual(data, {"ok": True})
        self.assertEqual(calls["n"], 3)

    def test_no_retry_on_bad_request(self):
        calls = {"n": 0}

        def bad(req, timeout=None):
            calls["n"] += 1
            raise _http_error(400)

        with mock.patch.object(client.urllib.request, "urlopen", bad):
            with self.assertRaises(client.ProviderError) as ctx:
                client._request("https://example.test", "k", {"a": 1},
                                retries=2, _sleep=lambda s: None)
        self.assertEqual(ctx.exception.status, 400)
        self.assertEqual(calls["n"], 1)

    def test_gives_up_after_retries(self):
        with mock.patch.object(client.urllib.request, "urlopen",
                               side_effect=lambda req, timeout=None: (_ for _ in ()).throw(_http_error(503))):
            with self.assertRaises(client.ProviderError):
                client._request("https://example.test", "k", {"a": 1},
                                retries=1, _sleep=lambda s: None)


class SquadTests(unittest.TestCase):
    def test_parallel_keeps_order_and_isolates_errors(self):
        def fake_chat(name, prompt, system="", retries=2, providers=None):
            time.sleep(0.05)
            if name == "deepseek":
                raise client.ProviderError("set DEEPSEEK_API_KEY first")
            return f"answer from {name}"

        start = time.monotonic()
        with mock.patch.object(client, "chat", fake_chat):
            results = client.squad(["gemini", "deepseek", "qwen"], "hi")
        elapsed = time.monotonic() - start
        self.assertEqual([r[0] for r in results], ["gemini", "deepseek", "qwen"])
        self.assertEqual(results[0][1], "answer from gemini")
        self.assertTrue(results[1][1].startswith("[error]"))
        self.assertLess(elapsed, 0.14)  # parallel: ~0.05s, not 0.15s serial




class ConfigTests(unittest.TestCase):
    def test_model_override_and_custom_provider(self):
        cfg = {"default_providers": ["Doubao", "myapi"],
               "providers": {
                   "doubao": {"model": "ep-123"},
                   "myapi": {"base_url": "https://example.com/v1/",
                             "env_key": "MY_API_KEY", "model": "m1"}}}
        providers = resolve_providers(cfg)
        self.assertEqual(providers["doubao"].default_model, "ep-123")
        self.assertEqual(providers["doubao"].env_key, "ARK_API_KEY")
        self.assertEqual(providers["myapi"].base_url, "https://example.com/v1")
        self.assertEqual(default_providers(cfg), ["doubao", "myapi"])
        self.assertEqual(default_providers({}), ["gemini", "deepseek"])

    def test_custom_provider_missing_fields(self):
        with self.assertRaises(ValueError):
            resolve_providers({"providers": {"x": {"model": "m"}}})

    def test_missing_config_is_empty_and_bad_json_errors(self):
        self.assertEqual(load_config("/nonexistent/llm-squad.json"), {})
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            f.write("{not json")
            path = f.name
        with self.assertRaises(ValueError):
            load_config(path)

if __name__ == "__main__":
    unittest.main()
