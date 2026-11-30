#!/usr/bin/env python3
"""Focused runner for task R32-T046 checks.

Preconditions established by source lines in
``python-pyproject-toml/snakesay-project/snakesay/snake.py``:
- Line 12: ``def bubble(message):`` establishes the single-argument interface.
- Line 13: ``bubble_length = len(message) + 2`` establishes bubble border width.
- Line 14: ``top_border = "_" * bubble_length`` establishes top underscore border.
- Line 15: ``bottom_border = "‾" * bubble_length`` establishes bottom overline border.
- Lines 16-19: return template establishes ``\\n {top_border}\\n( {message} )    \\n {bottom_border}``.
"""

import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

SCRIPT_PATH = Path(__file__).resolve()
WORK_DIR = SCRIPT_PATH.parent
REPO_DIR = WORK_DIR.parent.parent
PROJECT_DIR = REPO_DIR / "python-pyproject-toml" / "snakesay-project"


def load_snake_module():
    """Import only ``snakesay.snake`` with ``PROJECT_DIR`` on ``sys.path``."""
    if str(PROJECT_DIR) not in sys.path:
        sys.path.insert(0, str(PROJECT_DIR))
    from snakesay import snake

    return snake


def get_tool_versions():
    """Collect tool versions for recording."""
    versions = {
        "python": sys.version,
        "python_version_tuple": list(sys.version_info),
        "platform": platform.platform(),
        "system": platform.system(),
        "machine": platform.machine(),
    }
    for name, cmd in [
        ("pytest", [sys.executable, "-m", "pytest", "--version"]),
        ("git", ["git", "--version"]),
    ]:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        versions[name] = proc.stdout.strip() or proc.stderr.strip()
    return versions


def run_native_tests():
    """Run focused pytest tests using ``PYTHONPATH=PROJECT_DIR``."""
    test_file = PROJECT_DIR / "tests" / "test_snake.py"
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


def main():
    print(f"Running focused check for R32-T046 in {WORK_DIR}...")
    snake = load_snake_module()

    tool_versions = get_tool_versions()
    versions_json_path = WORK_DIR / "tool_versions.json"
    versions_txt_path = WORK_DIR / "tool_versions.txt"

    versions_json_path.write_text(
        json.dumps(tool_versions, indent=2) + "\n", encoding="utf-8"
    )
    versions_txt_path.write_text(
        "".join(f"{k}: {v}\n" for k, v in tool_versions.items()),
        encoding="utf-8",
    )

    fixture_specs = [
        {
            "name": "smallest_valid_input",
            "literal_input": "",
            "preconditions": [
                {
                    "source_line": 12,
                    "code": "def bubble(message):",
                    "precondition": "Parameter message accepts empty string without error.",
                },
                {
                    "source_line": 13,
                    "code": "bubble_length = len(message) + 2",
                    "precondition": "len('') is 0, establishing bubble_length = 0 + 2 = 2.",
                },
                {
                    "source_line": 14,
                    "code": 'top_border = "_" * bubble_length',
                    "precondition": "Top border string is '__'.",
                },
                {
                    "source_line": 15,
                    "code": 'bottom_border = "‾" * bubble_length',
                    "precondition": "Bottom border string is '‾‾'.",
                },
                {
                    "source_line": 16,
                    "code": 'return f"\\n {top_border}\\n( {message} )    \\n {bottom_border}"',
                    "precondition": "Message row format is '(  )    ' with 4 trailing spaces.",
                },
            ],
            "expected_output": "\n __\n(  )    \n ‾‾",
        },
        {
            "name": "ordinary_input",
            "literal_input": "Hello World!",
            "preconditions": [
                {
                    "source_line": 12,
                    "code": "def bubble(message):",
                    "precondition": "Parameter message accepts standard ASCII string 'Hello World!'.",
                },
                {
                    "source_line": 13,
                    "code": "bubble_length = len(message) + 2",
                    "precondition": "len('Hello World!') is 12, establishing bubble_length = 12 + 2 = 14.",
                },
                {
                    "source_line": 14,
                    "code": 'top_border = "_" * bubble_length',
                    "precondition": "Top border string is '_' * 14.",
                },
                {
                    "source_line": 15,
                    "code": 'bottom_border = "‾" * bubble_length',
                    "precondition": "Bottom border string is '‾' * 14.",
                },
                {
                    "source_line": 16,
                    "code": 'return f"\\n {top_border}\\n( {message} )    \\n {bottom_border}"',
                    "precondition": "Message row format is '( Hello World! )    ' with 4 trailing spaces.",
                },
            ],
            "expected_output": "\n ______________\n( Hello World! )    \n ‾‾‾‾‾‾‾‾‾‾‾‾‾‾",
        },
    ]

    inputs_json_path = WORK_DIR / "inputs.json"
    inputs_json_path.write_text(
        json.dumps(fixture_specs, indent=2) + "\n", encoding="utf-8"
    )

    native_result = run_native_tests()
    print(
        f"Native check passed: command={native_result['actual_command']!r}, "
        f"count={native_result['test_count']}"
    )

    io_mock_passed = False
    with patch("builtins.print") as mock_print:
        snake.say("pre-check")
        assert mock_print.call_count == 2
        io_mock_passed = True

    results = []
    all_passed = True
    for spec in fixture_specs:
        inp = spec["literal_input"]
        expected = spec["expected_output"]
        actual = snake.bubble(inp)
        passed = actual == expected
        if not passed:
            all_passed = False
        results.append(
            {
                "name": spec["name"],
                "input": inp,
                "expected": expected,
                "actual": actual,
                "passed": passed,
                "preconditions": spec["preconditions"],
            }
        )

    results_summary = {
        "all_passed": all_passed,
        "io_mock_passed": io_mock_passed,
        "native_tests": {
            "actual_command": native_result["actual_command"],
            "test_count": native_result["test_count"],
        },
        "results": results,
    }
    results_json_path = WORK_DIR / "results.json"
    results_json_path.write_text(
        json.dumps(results_summary, indent=2) + "\n", encoding="utf-8"
    )

    if not all_passed:
        print("Assertion failure in fixture checks!")
        for r in results:
            if not r["passed"]:
                print(
                    f"Failed {r['name']}: expected {r['expected']!r}, got {r['actual']!r}"
                )
        sys.exit(1)

    print(f"All {len(results)} fixture checks passed successfully.")


if __name__ == "__main__":
    main()
