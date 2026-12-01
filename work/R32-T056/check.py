"""Focused behavior check for the price extrema display refactor."""

import json
import platform
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "python-operator-module"
sys.path.insert(0, str(SOURCE / "tests"))

import test_min_max  # noqa: E402


def main():
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_min_max)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)

    cases = [
        {
            "input": [100],
            "expected": "100\n100\n",
            "actual": test_min_max.capture_output([100]),
        },
        {
            "input": [100, 45, 345, 639],
            "expected": "45\n639\n",
            "actual": test_min_max.capture_output([100, 45, 345, 639]),
        },
    ]
    if any(case["actual"] != case["expected"] for case in cases):
        raise SystemExit(
            "recorded price-extrema outputs do not match their expectations"
        )
    data = {
        "command": "PATH=/private/tmp/python-install/cpython-3.11-macos-aarch64-none/bin:$PATH python3 work/R32-T056/check.py",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "ruff_version": "0.14.1",
        "unittest_cases": result.testsRun,
        "assertions": 7,
        "baseline_script_output_before_refactor": "45\n639\n",
        "source_anchor": "python-operator-module/min_max.py:1 declares fixture prices; lines 6-7 calculate extrema",
        "cases": cases,
        "ruff_format_check": "ruff 0.14.1 format --check python-operator-module/min_max.py python-operator-module/tests/test_min_max.py work/R32-T056/check.py",
        "ruff_lint_check": "ruff 0.14.1 check python-operator-module/min_max.py python-operator-module/tests/test_min_max.py work/R32-T056/check.py",
    }
    (Path(__file__).parent / "results.json").write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Passed {result.testsRun} focused unittest case(s).")


if __name__ == "__main__":
    main()
