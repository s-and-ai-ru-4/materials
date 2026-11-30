"""Focused regression tests for python-311/count.py:print_at."""

import importlib.util
import pathlib
import sys
import unittest
from unittest.mock import patch

COUNT_PATH = pathlib.Path(__file__).resolve().parents[1] / "count.py"

PRECONDITIONS = (
    "python-311/count.py#L7: colorama.init() runs at import time",
    "python-311/count.py#L10: public signature print_at(row, text)",
    "python-311/count.py#L11: Cursor.POS(1, 1 + row) + str(text) requires numeric row and str-convertible text",
    "python-311/count.py#L12: time.sleep(0.03) throttles output after printing",
)


def load_count_module():
    module_name = "count_under_test"
    sys.modules.pop(module_name, None)
    spec = importlib.util.spec_from_file_location(module_name, COUNT_PATH)
    module = importlib.util.module_from_spec(spec)
    with patch("colorama.init"):
        spec.loader.exec_module(module)
    return module


count_mod = load_count_module()


class TestPrintAt(unittest.TestCase):
    """Behavior and contract tests for print_at with mocked I/O and sleep."""

    def test_smallest_valid_input(self):
        # Precondition: count.py#L11 Cursor.POS(1, 1 + 0) -> "\x1b[1;1H", str("") -> ""
        row = 0
        text = ""
        expected_output = "\x1b[1;1H"

        with (
            patch("builtins.print") as mock_print,
            patch.object(count_mod.time, "sleep") as mock_sleep,
        ):
            result = count_mod.print_at(row, text)

        self.assertIsNone(result)
        mock_print.assert_called_once_with(expected_output)
        mock_sleep.assert_called_once_with(0.03)

    def test_ordinary_input(self):
        # Precondition: count.py#L11 Cursor.POS(1, 1 + 2) -> "\x1b[3;1H", count.py#L12 sleep(0.03)
        row = 2
        text = "count.py             □□□ (3)"
        expected_output = "\x1b[3;1Hcount.py             □□□ (3)"

        with (
            patch("builtins.print") as mock_print,
            patch.object(count_mod.time, "sleep") as mock_sleep,
        ):
            result = count_mod.print_at(row, text)

        self.assertIsNone(result)
        mock_print.assert_called_once_with(expected_output)
        mock_sleep.assert_called_once_with(0.03)

    def test_non_string_text_uses_str_conversion(self):
        # Precondition: count.py#L11 explicitly converts text with str(text)
        row = 1
        text = 42
        expected_output = "\x1b[2;1H42"

        with (
            patch("builtins.print") as mock_print,
            patch.object(count_mod.time, "sleep") as mock_sleep,
        ):
            result = count_mod.print_at(row, text)

        self.assertIsNone(result)
        mock_print.assert_called_once_with(expected_output)
        mock_sleep.assert_called_once_with(0.03)

    def test_print_occurs_before_sleep(self):
        # Precondition: count.py#L11 runs before count.py#L12
        events = []

        def record_print(value):
            events.append(("print", value))

        def record_sleep(seconds):
            events.append(("sleep", seconds))

        with (
            patch("builtins.print", side_effect=record_print),
            patch.object(count_mod.time, "sleep", side_effect=record_sleep),
        ):
            count_mod.print_at(3, "hello")

        self.assertEqual(
            events,
            [("print", "\x1b[4;1Hhello"), ("sleep", 0.03)],
        )


if __name__ == "__main__":
    unittest.main()
