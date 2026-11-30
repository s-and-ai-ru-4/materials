"""Mutation-resistant regression tests for python-rounding/rounding.py:truncate."""

import importlib.util
import pathlib
import sys
import unittest

ROUNDING_PATH = pathlib.Path(__file__).resolve().parents[1] / "rounding.py"

PRECONDITIONS = (
    "python-rounding/rounding.py#L4: public signature truncate(n, decimals=0)",
    "python-rounding/rounding.py#L5: multiplier = 10**decimals scales n by power of 10",
    "python-rounding/rounding.py#L6: int(n * multiplier) / multiplier truncates toward zero and returns float",
)


def load_rounding_module(path=ROUNDING_PATH):
    module_name = "rounding_under_test"
    sys.modules.pop(module_name, None)
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rounding_mod = load_rounding_module()


class TestTruncate(unittest.TestCase):
    """Contract, invariant, and mutation-protecting tests for truncate."""

    def test_smallest_valid_input_zero_returns_float(self):
        # Precondition: rounding.py#L5-L6 (10**0 = 1, int(0) / 1 = 0.0)
        actual = rounding_mod.truncate(0, 0)
        self.assertEqual(actual, 0.0)
        self.assertIsInstance(actual, float)

    def test_ordinary_positive_input_with_decimals(self):
        # Precondition: rounding.py#L5-L6 (10**2 = 100, int(1234.5) / 100 = 12.34)
        actual = rounding_mod.truncate(12.345, 2)
        self.assertEqual(actual, 12.34)
        self.assertIsInstance(actual, float)

    def test_negative_number_truncates_toward_zero(self):
        # Protected condition (rounding.py#L6): int(...) truncates toward zero,
        # unlike math.floor(...) which would yield -2.0 and -12.35.
        self.assertEqual(rounding_mod.truncate(-1.9, 0), -1.0)
        self.assertEqual(rounding_mod.truncate(-12.345, 2), -12.34)

    def test_negative_decimals_truncates_tens_and_hundreds(self):
        # Precondition: rounding.py#L5 allows negative decimals (10**-2 = 0.01)
        self.assertEqual(rounding_mod.truncate(1234, -2), 1200.0)

    def test_ordering_invariant_and_fresh_equivalent_inputs(self):
        # Invariant: monotonic ordering and identical results for fresh inputs
        pairs = [(-2.9, -1.1), (-0.5, 0.5), (1.231, 1.239)]
        for low, high in pairs:
            self.assertLessEqual(
                rounding_mod.truncate(low, 1),
                rounding_mod.truncate(high, 1),
            )
        first = rounding_mod.truncate(12.345, 2)
        second = rounding_mod.truncate(float("12.345"), 2)
        self.assertEqual(first, second)
        self.assertIs(type(first), type(second))


if __name__ == "__main__":
    unittest.main()
