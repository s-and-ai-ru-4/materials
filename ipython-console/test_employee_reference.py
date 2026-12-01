"""Fixture preconditions: employee.py:5-8 assign the full employee record."""

import importlib
import io
import unittest
from contextlib import redirect_stdout

import employee


EXPECTED_EMPLOYEE = {
    "first_name": "Han",
    "last_name": "Solo",
    "department": "Accounts",
    "salary": 1000,
}


class TestEmployeeReference(unittest.TestCase):
    def test_entire_module_data_matches_independent_reference(self):
        actual = {name: vars(employee)[name] for name in EXPECTED_EMPLOYEE}

        for field, expected in EXPECTED_EMPLOYEE.items():
            with self.subTest(field=field):
                self.assertEqual(
                    actual[field],
                    expected,
                    f"field={field!r}; expected={expected!r}; "
                    f"actual={actual[field]!r}",
                )
                self.assertIs(type(actual[field]), type(expected))

        self.assertEqual(actual, EXPECTED_EMPLOYEE)

    def test_fresh_module_execution_is_repeatable_and_silent(self):
        output = io.StringIO()
        with redirect_stdout(output):
            reloaded = importlib.reload(employee)

        actual = {name: vars(reloaded)[name] for name in EXPECTED_EMPLOYEE}
        self.assertEqual(output.getvalue(), "")
        self.assertEqual(
            actual,
            EXPECTED_EMPLOYEE,
            f"expected={EXPECTED_EMPLOYEE!r}; actual={actual!r}",
        )


if __name__ == "__main__":
    unittest.main()
