import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from src.ai.game_bible import validate_draft
from src.ai.prompt_director import chatgpt_web_chat, router_models


class GameBibleSourceTests(unittest.TestCase):
    def draft(self, source, model=""):
        return {
            "name": "PixelFantasy",
            "context": "Aether world",
            "style": "Bright Cozy 16-bit",
            "docs": "GDD",
            "assets": "",
            "pack": "pixelfantasy",
            "maximum": "24",
            "source": source,
            "model": model,
            "reference": "",
        }

    def test_all_three_sources_are_valid(self):
        for source in ("GPT Web", "Muse Web", "9Router"):
            with self.subTest(source=source):
                self.assertEqual(validate_draft(self.draft(source))["source"], source)

    def test_legacy_muse_chat_draft_migrates(self):
        self.assertEqual(validate_draft(self.draft("Muse Chat", "muse-chat"))["source"], "Muse Web")

    def test_unknown_source_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_draft(self.draft("Unknown provider"))

    def test_router_models_are_discovered_from_openai_compatible_endpoint(self):
        payload = {"data": [
            {"id": "cx/gpt-6-sol"},
            {"id": "cx/gpt-6-luna"},
            {"id": "bad model id"},
            {"id": "cx/gpt-6-sol"},
        ]}
        with patch.dict(os.environ, {"NINEROUTER_URL": "http://localhost:20128/v1"}):
            with patch("src.ai.prompt_director.urllib.request.urlopen", return_value=io.BytesIO(json.dumps(payload).encode())):
                self.assertEqual(router_models("test-key"), ("cx/gpt-6-luna", "cx/gpt-6-sol"))

    def test_gpt_web_requires_auto_worker(self):
        with patch("src.ai.prompt_director._gateway_json", return_value={"enabled": False}):
            with self.assertRaisesRegex(RuntimeError, "Auto Worker"):
                chatgpt_web_chat("Analyze this game")

    def test_gpt_web_creates_and_reads_structured_text_job(self):
        result = {"context": "Aether world", "style": "Bright Cozy", "assets": []}
        responses = [
            {"enabled": True},
            [{"enabled": True, "state": "online"}],
            {"id": "a" * 64, "status": "pending"},
            {"id": "a" * 64, "status": "complete", "dispatchState": "complete"},
            result,
        ]
        calls = []

        def fake_gateway(method="GET", query=None, payload=None, timeout=20):
            calls.append((method, query, payload))
            return responses.pop(0)

        with patch("src.ai.prompt_director._gateway_json", side_effect=fake_gateway):
            reply = chatgpt_web_chat("Analyze this game", timeout=2)
        self.assertEqual(json.loads(reply), result)
        self.assertEqual(calls[2][2]["kind"], "text")
        self.assertEqual(calls[2][2]["required"], ["context", "style", "assets"])


if __name__ == "__main__":
    unittest.main()
