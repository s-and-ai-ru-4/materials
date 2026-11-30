"""Focused failure-path and empty-result tests for ``pandas-iterate-over-rows/products.py``.

Preconditions established by source lines in ``pandas-iterate-over-rows/products.py``:
- Line 5: ``products = pd.read_csv("resources/products.csv")`` loads input rows (I/O).
- Line 7: ``cumulative_sum = []`` initializes the empty accumulator anchor.
- Line 9: ``for product in products.itertuples():`` iterates 0 times on an empty DataFrame.
- Line 10: ``income = product.sales * product.unit_price`` requires ``sales`` and
  ``unit_price`` attributes on each namedtuple (raises ``AttributeError`` if absent).
- Lines 11-14: ``if cumulative_sum:`` appends running sum; ``else:`` seeds first income.
- Line 16: ``products = products.assign(cumulative_income=cumulative_sum)`` attaches
  the ``cumulative_income`` column (empty when ``cumulative_sum == []``).
- Lines 20-27: vectorized ``.assign(...).drop(columns="income")`` computes
  ``cumulatative_income`` via ``.cumsum()``.
"""

import runpy
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

PRODUCTS_PATH = Path(__file__).resolve().parents[1] / "products.py"

ORDINARY_ROWS = [
    {"month": "january", "sales": 3, "unit_price": 0.50},
    {"month": "february", "sales": 2, "unit_price": 0.53},
    {"month": "march", "sales": 5, "unit_price": 0.55},
    {"month": "april", "sales": 10, "unit_price": 0.71},
    {"month": "may", "sales": 8, "unit_price": 0.66},
]


def _run_products_with_df(df: pd.DataFrame) -> dict:
    """Execute ``products.py`` with ``pd.read_csv`` returning fresh copies of ``df``."""
    with patch(
        "pandas.read_csv", side_effect=lambda *args, **kwargs: df.copy()
    ):
        return runpy.run_path(str(PRODUCTS_PATH))


def test_smallest_valid_empty_dataframe_reaches_empty_result_branch():
    """Smallest valid input (0-row DataFrame with required columns) leaves ``cumulative_sum == []``."""
    empty_df = pd.DataFrame(columns=["month", "sales", "unit_price"])
    caller_snapshot = empty_df.copy()

    namespace = _run_products_with_df(empty_df)

    # Line 7 / line 9: 0 iterations keep cumulative_sum == []
    assert namespace["cumulative_sum"] == []
    result_df = namespace["products"]
    assert list(result_df.columns) == [
        "month",
        "sales",
        "unit_price",
        "cumulatative_income",
    ]
    assert len(result_df) == 0
    # Caller-owned DataFrame was not mutated
    pd.testing.assert_frame_equal(empty_df, caller_snapshot)


def test_missing_column_failure_then_ordinary_call_succeeds():
    """Missing ``unit_price`` triggers ``AttributeError`` at line 10; caller state stays valid and ordinary input succeeds after."""
    malformed_df = pd.DataFrame([{"month": "january", "sales": 3}])
    caller_snapshot = malformed_df.copy()

    with pytest.raises(AttributeError):
        _run_products_with_df(malformed_df)

    # Caller-owned state remains intact after failure
    pd.testing.assert_frame_equal(malformed_df, caller_snapshot)

    # Subsequent ordinary valid call succeeds with independently calculated values
    ordinary_df = pd.DataFrame(ORDINARY_ROWS)
    namespace = _run_products_with_df(ordinary_df)

    expected_cumulative = [1.50, 2.56, 5.31, 12.41, 17.69]
    assert [
        round(v, 2) for v in namespace["cumulative_sum"]
    ] == expected_cumulative
    assert [
        round(v, 2) for v in namespace["products"]["cumulatative_income"]
    ] == expected_cumulative


def test_missing_csv_raises_file_not_found_then_ordinary_call_succeeds():
    """Missing CSV triggers ``FileNotFoundError`` at line 5 without corrupting later runs."""
    with patch(
        "pandas.read_csv",
        side_effect=FileNotFoundError("resources/products.csv"),
    ):
        with pytest.raises(FileNotFoundError):
            runpy.run_path(str(PRODUCTS_PATH))

    ordinary_df = pd.DataFrame(ORDINARY_ROWS)
    namespace = _run_products_with_df(ordinary_df)
    assert [round(v, 2) for v in namespace["cumulative_sum"]] == [
        1.50,
        2.56,
        5.31,
        12.41,
        17.69,
    ]
