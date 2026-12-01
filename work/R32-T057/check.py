"""Focused executable documentation checks for flatten_extend."""

import doctest
import json
import platform
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python-flatten-list"))

import flatten  # noqa: E402


class FlattenExtendTests(unittest.TestCase):
    def test_smallest_input(self):
        # flatten.py:6 establishes the empty result before the loop at line 7.
        matrix = []
        expected = []
        self.assertEqual(flatten.flatten_extend(matrix), expected)
        self.assertEqual(matrix, [])

    def test_ordinary_input(self):
        # flatten.py:6 initializes flat_list; line 8 extends it with each row.
        matrix = [[1, 2], [3]]
        expected = [1, 2, 3]
        self.assertEqual(flatten.flatten_extend(matrix), expected)
        self.assertEqual(matrix, [[1, 2], [3]])


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        FlattenExtendTests
    )
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    doctest_result = doctest.testmod(flatten, verbose=True)
    total = result.testsRun + doctest_result.attempted
    if not result.wasSuccessful() or doctest_result.failed:
        raise SystemExit(1)
    (Path(__file__).parent / "results.json").write_text(
        json.dumps(
            {
                "command": "PATH=/private/tmp/python-install/cpython-3.11-macos-aarch64-none/bin:$PATH python3 work/R32-T057/check.py",
                "python": platform.python_version(),
                "platform": platform.platform(),
                "ruff_version": "0.14.1",
                "ruff_format_check": "ruff 0.14.1 format --check python-flatten-list/flatten.py work/R32-T057/check.py",
                "ruff_lint_check": "ruff 0.14.1 check python-flatten-list/flatten.py work/R32-T057/check.py",
                "unittest_cases": result.testsRun,
                "doctest_examples": doctest_result.attempted,
                "assertions": [
                    {
                        "input": [],
                        "expected": [],
                        "actual": flatten.flatten_extend([]),
                        "precondition_source": "python-flatten-list/flatten.py:6 initializes flat_list before line 7's loop",
                    },
                    {
                        "input": [[1, 2], [3]],
                        "expected": [1, 2, 3],
                        "actual": flatten.flatten_extend([[1, 2], [3]]),
                        "precondition_source": "python-flatten-list/flatten.py:6 initializes flat_list; line 8 extends it by row",
                    },
                ],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(
        f"Passed {total} assertions/checks (2 unittest cases, {doctest_result.attempted} doctest examples)."
    )


if __name__ == "__main__":
    main()
