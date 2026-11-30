"""Reference checks for ``python-rich-package/live_table.py``."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from rich.table import Table


ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "python-rich-package"
sys.path.insert(0, str(PROJECT))

# ``live_table`` reads its demo JSON at import time. Replace that read so the
# focused checks import only the target module and perform no file I/O.
with patch.object(Path, "read_text", return_value="[]"):
    import live_table


FIXED_TIME = "Mon Jan  1 00:00:00 2024"
EXPECTED_HEADERS = [
    "Symbol",
    "Name",
    "Price (USD)",
    "Volume (24h)",
    "Percent Change (7d)",
]

SMALL_CASES = [
    {
        "input": {
            "symbol": "C00",
            "name": "Coin 00",
            "price_usd": "100.00",
            "volume24": 0.5,
            "percent_change_7d": "-6.0",
        },
        "expected": (
            "C00",
            "Coin 00",
            "100.00",
            "0.50",
            "[white on red]   -6.0%[/]",
        ),
        "source": "live_table.py:25-38",
    },
    {
        "input": {
            "symbol": "C01",
            "name": "Coin 01",
            "price_usd": "101.00",
            "volume24": 1.5,
            "percent_change_7d": "-5.0",
        },
        "expected": ("C01", "Coin 01", "101.00", "1.50", "-5.0%"),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C02",
            "name": "Coin 02",
            "price_usd": "102.00",
            "volume24": 2.5,
            "percent_change_7d": "-4.9",
        },
        "expected": ("C02", "Coin 02", "102.00", "2.50", "-4.9%"),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C03",
            "name": "Coin 03",
            "price_usd": "103.00",
            "volume24": 3.5,
            "percent_change_7d": "0",
        },
        "expected": ("C03", "Coin 03", "103.00", "3.50", "0.0%"),
        "source": "live_table.py:26-38",
    },
    {
        "input": {
            "symbol": "C04",
            "name": "Coin 04",
            "price_usd": "104.00",
            "volume24": 4.5,
            "percent_change_7d": "5.0",
        },
        "expected": ("C04", "Coin 04", "104.00", "4.50", "5.0%"),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C05",
            "name": "Coin 05",
            "price_usd": "105.00",
            "volume24": 5.5,
            "percent_change_7d": "5.1",
        },
        "expected": (
            "C05",
            "Coin 05",
            "105.00",
            "5.50",
            "[white on dark_green]    5.1%[/]",
        ),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C06",
            "name": "Coin 06",
            "price_usd": "106.00",
            "volume24": 6.5,
            "percent_change_7d": "6.2",
        },
        "expected": (
            "C06",
            "Coin 06",
            "106.00",
            "6.50",
            "[white on dark_green]    6.2%[/]",
        ),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C07",
            "name": "Coin 07",
            "price_usd": "107.00",
            "volume24": 7.5,
            "percent_change_7d": "100",
        },
        "expected": (
            "C07",
            "Coin 07",
            "107.00",
            "7.50",
            "[white on dark_green]  100.0%[/]",
        ),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C08",
            "name": "Coin 08",
            "price_usd": "108.00",
            "volume24": 8.5,
            "percent_change_7d": "-100",
        },
        "expected": (
            "C08",
            "Coin 08",
            "108.00",
            "8.50",
            "[white on red] -100.0%[/]",
        ),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C09",
            "name": "Coin 09",
            "price_usd": "109.00",
            "volume24": 9.5,
            "percent_change_7d": "0.04",
        },
        "expected": ("C09", "Coin 09", "109.00", "9.50", "0.0%"),
        "source": "live_table.py:31-38",
    },
    {
        "input": {
            "symbol": "C10",
            "name": "Coin 10",
            "price_usd": "110.00",
            "volume24": 10.5,
            "percent_change_7d": "-0.04",
        },
        "expected": ("C10", "Coin 10", "110.00", "10.50", "-0.0%"),
        "source": "live_table.py:31-38",
    },
    {
        "input": {
            "symbol": "C11",
            "name": "Coin 11",
            "price_usd": "111.00",
            "volume24": 11.5,
            "percent_change_7d": "4.99",
        },
        "expected": ("C11", "Coin 11", "111.00", "11.50", "5.0%"),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C12",
            "name": "Coin 12",
            "price_usd": "112.00",
            "volume24": 12.5,
            "percent_change_7d": "5.001",
        },
        "expected": (
            "C12",
            "Coin 12",
            "112.00",
            "12.50",
            "[white on dark_green]    5.0%[/]",
        ),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C13",
            "name": "Coin 13",
            "price_usd": "113.00",
            "volume24": 13.5,
            "percent_change_7d": "-5.001",
        },
        "expected": (
            "C13",
            "Coin 13",
            "113.00",
            "13.50",
            "[white on red]   -5.0%[/]",
        ),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C14",
            "name": "Coin 14",
            "price_usd": "114.00",
            "volume24": 14.5,
            "percent_change_7d": "5.009",
        },
        "expected": (
            "C14",
            "Coin 14",
            "114.00",
            "14.50",
            "[white on dark_green]    5.0%[/]",
        ),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C15",
            "name": "Coin 15",
            "price_usd": "115.00",
            "volume24": 15.5,
            "percent_change_7d": "-5.009",
        },
        "expected": (
            "C15",
            "Coin 15",
            "115.00",
            "15.50",
            "[white on red]   -5.0%[/]",
        ),
        "source": "live_table.py:33-38",
    },
    {
        "input": {
            "symbol": "C16",
            "name": "Coin 16",
            "price_usd": "116.00",
            "volume24": 16.5,
            "percent_change_7d": "1e1",
        },
        "expected": (
            "C16",
            "Coin 16",
            "116.00",
            "16.50",
            "[white on dark_green]   10.0%[/]",
        ),
        "source": "live_table.py:31-38",
    },
    {
        "input": {
            "symbol": "C17",
            "name": "Coin 17",
            "price_usd": "117.00",
            "volume24": 17.5,
            "percent_change_7d": "-1e1",
        },
        "expected": (
            "C17",
            "Coin 17",
            "117.00",
            "17.50",
            "[white on red]  -10.0%[/]",
        ),
        "source": "live_table.py:31-38",
    },
    {
        "input": {
            "symbol": "C18",
            "name": "Coin 18",
            "price_usd": "118.00",
            "volume24": 18.5,
            "percent_change_7d": "2.25",
        },
        "expected": ("C18", "Coin 18", "118.00", "18.50", "2.2%"),
        "source": "live_table.py:31-38",
    },
    {
        "input": {
            "symbol": "C19",
            "name": "Coin 19",
            "price_usd": "119.00",
            "volume24": 19.5,
            "percent_change_7d": "2.35",
        },
        "expected": ("C19", "Coin 19", "119.00", "19.50", "2.4%"),
        "source": "live_table.py:31-38",
    },
]

ORDINARY_INPUT = [
    {
        "symbol": "BTC",
        "name": "Bitcoin",
        "price_usd": "31252.03",
        "volume24": 20953193815.93972,
        "percent_change_7d": "3.79",
    },
    {
        "symbol": "ETH",
        "name": "Ethereum",
        "price_usd": "1996.94",
        "volume24": 43776094155.557755,
        "percent_change_7d": "7.72",
    },
]
ORDINARY_EXPECTED_ROWS = [
    ("BTC", "Bitcoin", "31252.03", "20953193815.94", "3.8%"),
    (
        "ETH",
        "Ethereum",
        "1996.94",
        "43776094155.56",
        "[white on dark_green]    7.7%[/]",
    ),
]


def make_deterministic_table(coins):
    with patch.object(live_table.time, "asctime", return_value=FIXED_TIME):
        return live_table.make_table(coins)


def table_rows(table):
    """Read cells by row from Rich's columns without calling make_table."""
    row_count = len(table.columns[0]._cells)
    return [
        tuple(column._cells[row_index] for column in table.columns)
        for row_index in range(row_count)
    ]


class MakeTableReferenceTests(unittest.TestCase):
    def test_smallest_valid_input_returns_empty_five_column_table(self):
        # Source precondition: live_table.py:20-24 creates five columns before
        # the live_table.py:25-38 loop, so an empty list is valid and has no rows.
        table = make_deterministic_table([])

        self.assertIsInstance(table, Table)
        self.assertEqual(table.title, f"Crypto Data - {FIXED_TIME}")
        self.assertEqual(
            [column.header for column in table.columns], EXPECTED_HEADERS
        )
        self.assertEqual(table_rows(table), [])

    def test_ordinary_input_matches_independent_literal_rows_and_is_not_mutated(
        self,
    ):
        # Source precondition: live_table.py:25-38 reads one mapping per row and
        # returns the populated table; literal expected cells are calculated
        # independently from the two source JSON records shown in this fixture.
        original = deepcopy(ORDINARY_INPUT)
        table = make_deterministic_table(ORDINARY_INPUT)

        self.assertIsInstance(table, Table)
        self.assertEqual(table.title, f"Crypto Data - {FIXED_TIME}")
        self.assertEqual(
            [column.header for column in table.columns], EXPECTED_HEADERS
        )
        self.assertEqual(table_rows(table), ORDINARY_EXPECTED_ROWS)
        self.assertEqual(ORDINARY_INPUT, original)

    def test_twenty_small_valid_inputs_match_literal_reference_rows(self):
        # Source precondition: live_table.py:26-38 requires the five named coin
        # fields and creates one row per input mapping. Each expected tuple is
        # a fixed, independently calculated result rather than a second loop.
        for case in SMALL_CASES:
            with self.subTest(symbol=case["input"]["symbol"]):
                original = deepcopy(case["input"])
                table = make_deterministic_table([case["input"]])
                self.assertIsInstance(table, Table)
                self.assertEqual(table_rows(table), [case["expected"]])
                self.assertEqual(case["input"], original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
