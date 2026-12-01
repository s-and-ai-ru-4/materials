"""Fixture preconditions: ansi.py:1-2 defines the variadic string output."""

import importlib
import io
import random
import unittest
from contextlib import redirect_stdout

with redirect_stdout(io.StringIO()):
    ansi = importlib.import_module("ansi")


class TestEsc(unittest.TestCase):
    def test_no_codes_is_the_smallest_valid_input(self):
        expected = "\033[m"
        actual = ansi.esc()

        self.assertEqual(
            actual,
            expected,
            f"input=(); expected={expected!r}; actual={actual!r}",
        )
        self.assertIs(type(actual), str)

    def test_ordinary_codes_keep_their_order(self):
        codes = (31, 1, 4)
        expected = "\033[31;1;4m"
        actual = ansi.esc(*codes)

        self.assertEqual(
            actual,
            expected,
            f"input={codes!r}; expected={expected!r}; actual={actual!r}",
        )

    def test_repeated_codes_are_preserved(self):
        codes = (31, 31)
        expected = "\033[31;31m"
        actual = ansi.esc(*codes)

        self.assertEqual(
            actual,
            expected,
            f"input={codes!r}; expected={expected!r}; actual={actual!r}",
        )

    def test_deterministic_cases_preserve_shape_order_and_input(self):
        valid_codes = (
            0,
            1,
            4,
            30,
            31,
            32,
            33,
            34,
            35,
            36,
            37,
            39,
            40,
            41,
            42,
            43,
            44,
            45,
            46,
            47,
            49,
            90,
            91,
            92,
            93,
            94,
            95,
            96,
            97,
            100,
            101,
            102,
            103,
            104,
            105,
            106,
            107,
        )
        generator = random.Random(2026)
        cases = [
            [
                generator.choice(valid_codes)
                for _ in range(generator.randrange(1, 7))
            ]
            for _ in range(100)
        ]

        for case_number, codes in enumerate(cases):
            with self.subTest(case=case_number, codes=codes):
                original = codes.copy()
                actual = ansi.esc(*codes)
                self.assertIs(type(actual), str)
                self.assertTrue(
                    actual.startswith("\033["),
                    f"input={codes!r}; expected prefix='\\033['; "
                    f"actual={actual!r}",
                )
                self.assertTrue(
                    actual.endswith("m"),
                    f"input={codes!r}; expected suffix='m'; actual={actual!r}",
                )

                actual_codes = actual[2:-1].split(";")
                expected_codes = [str(code) for code in original]
                self.assertEqual(
                    actual_codes,
                    expected_codes,
                    f"input={original!r}; expected={expected_codes!r}; "
                    f"actual={actual_codes!r}",
                )
                self.assertEqual(codes, original)


if __name__ == "__main__":
    unittest.main()
