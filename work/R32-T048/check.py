#!/usr/bin/env python3
"""Focused runner for task R32-T048 checks (failure/empty-result coverage in products.py).

Preconditions established by source lines in ``pandas-iterate-over-rows/products.py``:
- Line 5: ``products = pd.read_csv("resources/products.csv")`` loads input CSV.
- Line 7: ``cumulative_sum = []`` initializes empty accumulator anchor.
- Line 9: ``for product in products.itertuples():`` skips loop body on 0-row input.
- Line 10: ``income = product.sales * product.unit_price`` raises ``AttributeError``
  if ``sales`` or ``unit_price`` column is missing.
- Line 16: ``products = products.assign(cumulative_income=cumulative_sum)`` binds
  empty ``cumulative_sum`` on 0-row input or accumulated totals on valid input.
"""

import json
import os
import platform
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pandas as pd

SCRIPT_PATH = Path(__file__).resolve()
WORK_DIR = SCRIPT_PATH.parent
REPO_DIR = WORK_DIR.parent.parent
PROJECT_DIR = REPO_DIR / "pandas-iterate-over-rows"
PRODUCTS_PATH = PROJECT_DIR / "products.py"


def get_tool_versions():
    """Collect tool and dependency versions for recording."""
    versions = {
        "python": sys.version,
        "python_version_tuple": list(sys.version_info),
        "platform": platform.platform(),
        "pandas": pd.__version__,
    }
    for name, cmd in [
        ("pytest", [sys.executable, "-m", "pytest", "--version"]),
        ("git", ["git", "--version"]),
    ]:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        versions[name] = proc.stdout.strip() or proc.stderr.strip()
    return versions


def run_native_tests():
    """Run focused pytest checks on ``pandas-iterate-over-rows/tests/test_products.py``."""
    test_file = PROJECT_DIR / "tests" / "test_products.py"
    cmd = [sys.executable, "-m", "pytest", str(test_file), "-v"]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT_DIR)

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(REPO_DIR),
        env=env,
    )
    if proc.returncode != 0:
        print("Native test runner failed:")
        print(proc.stdout)
        print(proc.stderr)
        sys.exit(proc.returncode)

    test_count = 0
    for line in proc.stdout.splitlines():
        if "passed" in line:
            parts = line.strip().split()
            for idx, token in enumerate(parts):
                if token == "passed" and idx > 0 and parts[idx - 1].isdigit():
                    test_count = int(parts[idx - 1])
                    break
    if test_count <= 0:
        test_count = proc.stdout.count(" PASSED")
    if test_count <= 0:
        print(f"Error: Nonzero test count expected, got {test_count}")
        sys.exit(1)

    return {
        "actual_command": f"PYTHONPATH={PROJECT_DIR} {sys.executable} -m pytest {test_file} -v",
        "returncode": proc.returncode,
        "test_count": test_count,
        "stdout": proc.stdout,
    }


def _run_products_mocked(df: pd.DataFrame) -> dict:
    with patch(
        "pandas.read_csv", side_effect=lambda *args, **kwargs: df.copy()
    ):
        return runpy.run_path(str(PRODUCTS_PATH))


def main():
    print(f"Running focused check for R32-T048 in {WORK_DIR}...")

    tool_versions = get_tool_versions()
    (WORK_DIR / "tool_versions.json").write_text(
        json.dumps(tool_versions, indent=2) + "\n", encoding="utf-8"
    )
    (WORK_DIR / "tool_versions.txt").write_text(
        "".join(f"{k}: {v}\n" for k, v in tool_versions.items()),
        encoding="utf-8",
    )

    ordinary_rows = [
        {"month": "january", "sales": 3, "unit_price": 0.50},
        {"month": "february", "sales": 2, "unit_price": 0.53},
        {"month": "march", "sales": 5, "unit_price": 0.55},
        {"month": "april", "sales": 10, "unit_price": 0.71},
        {"month": "may", "sales": 8, "unit_price": 0.66},
    ]

    fixture_specs = [
        {
            "name": "smallest_valid_empty_dataframe",
            "literal_input": {
                "columns": ["month", "sales", "unit_price"],
                "rows": [],
            },
            "preconditions": [
                {
                    "source_line": 7,
                    "code": "cumulative_sum = []",
                    "precondition": "Accumulator starts empty.",
                },
                {
                    "source_line": 9,
                    "code": "for product in products.itertuples():",
                    "precondition": "Zero-row DataFrame executes 0 loop iterations.",
                },
                {
                    "source_line": 16,
                    "code": "products = products.assign(cumulative_income=cumulative_sum)",
                    "precondition": "Assigns empty cumulative_sum to 0-row DataFrame.",
                },
            ],
            "expected_output": {
                "cumulative_sum": [],
                "row_count": 0,
                "columns": [
                    "month",
                    "sales",
                    "unit_price",
                    "cumulatative_income",
                ],
            },
        },
        {
            "name": "missing_column_failure_branch",
            "literal_input": {
                "columns": ["month", "sales"],
                "rows": [{"month": "january", "sales": 3}],
            },
            "preconditions": [
                {
                    "source_line": 10,
                    "code": "income = product.sales * product.unit_price",
                    "precondition": "Namedtuple lacks unit_price attribute and raises AttributeError.",
                }
            ],
            "expected_output": {
                "exception_type": "AttributeError",
                "caller_state_preserved": True,
            },
        },
        {
            "name": "ordinary_valid_input_after_failure",
            "literal_input": {"rows": ordinary_rows},
            "preconditions": [
                {
                    "source_line": 10,
                    "code": "income = product.sales * product.unit_price",
                    "precondition": "Per-row incomes: [1.50, 1.06, 2.75, 7.10, 5.28].",
                },
                {
                    "source_line": 11,
                    "code": "if cumulative_sum:",
                    "precondition": "First row hits else branch (line 14); subsequent rows hit if branch (line 12).",
                },
            ],
            "expected_output": {
                "cumulative_sum": [1.50, 2.56, 5.31, 12.41, 17.69],
            },
        },
    ]

    (WORK_DIR / "inputs.json").write_text(
        json.dumps(fixture_specs, indent=2) + "\n", encoding="utf-8"
    )

    native_result = run_native_tests()
    print(
        f"Native check passed: command={native_result['actual_command']!r}, "
        f"count={native_result['test_count']}"
    )

    # 1. Smallest valid input -> empty result branch
    empty_df = pd.DataFrame(columns=["month", "sales", "unit_price"])
    ns_empty = _run_products_mocked(empty_df)
    actual_empty = {
        "cumulative_sum": ns_empty["cumulative_sum"],
        "row_count": len(ns_empty["products"]),
        "columns": list(ns_empty["products"].columns),
    }
    empty_passed = actual_empty == fixture_specs[0]["expected_output"]

    # 2. Failure branch -> missing unit_price raises AttributeError & caller state preserved
    bad_df = pd.DataFrame([{"month": "january", "sales": 3}])
    bad_snapshot = bad_df.copy()
    exc_name = None
    try:
        _run_products_mocked(bad_df)
    except AttributeError as exc:
        exc_name = type(exc).__name__
    caller_ok = bad_df.equals(bad_snapshot)
    actual_fail = {
        "exception_type": exc_name,
        "caller_state_preserved": caller_ok,
    }
    fail_passed = actual_fail == fixture_specs[1]["expected_output"]

    # 3. Ordinary valid input after failure
    ord_df = pd.DataFrame(ordinary_rows)
    ns_ord = _run_products_mocked(ord_df)
    actual_ord = {
        "cumulative_sum": [
            round(float(v), 2) for v in ns_ord["cumulative_sum"]
        ],
    }
    ord_passed = actual_ord == fixture_specs[2]["expected_output"]

    results = [
        {
            "name": fixture_specs[0]["name"],
            "input": fixture_specs[0]["literal_input"],
            "expected": fixture_specs[0]["expected_output"],
            "actual": actual_empty,
            "passed": empty_passed,
            "preconditions": fixture_specs[0]["preconditions"],
        },
        {
            "name": fixture_specs[1]["name"],
            "input": fixture_specs[1]["literal_input"],
            "expected": fixture_specs[1]["expected_output"],
            "actual": actual_fail,
            "passed": fail_passed,
            "preconditions": fixture_specs[1]["preconditions"],
        },
        {
            "name": fixture_specs[2]["name"],
            "input": fixture_specs[2]["literal_input"],
            "expected": fixture_specs[2]["expected_output"],
            "actual": actual_ord,
            "passed": ord_passed,
            "preconditions": fixture_specs[2]["preconditions"],
        },
    ]

    all_passed = empty_passed and fail_passed and ord_passed
    summary = {
        "all_passed": all_passed,
        "native_tests": {
            "actual_command": native_result["actual_command"],
            "test_count": native_result["test_count"],
        },
        "results": results,
    }
    (WORK_DIR / "results.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )

    if not all_passed:
        print("Assertion failure in R32-T048 checks!")
        sys.exit(1)

    print(f"All {len(results)} R32-T048 fixture checks passed successfully.")


if __name__ == "__main__":
    main()
