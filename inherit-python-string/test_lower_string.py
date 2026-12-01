"""Fixture preconditions are established by lower_string.py:1-5."""

import unittest

from lower_string import LowerString


class TestLowerString(unittest.TestCase):
    def test_empty_string_is_the_smallest_valid_input(self):
        source = ""
        expected = ""

        actual = LowerString(source)

        self.assertEqual(
            actual,
            expected,
            f"input={source!r}; expected={expected!r}; actual={actual!r}",
        )
        self.assertIs(type(actual), LowerString)

    def test_ordinary_input_is_lowercase(self):
        source = "PyThOn"
        expected = "python"

        actual = LowerString(source)

        self.assertEqual(
            actual,
            expected,
            f"input={source!r}; expected={expected!r}; actual={actual!r}",
        )
        self.assertIs(type(actual), LowerString)

    def test_repeated_characters_are_lowercase_without_mutating_input(self):
        source = "BaNaNa"
        expected = "banana"

        actual = LowerString(source)

        self.assertEqual(
            actual,
            expected,
            f"input={source!r}; expected={expected!r}; actual={actual!r}",
        )
        self.assertEqual(source, "BaNaNa")


if __name__ == "__main__":
    unittest.main()
