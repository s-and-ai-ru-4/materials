"""Regression tests for python-list-comprehension/map.py:get_price_with_tax."""

import importlib.util
import pathlib
import sys
import unittest
from unittest.mock import patch

MAP_PATH = pathlib.Path(__file__).resolve().parents[1] / "map.py"

PRECONDITIONS = (
    "python-list-comprehension/map.py#L1: prices = [1.09, 23.56, 57.84, 4.56, 6.78]",
    "python-list-comprehension/map.py#L2: TAX_RATE = 0.08",
    "python-list-comprehension/map.py#L5-L6: get_price_with_tax(price) returns price * (1 + TAX_RATE)",
    "python-list-comprehension/map.py#L9-L10: map(get_price_with_tax, prices) evaluates across input sequence",
)


def load_map_module():
    module_name = "map_under_test"
    sys.modules.pop(module_name, None)
    spec = importlib.util.spec_from_file_location(module_name, MAP_PATH)
    module = importlib.util.module_from_spec(spec)
    with patch("builtins.print"):
        spec.loader.exec_module(module)
    return module


map_mod = load_map_module()


class TestGetPriceWithTax(unittest.TestCase):
    """Correctness and anchor checks for get_price_with_tax."""

    def test_smallest_valid_input_zero_price(self):
        # Precondition: map.py#L2 (TAX_RATE = 0.08), #L6 (0.0 * 1.08 == 0.0)
        price = 0.0
        expected = 0.0
        actual = map_mod.get_price_with_tax(price)
        self.assertEqual(actual, expected)
        self.assertIsInstance(actual, float)

    def test_ordinary_single_price_from_anchor_fixture(self):
        # Precondition: map.py#L1 (prices[1] = 23.56), #L2 (TAX_RATE = 0.08), #L6
        price = 23.56
        expected = 25.4448
        actual = map_mod.get_price_with_tax(price)
        self.assertAlmostEqual(actual, expected, places=12)

    def test_anchor_prices_batch_mapping_preserves_input_and_order(self):
        # Precondition: map.py#L1, #L2, #L6, #L9
        prices = [1.09, 23.56, 57.84, 4.56, 6.78]
        expected = [1.1772, 25.4448, 62.4672, 4.9248, 7.3224]
        actual = list(map(map_mod.get_price_with_tax, prices))
        self.assertEqual(len(actual), len(expected))
        for got, exp in zip(actual, expected, strict=True):
            self.assertAlmostEqual(got, exp, places=12)
        self.assertEqual(prices, [1.09, 23.56, 57.84, 4.56, 6.78])

    def test_integer_price_scales_to_float_with_tax(self):
        # Precondition: map.py#L2 (1 + 0.08 = 1.08), #L6 (100 * 1.08 = 108.0)
        self.assertAlmostEqual(
            map_mod.get_price_with_tax(100), 108.0, places=12
        )


if __name__ == "__main__":
    unittest.main()
