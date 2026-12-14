import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from llm_squad import client
from llm_squad.providers import PROVIDERS, get_provider


class ProviderTests(unittest.TestCase):
    def test_known_providers(self):
        for name in ("deepseek", "gemini", "qwen", "kimi", "glm", "openai", "grok"):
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


if __name__ == "__main__":
    unittest.main()
