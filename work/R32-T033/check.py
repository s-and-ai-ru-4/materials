"""Run the focused ``make_table`` checks and record their outputs."""

import importlib.metadata
import json
import platform
import sys
import unittest
from pathlib import Path


TASK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK_DIR))

import test_live_table  # noqa: E402


suite = unittest.defaultTestLoader.loadTestsFromTestCase(
    test_live_table.MakeTableReferenceTests
)
result = unittest.TextTestRunner(verbosity=2).run(suite)


def record_case(name, input_value, expected, source_precondition):
    table = test_live_table.make_deterministic_table(input_value)
    actual = test_live_table.table_rows(table)
    return {
        "name": name,
        "input": input_value,
        "source_precondition": source_precondition,
        "expected": expected,
        "actual": actual,
        "passed": actual == expected,
        "result_type": type(table).__name__,
        "title": table.title,
        "headers": [column.header for column in table.columns],
    }


cases = [
    record_case(
        "smallest_valid_empty_input",
        [],
        [],
        "live_table.py:20-25: creates the five columns before iterating the input",
    ),
    record_case(
        "ordinary_two_coin_input",
        test_live_table.ORDINARY_INPUT,
        test_live_table.ORDINARY_EXPECTED_ROWS,
        "live_table.py:25-38: builds one table row from each coin mapping",
    ),
]
for index, case in enumerate(test_live_table.SMALL_CASES, start=1):
    cases.append(
        record_case(
            f"small_valid_input_{index:02d}",
            [case["input"]],
            [case["expected"]],
            case["source"],
        )
    )

evidence = {
    "command": "python3 work/R32-T033/check.py",
    "python_version": platform.python_version(),
    "rich_version": importlib.metadata.version("rich"),
    "ruff_version": importlib.metadata.version("ruff"),
    "tests_run": result.testsRun,
    "failures": len(result.failures),
    "errors": len(result.errors),
    "cases": cases,
    "baseline_note": (
        "The initial handwritten oracle had three under-padded negative "
        "percentage expectations. A minimal one-record case reproduced each; "
        "the actual three spaces follow the :>8 formatting at live_table.py:37. "
        "The oracle literals were corrected before changing the implementation."
    ),
}
(TASK_DIR / "evidence.json").write_text(
    json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
)

sys.exit(
    not result.wasSuccessful() or not all(case["passed"] for case in cases)
)
