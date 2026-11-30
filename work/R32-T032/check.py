"""Run the focused scraper checks and save reproducible evidence."""

import json
import platform
import sys
import unittest
from pathlib import Path


TASK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK_DIR))

import test_scraper  # noqa: E402


suite = unittest.defaultTestLoader.loadTestsFromTestCase(
    test_scraper.ExtractPythonJobsTests
)
result = unittest.TextTestRunner(verbosity=2).run(suite)

cases = []
for case in test_scraper.CASES:
    actual = test_scraper.extract_python_jobs(case["html"])
    cases.append(
        {
            "name": case["name"],
            "input_html": case["html"],
            "source_precondition": case["source_precondition"],
            "expected": case["expected"],
            "actual": actual,
            "passed": actual == case["expected"],
        }
    )

evidence = {
    "command": "python3 work/R32-T032/check.py",
    "python_version": platform.python_version(),
    "requests_version": __import__("requests").__version__,
    "beautifulsoup4_version": __import__("bs4").__version__,
    "tests_run": result.testsRun,
    "failures": len(result.failures),
    "errors": len(result.errors),
    "cases": cases,
}
(TASK_DIR / "evidence.json").write_text(
    json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
)

sys.exit(
    not result.wasSuccessful() or not all(case["passed"] for case in cases)
)
