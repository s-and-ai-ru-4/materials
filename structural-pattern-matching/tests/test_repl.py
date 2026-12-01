import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import repl


GREETING = 'Type "help" for more information, "exit" or "quit" to finish.\n'


def run_main(module, commands):
    output = io.StringIO()
    with (
        patch("builtins.input", side_effect=commands),
        redirect_stdout(output),
    ):
        module.main()
    return output.getvalue()


class ReplMainTests(unittest.TestCase):
    repl_module = repl

    def test_smallest_exit_input_prints_greeting(self):
        # repl.py:6 defines "exit" as a command; line 14 selects its branch.
        expected = GREETING
        actual = run_main(self.repl_module, ["exit"])
        self.assertEqual(actual, expected)

    def test_non_none_eval_result_is_printed(self):
        # repl.py:20 accepts eval input; lines 21-24 define its output contract.
        expected = GREETING + "2\n"
        actual = run_main(self.repl_module, ["1 + 1", "exit"])
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
