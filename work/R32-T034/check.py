"""Run focused catalog tests with the bookstore project's pytest config."""

import importlib.metadata
import json
import platform
import sys
from pathlib import Path

import pytest


TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
PROJECT = ROOT / "ai-python-test-generation" / "bookstore-project"
sys.path.insert(0, str(TASK_DIR))

import test_catalog_invariant as checks  # noqa: E402


class TestCounts:
    passed = 0
    failed = 0
    skipped = 0

    def pytest_runtest_logreport(self, report):
        if report.when == "call":
            if report.passed:
                self.passed += 1
            elif report.failed:
                self.failed += 1
            elif report.skipped:
                self.skipped += 1


def actual_case(name, records, author, expected, source):
    actual, _ = checks.query_from_fresh_catalog(records, author)
    second, _ = checks.query_from_fresh_catalog(records, author)
    return {
        "name": name,
        "source_precondition": source,
        "input": {"records": records, "author": author},
        "expected": expected,
        "actual": actual,
        "repeat_actual": second,
        "passed": actual == expected and second == expected,
    }


cases = [
    actual_case(
        "smallest_empty_catalog",
        checks.SMALLEST_INPUT,
        checks.SMALLEST_AUTHOR,
        checks.SMALLEST_EXPECTED,
        checks.SOURCE,
    ),
    actual_case(
        "ordinary_catalog_order",
        checks.ORDINARY_INPUT,
        checks.ORDINARY_AUTHOR,
        checks.ORDINARY_EXPECTED,
        checks.SOURCE,
    ),
]
for index, (records, author, expected) in enumerate(checks.generated_cases()):
    cases.append(
        actual_case(
            f"seed_2601010430_case_{index:03d}",
            records,
            author,
            expected,
            checks.SOURCE,
        )
    )

counter = TestCounts()
exit_code = pytest.main(
    [
        "-c",
        str(PROJECT / "pyproject.toml"),
        str(TASK_DIR / "test_catalog_invariant.py"),
        "-q",
    ],
    plugins=[counter],
)
evidence = {
    "command": "python3 work/R32-T034/check.py",
    "native_pytest_command": (
        "pytest -c ai-python-test-generation/bookstore-project/pyproject.toml "
        "work/R32-T034/test_catalog_invariant.py -q"
    ),
    "python_version": platform.python_version(),
    "pytest_version": importlib.metadata.version("pytest"),
    "ruff_version": importlib.metadata.version("ruff"),
    "seed": 2601010430,
    "generated_case_count": 100,
    "test_count": {
        "passed": counter.passed,
        "failed": counter.failed,
        "skipped": counter.skipped,
    },
    "smallest_order_sensitive_example": {
        "input": {
            "records": checks.ORDER_MUTANT_INPUT,
            "author": checks.ORDINARY_AUTHOR,
        },
        "expected": checks.ORDER_MUTANT_EXPECTED,
        "reversed_mutant_output": list(reversed(checks.ORDER_MUTANT_EXPECTED)),
        "mutant_is_detected": list(reversed(checks.ORDER_MUTANT_EXPECTED))
        != checks.ORDER_MUTANT_EXPECTED,
    },
    "cases": cases,
    "all_reference_cases_passed": all(case["passed"] for case in cases),
}
(TASK_DIR / "evidence.json").write_text(
    json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
)
sys.exit(
    exit_code != pytest.ExitCode.OK
    or not evidence["all_reference_cases_passed"]
)
