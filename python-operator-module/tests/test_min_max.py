import io
import runpy
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOURCE))

with redirect_stdout(io.StringIO()):
    import min_max


def capture_output(prices):
    output = io.StringIO()
    with redirect_stdout(output):
        min_max.print_min_max(prices)
    return output.getvalue()


class PrintMinMaxTests(unittest.TestCase):
    def test_smallest_valid_price_list(self):
        # min_max.py:6-7 call min/max, which require at least one comparable price.
        prices = [100]
        expected = "100\n100\n"
        original = prices.copy()
        output = io.StringIO()
        with redirect_stdout(output):
            result = min_max.print_min_max(prices)
        self.assertEqual(output.getvalue(), expected)
        self.assertIsNone(result)
        self.assertEqual(prices, original)

    def test_ordinary_fixture_prices(self):
        # min_max.py:1 provides the ordinary literal fixture used by the script.
        prices = [100, 45, 345, 639]
        expected = "45\n639\n"
        original = prices.copy()
        output = io.StringIO()
        with redirect_stdout(output):
            result = min_max.print_min_max(prices)
        self.assertEqual(output.getvalue(), expected)
        self.assertIsNone(result)
        self.assertEqual(prices, original)

    def test_script_preserves_fixture_output(self):
        output = io.StringIO()
        with redirect_stdout(output):
            runpy.run_path(str(SOURCE / "min_max.py"))
        self.assertEqual(output.getvalue(), "45\n639\n")


if __name__ == "__main__":
    unittest.main()
