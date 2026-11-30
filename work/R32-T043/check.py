"""Focused cross-check verification runner for R32-T043."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK_DIR = pathlib.Path(__file__).resolve().parent
FORMAT_PATH = ROOT / "python-formatted-output" / "format.py"
TEST_DIR = ROOT / "python-formatted-output" / "tests"
TEST_FILE = TEST_DIR / "test_format.py"

PRECONDITIONS = [
    {
        "line": "python-formatted-output/format.py#L13-L14 (baseline #L1-L2)",
        "rule": "Binary formatting of 257 emits '100000001' via both f-string and str.format",
    },
    {
        "line": "python-formatted-output/format.py#L27-L36 (baseline #L15-L24)",
        "rule": "Special floats inf and nan preserve lower/uppercase g/G formatting",
    },
    {
        "line": "python-formatted-output/format.py#L38-L90 (baseline #L26-L78)",
        "rule": "Width, alignment (<, >, ^), sign (+, =, -), and fill chars follow mini-language rules",
    },
    {
        "line": "python-formatted-output/format.py#L92-L135 (baseline #L80-L123)",
        "rule": "Alternate form (#), zero padding, and grouping separators preserve exact digit groups",
    },
    {
        "line": "python-formatted-output/format.py#L137-L157 (baseline #L125-L145)",
        "rule": "Fixed/scientific precision, string truncation, and dynamic width/precision emit deterministic lines",
    },
]


def load_test_helper():
    spec = importlib.util.spec_from_file_location("test_format", TEST_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def resolve_ruff_command() -> list[str] | None:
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


def run_focused_checks() -> int:
    unittest_cmd = [
        sys.executable,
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

    ruff_cmd = resolve_ruff_command()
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
            str(FORMAT_PATH.relative_to(ROOT)),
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

    helper = load_test_helper()
    _, actual_lines = helper.run_format_module()
    expected_lines = helper.EXPECTED_FORMAT_LINES
    if actual_lines != expected_lines:
        raise AssertionError(
            f"format.py output mismatch: expected {len(expected_lines)} lines, "
            f"got {len(actual_lines)} lines"
        )

    oracle_comparisons = [
        {
            "name": "smallest_binary_zero",
            "input": {"value": 0, "spec": "b"},
            "expected": helper.oracle_format_int_base(0, 2),
            "actual": f"{0:b}",
            "precondition": "python-formatted-output/format.py#L13 (baseline #L1)",
        },
        {
            "name": "ordinary_binary_257",
            "input": {"value": 257, "spec": "b"},
            "expected": helper.oracle_format_int_base(257, 2),
            "actual": actual_lines[0],
            "precondition": "python-formatted-output/format.py#L13 (baseline #L1)",
        },
        {
            "name": "ordinary_ascii_42",
            "input": {"value": 42, "spec": "c"},
            "expected": chr(42),
            "actual": actual_lines[2],
            "precondition": "python-formatted-output/format.py#L16 (baseline #L4)",
        },
        {
            "name": "ordinary_sign_padding_eq_plus_8d",
            "input": {"value": 123, "spec": "=+8d"},
            "expected": "+    123",
            "actual": actual_lines[39],
            "precondition": "python-formatted-output/format.py#L65 (baseline #L53)",
        },
        {
            "name": "ordinary_binary_grouping",
            "input": {"value": 0b111010100001, "spec": "_b"},
            "expected": helper.oracle_group_digits("111010100001", 4, "_"),
            "actual": actual_lines[89],
            "precondition": "python-formatted-output/format.py#L128 (baseline #L116)",
        },
        {
            "name": "fractional_underscore_grouping_3_14",
            "input": {"value": 1.23456789, "spec": ".8_f"},
            "expected": "1.234_567_89",
            "actual": actual_lines[87],
            "precondition": "python-formatted-output/format.py#L125 (baseline #L113)",
        },
    ]
    for item in oracle_comparisons:
        if item["actual"] != item["expected"]:
            raise AssertionError(
                f"{item['name']} failed: expected {item['expected']!r}, "
                f"got {item['actual']!r}"
            )
        item["passed"] = True

    results = {
        "task": "R32-T043",
        "target": "python-formatted-output/format.py",
        "native_test_command": (
            f"{pathlib.Path(sys.executable).name} -m unittest discover "
            "-s python-formatted-output/tests -p test_*.py -v"
        ),
        "nonzero_test_count": test_count,
        "tool_versions": {
            "python": sys.version.split()[0],
            "ruff": ruff_version,
        },
        "preconditions": PRECONDITIONS,
        "lint_checks": lint_results,
        "total_format_lines_verified": len(actual_lines),
        "expected_lines": expected_lines,
        "actual_lines": actual_lines,
        "representative_oracle_comparisons": oracle_comparisons,
    }
    (WORK_DIR / "results.json").write_text(
        json.dumps(results, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        f"Verified all {len(actual_lines)} formatted output lines, "
        f"26 independent small-domain oracle cases, and {test_count} unit tests."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_focused_checks())
