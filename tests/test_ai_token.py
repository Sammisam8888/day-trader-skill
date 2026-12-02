"""The AI's login token reaches the CLI through sudo's environment, never argv."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _fake  # noqa: E402,F401
from _fake import reset  # noqa: E402

import brain  # noqa: E402


class Token(unittest.TestCase):
    def test_no_token_leaves_the_command_alone(self):
        reset()
        cmd = ["sudo", "-u", "u", "-H", "claude", "-p"]
        self.assertEqual(brain.with_token(cmd), (cmd, None))

    def test_a_saved_token_goes_through_the_environment_only(self):
        tok = "sk-ant-oat01-" + "x" * 40
        reset(CLAUDE_CODE_OAUTH_TOKEN=tok)
        cmd, env = brain.with_token(["sudo", "-u", "u", "-H", "claude", "-p"])
        self.assertEqual(cmd[:2], ["sudo", "--preserve-env=CLAUDE_CODE_OAUTH_TOKEN"])
        self.assertNotIn(tok, " ".join(cmd))
        self.assertEqual(env["CLAUDE_CODE_OAUTH_TOKEN"], tok)


if __name__ == "__main__":
    unittest.main()
