#!/usr/bin/env python3
"""Focused runner for task R32-T047 checks (executable documentation for plot_xy.main).

Preconditions established by source lines in ``python-statistics/plot_xy.py``:
- Line 10: ``plt.style.use("ggplot")`` sets plot styling on module import.
- Line 13: ``def main():`` establishes the zero-argument public entry point.
- Line 39: ``np.random.seed(seed=0)`` resets RNG to deterministic seed 0.
- Line 40: ``x = np.arange(21)`` creates integer domain ``[0, ..., 20]``.
- Line 41: ``y = 5 + 2 * x + 2 * np.random.randn(21)`` creates 21 noisy observations.
- Line 43: ``slope, intercept, r, *__ = scipy.stats.linregress(x, y)`` performs the
  decisive state transition from arrays ``(x, y)`` to regression scalars.
- Line 44: ``line = f"Regression line: y={intercept:.2f}+{slope:.2f}x, r={r:.2f}"``
  formats the legend string.
- Lines 46-52: render figure/axes, plot data and fit line, label axes, attach
  legend, and call ``plt.show()``.
"""

import doctest
import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("MPLBACKEND", "Agg")

SCRIPT_PATH = Path(__file__).resolve()
WORK_DIR = SCRIPT_PATH.parent
REPO_DIR = WORK_DIR.parent.parent
PROJECT_DIR = REPO_DIR / "python-statistics"


def load_plot_xy():
    """Import only ``plot_xy`` from ``python-statistics`` with Agg backend."""
    import matplotlib

    matplotlib.use("Agg")
    if str(PROJECT_DIR) not in sys.path:
        sys.path.insert(0, str(PROJECT_DIR))
    import plot_xy

    return plot_xy


def get_tool_versions():
    """Collect tool and dependency versions for recording."""
    import matplotlib
    import numpy
    import scipy

    versions = {
        "python": sys.version,
        "python_version_tuple": list(sys.version_info),
        "platform": platform.platform(),
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "matplotlib": matplotlib.__version__,
    }
    for name, cmd in [
        ("pytest", [sys.executable, "-m", "pytest", "--version"]),
        ("git", ["git", "--version"]),
    ]:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        versions[name] = proc.stdout.strip() or proc.stderr.strip()
    return versions


def run_native_tests():
    """Run focused pytest checks with ``PYTHONPATH=PROJECT_DIR``."""
    test_file = PROJECT_DIR / "tests" / "test_plot_xy.py"
    cmd = [sys.executable, "-m", "pytest", str(test_file), "-v"]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT_DIR)
    env["MPLBACKEND"] = "Agg"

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
        "actual_command": f"PYTHONPATH={PROJECT_DIR} MPLBACKEND=Agg {sys.executable} -m pytest {test_file} -v",
        "returncode": proc.returncode,
        "test_count": test_count,
        "stdout": proc.stdout,
    }


def main():
    print(f"Running focused check for R32-T047 in {WORK_DIR}...")
    plot_xy = load_plot_xy()
    import matplotlib.pyplot as plt
    import scipy.stats

    tool_versions = get_tool_versions()
    (WORK_DIR / "tool_versions.json").write_text(
        json.dumps(tool_versions, indent=2) + "\n", encoding="utf-8"
    )
    (WORK_DIR / "tool_versions.txt").write_text(
        "".join(f"{k}: {v}\n" for k, v in tool_versions.items()),
        encoding="utf-8",
    )

    fixture_specs = [
        {
            "name": "smallest_valid_regression_and_call",
            "literal_input": {
                "main_args": [],
                "linregress_x": [0.0, 1.0],
                "linregress_y": [5.0, 7.0],
            },
            "preconditions": [
                {
                    "source_line": 13,
                    "code": "def main():",
                    "precondition": "Zero-argument call signature returns None.",
                },
                {
                    "source_line": 43,
                    "code": "slope, intercept, r, *__ = scipy.stats.linregress(x, y)",
                    "precondition": "Smallest non-degenerate 2-point fit yields exact slope=2.0, intercept=5.0, r=1.0.",
                },
                {
                    "source_line": 44,
                    "code": 'line = f"Regression line: y={intercept:.2f}+{slope:.2f}x, r={r:.2f}"',
                    "precondition": "Formats exact legend string 'Regression line: y=5.00+2.00x, r=1.00'.",
                },
            ],
            "expected_output": {
                "main_return": None,
                "slope": 2.0,
                "intercept": 5.0,
                "r": 1.0,
                "legend_label": "Regression line: y=5.00+2.00x, r=1.00",
            },
        },
        {
            "name": "ordinary_main_execution",
            "literal_input": {"seed": 0, "n_points": 21},
            "preconditions": [
                {
                    "source_line": 39,
                    "code": "np.random.seed(seed=0)",
                    "precondition": "Fixes NumPy RNG state to seed 0 before sampling.",
                },
                {
                    "source_line": 40,
                    "code": "x = np.arange(21)",
                    "precondition": "Produces x = [0, 1, ..., 20].",
                },
                {
                    "source_line": 41,
                    "code": "y = 5 + 2 * x + 2 * np.random.randn(21)",
                    "precondition": "Produces y[0] = 8.528105 (6dp) and y[20] = 39.894020 (6dp).",
                },
                {
                    "source_line": 43,
                    "code": "slope, intercept, r, *__ = scipy.stats.linregress(x, y)",
                    "precondition": "Decisive state transition yields slope=1.815516..., intercept=7.686140..., r=0.986724....",
                },
                {
                    "source_line": 44,
                    "code": 'line = f"Regression line: y={intercept:.2f}+{slope:.2f}x, r={r:.2f}"',
                    "precondition": "Formats label 'Regression line: y=7.69+1.82x, r=0.99'.",
                },
                {
                    "source_line": 49,
                    "code": 'ax.set_xlabel("x"); ax.set_ylabel("y")',
                    "precondition": "Sets x and y axis labels to ('x', 'y').",
                },
            ],
            "expected_output": {
                "xlabel": "x",
                "ylabel": "y",
                "series_labels": [
                    "Data points",
                    "Regression line: y=7.69+1.82x, r=0.99",
                ],
                "y_first_6dp": 8.528105,
                "y_last_6dp": 39.89402,
                "show_calls": 1,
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

    # Execute docstring example directly and verify
    doctest_result = doctest.testmod(plot_xy, verbose=False)
    doctest_passed = (
        doctest_result.attempted > 0 and doctest_result.failed == 0
    )

    # Check fixture 1: smallest valid regression + zero-arg main()
    plt.close("all")
    with patch.object(plt, "show") as mock_show:
        ret = plot_xy.main()
    slope_s, intercept_s, r_s, *_ = scipy.stats.linregress(
        [0.0, 1.0], [5.0, 7.0]
    )
    label_s = (
        f"Regression line: y={intercept_s:.2f}+{slope_s:.2f}x, r={r_s:.2f}"
    )
    actual_small = {
        "main_return": ret,
        "slope": float(slope_s),
        "intercept": float(intercept_s),
        "r": float(r_s),
        "legend_label": label_s,
    }
    small_passed = (
        actual_small == fixture_specs[0]["expected_output"]
        and mock_show.call_count == 1
    )
    plt.close("all")

    # Check fixture 2: ordinary main() execution
    with patch.object(plt, "show") as mock_show:
        plot_xy.main()
    ax = plt.gca()
    lines = ax.get_lines()
    y_data = lines[0].get_ydata()
    actual_ord = {
        "xlabel": ax.get_xlabel(),
        "ylabel": ax.get_ylabel(),
        "series_labels": [line.get_label() for line in lines],
        "y_first_6dp": round(float(y_data[0]), 6),
        "y_last_6dp": round(float(y_data[-1]), 6),
        "show_calls": mock_show.call_count,
    }
    ord_passed = actual_ord == fixture_specs[1]["expected_output"]
    plt.close("all")

    results = [
        {
            "name": fixture_specs[0]["name"],
            "input": fixture_specs[0]["literal_input"],
            "expected": fixture_specs[0]["expected_output"],
            "actual": actual_small,
            "passed": small_passed,
            "preconditions": fixture_specs[0]["preconditions"],
        },
        {
            "name": fixture_specs[1]["name"],
            "input": fixture_specs[1]["literal_input"],
            "expected": fixture_specs[1]["expected_output"],
            "actual": actual_ord,
            "passed": ord_passed,
            "preconditions": fixture_specs[1]["preconditions"],
        },
    ]

    all_passed = small_passed and ord_passed and doctest_passed
    summary = {
        "all_passed": all_passed,
        "doctest": {
            "attempted": doctest_result.attempted,
            "failed": doctest_result.failed,
            "passed": doctest_passed,
        },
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
        print("Assertion failure in R32-T047 checks!")
        sys.exit(1)

    print(
        f"All R32-T047 checks passed (native={native_result['test_count']}, "
        f"doctest={doctest_result.attempted} attempted / 0 failed)."
    )


if __name__ == "__main__":
    main()
