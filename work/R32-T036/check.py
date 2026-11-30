"""Focused verification runner for R32-T036 (python-311/count.py)."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import subprocess
import sys
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK_DIR = pathlib.Path(__file__).resolve().parent
COUNT_PATH = ROOT / "python-311" / "count.py"
TEST_DIR = ROOT / "python-311" / "tests"
TEST_FILE = TEST_DIR / "test_count.py"

PRECONDITIONS = [
    {
        "line": "python-311/count.py#L7",
        "rule": "colorama.init() runs on module import",
    },
    {
        "line": "python-311/count.py#L10-L13 (refactored from #L11)",
        "rule": "_format_line_at(row, text) maps 0-based row offset to 1-based terminal_row = 1 + row and prepends Cursor.POS(1, terminal_row) to str(text)",
    },
    {
        "line": "python-311/count.py#L16-L19 (baseline #L10-L12)",
        "rule": "print_at(row, text) prints the positioned text and calls time.sleep(0.03)",
    },
]


def load_count_module():
    module_name = "count_r32_t036"
    sys.modules.pop(module_name, None)
    spec = importlib.util.spec_from_file_location(module_name, COUNT_PATH)
    module = importlib.util.module_from_spec(spec)
    with patch("colorama.init"):
        spec.loader.exec_module(module)
    return module


def resolve_python_with_ruff() -> list[str] | None:
    venv_python = ROOT / ".venv" / "bin" / "python"
    for candidate in (sys.executable, str(venv_python)):
        if not pathlib.Path(candidate).exists():
            continue
        probe = subprocess.run(
            [candidate, "-m", "ruff", "--version"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if probe.returncode == 0:
            return [candidate, "-m", "ruff"]
    return None


def resolve_test_python() -> str:
    venv_python = ROOT / ".venv" / "bin" / "python"
    probe = subprocess.run(
        [sys.executable, "-c", "import colorama"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if probe.returncode == 0:
        return sys.executable
    if venv_python.exists():
        return str(venv_python)
    return sys.executable


def run_focused_checks() -> int:
    test_python = resolve_test_python()
    unittest_cmd = [
        test_python,
        "-m",
        "unittest",
        "discover",
        "-s",
        str(TEST_DIR),
        "-p",
        "test_*.py",
        "-v",
    ]
    unittest_proc = subprocess.run(
        unittest_cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if unittest_proc.stdout:
        print(unittest_proc.stdout, end="")
    if unittest_proc.stderr:
        print(unittest_proc.stderr, file=sys.stderr, end="")
    if unittest_proc.returncode != 0:
        return unittest_proc.returncode

    combined_output = f"{unittest_proc.stdout}\n{unittest_proc.stderr}"
    match = re.search(r"Ran (\d+) tests?", combined_output)
    test_count = int(match.group(1)) if match else 0
    if test_count <= 0:
        print("Expected nonzero unittest count, got 0", file=sys.stderr)
        return 1

    ruff_cmd = resolve_python_with_ruff()
    ruff_version = "unavailable"
    lint_results: list[dict[str, object]] = []
    if ruff_cmd is not None:
        version_proc = subprocess.run(
            [*ruff_cmd, "--version"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        ruff_version = version_proc.stdout.strip()
        scoped_paths = [
            str(COUNT_PATH.relative_to(ROOT)),
            str(TEST_FILE.relative_to(ROOT)),
            str(pathlib.Path(__file__).resolve().relative_to(ROOT)),
        ]
        for args in (["format", "--check"], ["check"]):
            cmd = [*ruff_cmd, *args, *scoped_paths]
            proc = subprocess.run(
                cmd, cwd=ROOT, capture_output=True, text=True
            )
            lint_results.append(
                {
                    "command": " ".join(cmd),
                    "returncode": proc.returncode,
                    "stdout": proc.stdout.strip(),
                    "stderr": proc.stderr.strip(),
                }
            )
            if proc.returncode != 0:
                print(proc.stdout, proc.stderr, file=sys.stderr)
                return proc.returncode

    count_mod = load_count_module()
    cases: list[dict[str, object]] = []

    def run_direct_case(
        name: str,
        row: int,
        text: object,
        expected_printed: str,
        precondition: str,
    ) -> None:
        with (
            patch("builtins.print") as mock_print,
            patch.object(count_mod.time, "sleep") as mock_sleep,
        ):
            ret = count_mod.print_at(row, text)
        actual_printed = (
            mock_print.call_args.args[0] if mock_print.call_args else None
        )
        actual_sleep = (
            mock_sleep.call_args.args[0] if mock_sleep.call_args else None
        )
        expected = {
            "return": None,
            "printed": expected_printed,
            "sleep": 0.03,
        }
        actual = {
            "return": ret,
            "printed": actual_printed,
            "sleep": actual_sleep,
        }
        passed = actual == expected
        cases.append(
            {
                "name": name,
                "inputs": {"row": row, "text": text},
                "expected": expected,
                "actual": actual,
                "precondition": precondition,
                "passed": passed,
            }
        )
        if not passed:
            raise AssertionError(
                f"{name} failed: expected {expected!r}, got {actual!r}"
            )

    run_direct_case(
        "smallest_valid_input",
        0,
        "",
        "\x1b[1;1H",
        "python-311/count.py#L10-L19 (1 + 0 = 1 -> '\\x1b[1;1H' + str(''))",
    )
    run_direct_case(
        "ordinary_input",
        2,
        "count.py             □□□ (3)",
        "\x1b[3;1Hcount.py             □□□ (3)",
        "python-311/count.py#L10-L19 (1 + 2 = 3 -> '\\x1b[3;1H' + text)",
    )
    run_direct_case(
        "non_string_text",
        1,
        42,
        "\x1b[2;1H42",
        "python-311/count.py#L13 str(text) converts non-string text",
    )

    results = {
        "task": "R32-T036",
        "target": "python-311/count.py:print_at",
        "native_test_command": (
            f"{pathlib.Path(test_python).name} -m unittest discover "
            "-s python-311/tests -p test_*.py -v"
        ),
        "nonzero_test_count": test_count,
        "tool_versions": {
            "python": sys.version.split()[0],
            "ruff": ruff_version,
        },
        "preconditions": PRECONDITIONS,
        "lint_checks": lint_results,
        "cases": cases,
    }
    (WORK_DIR / "results.json").write_text(
        json.dumps(results, indent=2) + "\n",
        encoding="utf-8",
    )

    for case in cases:
        print(
            f"[PASS] {case['name']}: expected={case['expected']!r} "
            f"actual={case['actual']!r}"
        )
    print(
        f"All {len(cases)} direct checks and {test_count} unit tests passed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_focused_checks())
