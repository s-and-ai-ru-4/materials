"""Regression tests for ``bubble`` in ``snakesay.snake``.

Preconditions established by source lines in
``python-pyproject-toml/snakesay-project/snakesay/snake.py``:
- Line 12: ``def bubble(message):`` defines the single positional parameter
  and public contract.
- Line 13: ``bubble_length = len(message) + 2`` sets horizontal border width
  to ``len(message) + 2``.
- Lines 14-15: ``top_border = "_" * bubble_length`` and
  ``bottom_border = "‾" * bubble_length`` compute the border strings.
- Lines 16-19: return template renders leading newline, `` {top_border}``,
  ``( {message} )    `` (4 trailing spaces), and `` {bottom_border}``.
"""

from unittest.mock import patch

from snakesay import snake


def test_bubble_smallest_valid_input():
    """Smallest valid string input ``""`` produces a 2-char bordered bubble."""
    literal_input = ""
    # Source preconditions: line 12 (def bubble), line 13 (len("") + 2 == 2),
    # lines 14-15 (top='__', bottom='‾‾'), lines 16-19 (template layout).
    expected_output = "\n __\n(  )    \n ‾‾"
    actual_output = snake.bubble(literal_input)
    assert isinstance(actual_output, str)
    assert actual_output == expected_output


def test_bubble_ordinary_input():
    """Ordinary input ``"Hello World!"`` produces a 14-char bordered bubble."""
    literal_input = "Hello World!"
    # Source preconditions: line 12 (def bubble),
    # line 13 (len("Hello World!") + 2 == 14), lines 14-19 (borders & template).
    expected_output = (
        "\n ______________\n( Hello World! )    \n ‾‾‾‾‾‾‾‾‾‾‾‾‾‾"
    )
    actual_output = snake.bubble(literal_input)
    assert isinstance(actual_output, str)
    assert actual_output == expected_output


def test_bubble_does_not_mutate_or_print():
    """Calling ``bubble`` performs no stdout I/O and returns identical output."""
    with patch("builtins.print") as mock_print:
        first = snake.bubble("hi")
        second = snake.bubble("hi")
    mock_print.assert_not_called()
    assert first == second == "\n ____\n( hi )    \n ‾‾‾‾"


def test_say_with_mocked_io():
    """``say`` prints the formatted bubble followed by ``SNAKE`` to stdout."""
    with patch("builtins.print") as mock_print:
        snake.say("hi")
    assert mock_print.call_count == 2
    assert mock_print.call_args_list[0].args == ("\n ____\n( hi )    \n ‾‾‾‾",)
    assert mock_print.call_args_list[1].args == (snake.SNAKE,)
