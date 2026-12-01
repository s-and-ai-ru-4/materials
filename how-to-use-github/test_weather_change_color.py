"""Fixture preconditions: weather.py:21-23 and weather.py:157-159."""

import unittest
from contextlib import redirect_stdout
from io import StringIO

import weather


class TestChangeColor(unittest.TestCase):
    def assert_color_output(self, color, expected):
        output = StringIO()
        with redirect_stdout(output):
            result = weather.change_color(color)

        actual = output.getvalue()
        self.assertIsNone(result)
        self.assertEqual(
            actual,
            expected,
            f"color={color!r}; expected={expected!r}; actual={actual!r}",
        )

    def test_empty_string_is_the_smallest_string_input(self):
        self.assert_color_output("", "")

    def test_ordinary_ansi_color_is_written_without_a_newline(self):
        self.assert_color_output("\033[1;31m", "\033[1;31m")

    def test_non_ansi_text_is_not_rejected_or_changed(self):
        self.assert_color_output("plain text", "plain text")

    def test_thunderstorm_display_fixture_color(self):
        _, color = weather._select_weather_display_params(200)
        self.assert_color_output(color, "\033[1;31m")

    def test_drizzle_display_fixture_color(self):
        _, color = weather._select_weather_display_params(300)
        self.assert_color_output(color, "\033[1;36m")


if __name__ == "__main__":
    unittest.main()
