"""Focused regression tests for ``Hangman`` in ``hangman-pysimplegui/source_code_final/hangman.py``.

Preconditions established by source lines in
``hangman-pysimplegui/source_code_final/hangman.py``:
- Line 6: ``MAX_WRONG_GUESSES = 6`` bounds body parts to 6 wrong guesses.
- Line 9: ``class Hangman:`` defines the game controller and GUI bindings.
- Line 145: ``head = (100, 290)`` defines the circle center for wrong guess 1.
- Line 146: ``torso = [((100, 270), (100, 170))]`` defines the line for wrong guess 2.
- Lines 176-180: ``if self._wrong_guesses == 1:`` draws head circle; ``elif > 1:``
  draws ``body[self._wrong_guesses - 2]``.
- Lines 182-185: ``_select_word`` reads ``words.txt`` and strips/uppercases chosen word.
- Lines 187-194: ``_build_guessed_word`` scans ``self._target_word`` of length ``L``.
- Lines 211-220: ``_play`` updates wrong count, guessed letters, display, and figure.
- Lines 234-240: ``is_over`` checks ``_wrong_guesses == 6`` or target subset.
"""

import importlib.util
import io
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import MagicMock, patch

HANGMAN_PATH = (
    Path(__file__).resolve().parents[1] / "source_code_final" / "hangman.py"
)


class _FakeWindow:
    """Minimal in-memory stand-in for ``sg.Window``."""

    def __init__(self, title=None, layout=None, finalize=False):
        self.title = title
        self.layout = layout
        self.finalize = finalize
        self.canvas = MagicMock()
        self.elements = {"-CANVAS-": self.canvas}

    def __getitem__(self, key):
        if key not in self.elements:
            self.elements[key] = MagicMock()
        return self.elements[key]

    def read(self):
        return None

    def close(self):
        return None


def _load_hangman_with_mocked_gui():
    """Import ``hangman`` with ``PySimpleGUI`` mocked so no GUI/display is needed."""
    fake_sg = ModuleType("PySimpleGUI")
    fake_sg.Window = _FakeWindow
    fake_sg.Frame = lambda *args, **kwargs: ("Frame", args, kwargs)
    fake_sg.Graph = lambda *args, **kwargs: ("Graph", args, kwargs)
    fake_sg.Button = lambda *args, **kwargs: ("Button", args, kwargs)
    fake_sg.Column = lambda *args, **kwargs: ("Column", args, kwargs)
    fake_sg.Sizer = lambda *args, **kwargs: ("Sizer", args, kwargs)
    fake_sg.Text = lambda *args, **kwargs: ("Text", args, kwargs)
    fake_sg.PopupYesNo = MagicMock(return_value="No")
    fake_sg.WIN_CLOSED = None
    fake_sg.theme_background_color = lambda: "#FFFFFF"

    with patch.dict(sys.modules, {"PySimpleGUI": fake_sg}):
        spec = importlib.util.spec_from_file_location(
            "hangman_under_test", HANGMAN_PATH
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


def _make_game(hangman_mod, word_text: str):
    """Instantiate ``Hangman`` with mocked ``words.txt`` I/O."""
    with patch("builtins.open", return_value=io.StringIO(word_text)):
        return hangman_mod.Hangman()


def test_hangman_smallest_valid_input():
    """Smallest valid 1-letter word ``"A"`` hits head anchor on wrong guess and wins on ``"A"``."""
    hangman_mod = _load_hangman_with_mocked_gui()
    game = _make_game(hangman_mod, "a\n")

    assert game._target_word == "A"
    assert game._guessed_word == "_"
    assert game._wrong_guesses == 0
    assert game.is_over() is False

    # 1st wrong guess -> draws head = (100, 290) (lines 133, 164-165)
    game.process_event("-letter-Z-")
    assert game._wrong_guesses == 1
    assert game._guessed_word == "_"
    game._canvas.DrawCircle.assert_called_once_with(
        (100, 290), 20, line_color="red", line_width=2
    )
    assert game.is_over() is False

    # Correct guess 'A' -> reveals "A" and ends round (lines 222-228)
    game.process_event("-letter-A-")
    assert game._guessed_word == "A"
    assert game.is_over() is True


def test_hangman_ordinary_input_and_torso_anchor():
    """Ordinary word ``"PYTHON"`` tracks reveals and draws torso ``((100, 270), (100, 170))`` on 2nd miss."""
    hangman_mod = _load_hangman_with_mocked_gui()
    game = _make_game(hangman_mod, "python\n")

    assert game._target_word == "PYTHON"
    assert game._guessed_word == "_ _ _ _ _ _"

    game.process_event("-letter-P-")
    assert game._guessed_word == "P _ _ _ _ _"
    assert game._wrong_guesses == 0

    # 1st wrong guess -> head (100, 290)
    game.process_event("-letter-Z-")
    assert game._wrong_guesses == 1
    game._canvas.DrawCircle.assert_called_once_with(
        (100, 290), 20, line_color="red", line_width=2
    )

    # 2nd wrong guess -> torso [((100, 270), (100, 170))] (lines 134, 166-168)
    game._canvas.DrawLine.reset_mock()
    game.process_event("-letter-X-")
    assert game._wrong_guesses == 2
    game._canvas.DrawLine.assert_called_once_with(
        (100, 270), (100, 170), color="red", width=2
    )


def test_build_guessed_word_representative_scaling_correctness():
    """Representative regression verifying ``_build_guessed_word`` on scaled word length ``L``."""
    hangman_mod = _load_hangman_with_mocked_gui()
    game = _make_game(hangman_mod, "A" * 50 + "\n")
    game._guessed_letters = {"A"}
    built = game._build_guessed_word()
    assert built == " ".join(["A"] * 50)
    assert len(built) == 2 * 50 - 1
