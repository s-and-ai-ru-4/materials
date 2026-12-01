"""Correctness check and short scaling observation for do_nothing."""

import json
import platform
import statistics
import sys
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "python-ellipsis"
sys.path.insert(0, str(SOURCE))
sys.path.insert(0, str(SOURCE / "tests"))

from ellipsis_example import do_nothing  # noqa: E402
import test_ellipsis_example  # noqa: E402


def benchmark():
    measurements = []
    for size in (100, 1_000, 10_000):
        # Correctness runs before timing, so assertions do not affect durations.
        outputs = [do_nothing() for _ in range(size)]
        if outputs != [None] * size:
            raise AssertionError(
                f"unexpected results for {size} calls: {outputs[:3]}"
            )

        durations = []
        for _ in range(5):
            started = time.perf_counter()
            for _ in range(size):
                do_nothing()
            durations.append(time.perf_counter() - started)
        measurements.append(
            {
                "input_size_n_calls": size,
                "repetitions": len(durations),
                "median_seconds": statistics.median(durations),
                "range_seconds": [min(durations), max(durations)],
                "correctness_expected": "all None",
                "correctness_actual": "all None",
            }
        )
    return measurements


def main():
    suite = unittest.defaultTestLoader.loadTestsFromModule(
        test_ellipsis_example
    )
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    data = {
        "command": "PATH=/private/tmp/python-install/cpython-3.11-macos-aarch64-none/bin:$PATH python3 work/R32-T059/check.py",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "ruff_version": "0.14.1",
        "normal_test_command": "cd python-ellipsis && PATH=/private/tmp/python-install/cpython-3.11-macos-aarch64-none/bin:$PATH python3 -m unittest discover -s tests -v",
        "ruff_format_check": "ruff 0.14.1 format --check python-ellipsis/ellipsis_example.py python-ellipsis/tests/test_ellipsis_example.py work/R32-T059/check.py",
        "ruff_lint_check": "ruff 0.14.1 check python-ellipsis/ellipsis_example.py python-ellipsis/tests/test_ellipsis_example.py work/R32-T059/check.py",
        "unittest_cases": result.testsRun,
        "contract_cases": [
            {
                "input_args": [],
                "invocation_count": 1,
                "expected": None,
                "actual": do_nothing(),
            },
            {
                "input_args": [],
                "invocation_count": 3,
                "expected": [None, None, None],
                "actual": [do_nothing() for _ in range(3)],
            },
        ],
        "source_anchor": "python-ellipsis/ellipsis_example.py:1 defines the zero-argument public function",
        "input_size_definition": "n is the number of repeated do_nothing() calls; the function itself has no parameters",
        "worst_case_complexity_per_call": "One invocation has worst-case O(1) time and O(1) auxiliary space by inspection.",
        "workload_bound": "n repeated invocations have O(n) total work.",
        "timing_caveat": "Observed loop timings include Python loop and function-call overhead and do not establish asymptotic complexity.",
        "measurements": benchmark(),
    }
    (Path(__file__).parent / "results.json").write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Passed {result.testsRun} focused unittest case(s); measured 3 sizes with 5 repetitions each."
    )


if __name__ == "__main__":
    main()
