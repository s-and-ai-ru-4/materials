"""Run focused double tests with python-project-for-agentic-coding config."""

import importlib.metadata
import json
import os
import platform
import sys
from pathlib import Path

import pytest


TASK_DIR = Path(__file__).resolve().parent
ROOT = TASK_DIR.parents[1]
PROJECT = ROOT / "python-project-for-agentic-coding"
sys.path.insert(0, str(TASK_DIR))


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


counter = TestCounts()
os.chdir(PROJECT)
exit_code = pytest.main(
    [
        "-c",
        str(PROJECT / "pyproject.toml"),
        str(TASK_DIR / "test_double_repeatability.py"),
        "-q",
    ],
    plugins=[counter],
)
import test_double_repeatability as checks  # noqa: E402

cases = []
for name, value, expected in (
    ("smallest_valid_integer", 0, 0),
    ("ordinary_integer", 21, 42),
):
    first = checks.double(value)
    second = checks.double(value)
    cases.append(
        {
            "name": name,
            "source_precondition": checks.SOURCE,
            "input": value,
            "fresh_equivalent_input": value,
            "expected": expected,
            "actual": first,
            "repeat_actual": second,
            "result_type": type(first).__name__,
            "input_after_calls": value,
            "passed": type(first) is int
            and first == expected
            and second == expected,
        }
    )

prior_call = checks.double(8)
after_prior_call = checks.double(21)
cases.append(
    {
        "name": "ordinary_input_after_another_valid_input",
        "source_precondition": checks.SOURCE,
        "prior_input": 8,
        "prior_expected": 16,
        "prior_actual": prior_call,
        "input": 21,
        "expected": 42,
        "actual": after_prior_call,
        "result_type": type(after_prior_call).__name__,
        "passed": prior_call == 16 and after_prior_call == 42,
    }
)
evidence = {
    "command": "python3 work/R32-T035/check.py",
    "native_pytest_command": (
        "pytest -c python-project-for-agentic-coding/pyproject.toml "
        "work/R32-T035/test_double_repeatability.py -q"
    ),
    "python_version": platform.python_version(),
    "pytest_version": importlib.metadata.version("pytest"),
    "ruff_version": importlib.metadata.version("ruff"),
    "observable_dependencies": [],
    "dependency_note": "double reads no clock, randomness, network, files, or UI; it is value * 2.",
    "test_count": {
        "passed": counter.passed,
        "failed": counter.failed,
        "skipped": counter.skipped,
    },
    "cases": cases,
    "all_cases_passed": all(case["passed"] for case in cases),
}
(TASK_DIR / "evidence.json").write_text(
    json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
)
sys.exit(exit_code != pytest.ExitCode.OK or not evidence["all_cases_passed"])
