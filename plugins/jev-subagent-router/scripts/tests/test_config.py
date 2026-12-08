import unittest
from pathlib import Path

from jev_router.config import Config


class ConfigTest(unittest.TestCase):
    def test_defaults_when_unset(self):
        self.assertEqual(Config.from_env({}), Config())

    def test_reads_and_parses_values(self):
        config = Config.from_env(
            {
                "JEV_ROUTER_MODE": "enforce",
                "TYPESAFE_BASE_URL": "https://example.test/",
                "JEV_MIN_CONFIDENCE": "0.8",
                "JEV_RESPECT_EXPLICIT": "0",
                "JEV_MAX_PROMPT_CHARS": "100",
                "JEV_ROUTER_LOG": "/tmp/x.jsonl",
            }
        )
        self.assertTrue(config.enforce)
        self.assertEqual(config.base_url, "https://example.test")
        self.assertEqual(config.min_confidence, 0.8)
        self.assertFalse(config.respect_explicit)
        self.assertEqual(config.max_prompt_chars, 100)
        self.assertEqual(config.log_path, Path("/tmp/x.jsonl"))

    def test_invalid_numbers_fall_back_to_defaults(self):
        config = Config.from_env({"JEV_MIN_CONFIDENCE": "high", "JEV_TIMEOUT_S": ""})
        self.assertEqual(config.min_confidence, Config.min_confidence)
        self.assertEqual(config.timeout_s, Config.timeout_s)


if __name__ == "__main__":
    unittest.main()
