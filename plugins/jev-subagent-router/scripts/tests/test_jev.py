import unittest

from jev_router import jev
from jev_router.config import Config


def answer(choice, confidence=0.9):
    return {"type": "choice", "choice": choice, "confidence": confidence}


class BuildStateTest(unittest.TestCase):
    TOOL_INPUT = {"subagent_type": "Explore", "description": "find", "prompt": "x" * 20}

    def test_truncates_long_prompts(self):
        state = jev.build_state(self.TOOL_INPUT, Config(max_prompt_chars=5))
        self.assertEqual(state["task"], "xxxxx\n[truncated]")

    def test_omits_prompt_when_disabled(self):
        state = jev.build_state(self.TOOL_INPUT, Config(send_prompt=False))
        self.assertEqual(state, {"subagent_type": "Explore", "description": "find"})


class ParseAnswerTest(unittest.TestCase):
    def test_parses_both_questions(self):
        result = jev.parse_answer(
            {
                "answers": {"model": answer("opus", 1.0), "effort": answer("xhigh", 0.8)},
                "usage": {"input_tokens": 10},
            }
        )
        self.assertEqual(result.picks["model"], jev.Pick("opus", 1.0))
        self.assertEqual(result.picks["effort"].choice, "xhigh")
        self.assertEqual(result.usage, {"input_tokens": 10})

    def test_drops_refusals_and_unknown_choices(self):
        result = jev.parse_answer(
            {
                "answers": {"model": answer("sonnet"), "effort": {"type": "refusal"}},
            }
        )
        self.assertEqual(set(result.picks), {"model"})
        with self.assertRaises(jev.JevError):
            jev.parse_answer({"answers": {"model": answer("gpt"), "effort": {"type": "refusal"}}})


class AskTest(unittest.TestCase):
    def test_sends_policy_questions_to_configured_endpoint(self):
        sent = {}

        def transport(url, body, headers, timeout):
            sent.update(url=url, body=body, headers=headers, timeout=timeout)
            return {"answers": {"model": answer("haiku")}}

        config = Config(api_key="k", base_url="https://jev.test", timeout_s=2.0)
        result = jev.ask({"prompt": "list files"}, config, transport)

        self.assertEqual(sent["url"], "https://jev.test/v1/systemone")
        self.assertEqual(set(sent["body"]["questions"]), {"model", "effort"})
        self.assertEqual(sent["headers"]["Authorization"], "Bearer k")
        self.assertEqual(sent["timeout"], 2.0)
        self.assertEqual(result.picks["model"].choice, "haiku")


if __name__ == "__main__":
    unittest.main()
