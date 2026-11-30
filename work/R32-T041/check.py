"""Focused verification runner for R32-T041 (python-list/chunks.py)."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK_DIR = pathlib.Path(__file__).resolve().parent
CHUNKS_PATH = ROOT / "python-list" / "chunks.py"
TEST_DIR = ROOT / "python-list" / "tests"
TEST_FILE = TEST_DIR / "test_chunks.py"

PRECONDITIONS = [
    {
        "line": "python-list/chunks.py#L1",
        "rule": "Public signature split_list(list_object, chunk_size)",
    },
    {
        "line": "python-list/chunks.py#L13 (baseline #L2)",
        "rule": "Source anchor chunks = [] initializes a fresh outer list per call",
    },
    {
        "line": "python-list/chunks.py#L14 (baseline #L3)",
        "rule": (
            "range(0, len(list_object), chunk_size) requires __len__, "
            "integer chunk_size, and chunk_size != 0"
        ),
    },
    {
        "line": "python-list/chunks.py#L16 (baseline #L5)",
        "rule": "list_object[start:stop] requires sliceable sequence input",
    },
    {
        "line": "python-list/chunks.py#L17 (baseline #L6)",
        "rule": "Returns accumulated list of slices without mutating input",
    },
]


def load_chunks_module():
    spec = importlib.util.spec_from_file_location("chunks", CHUNKS_PATH)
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
            str(CHUNKS_PATH.relative_to(ROOT)),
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

    chunks_mod = load_chunks_module()
    cases: list[dict[str, object]] = []

    def record_case(
        name: str,
        inputs: dict[str, object],
        expected: object,
        actual: object,
        precondition: str,
    ) -> None:
        passed = actual == expected
        cases.append(
            {
                "name": name,
                "inputs": inputs,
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

    record_case(
        "smallest_valid_empty_list",
        {"list_object": [], "chunk_size": 1},
        [],
        chunks_mod.split_list([], 1),
        "python-list/chunks.py#L13 (chunks = []) & #L14 (range(0, 0, 1))",
    )
    record_case(
        "smallest_nonempty_input",
        {"list_object": [1], "chunk_size": 1},
        [[1]],
        chunks_mod.split_list([1], 1),
        "python-list/chunks.py#L14-L16",
    )
    record_case(
        "ordinary_uneven_input",
        {"list_object": [1, 2, 3, 4, 5], "chunk_size": 2},
        [[1, 2], [3, 4], [5]],
        chunks_mod.split_list([1, 2, 3, 4, 5], 2),
        "python-list/chunks.py#L14-L17",
    )
    record_case(
        "repeated_values_input",
        {"list_object": [7, 7, 7, 7], "chunk_size": 2},
        [[7, 7], [7, 7]],
        chunks_mod.split_list([7, 7, 7, 7], 2),
        "python-list/chunks.py#L16 preserves duplicate elements",
    )
    record_case(
        "negative_step_boundary",
        {"list_object": [1, 2, 3], "chunk_size": -1},
        [],
        chunks_mod.split_list([1, 2, 3], -1),
        "python-list/chunks.py#L14 empty forward range when chunk_size < 0",
    )

    try:
        chunks_mod.split_list([1, 2, 3], 0)
        zero_actual = "NO_EXCEPTION"
    except ValueError as exc:
        zero_actual = f"ValueError: {exc}"
    record_case(
        "zero_chunk_size_boundary",
        {"list_object": [1, 2, 3], "chunk_size": 0},
        "ValueError: range() arg 3 must not be zero",
        zero_actual,
        "python-list/chunks.py#L14 range(..., 0) raises ValueError",
    )

    sample = [1, 2, 3, 4, 5]
    out = chunks_mod.split_list(sample, 2)
    out.append([99])
    record_case(
        "input_non_mutation_and_fresh_output",
        {"list_object": [1, 2, 3, 4, 5], "chunk_size": 2},
        {
            "input_after": [1, 2, 3, 4, 5],
            "fresh_second_call": [[1, 2], [3, 4], [5]],
        },
        {
            "input_after": sample,
            "fresh_second_call": chunks_mod.split_list(sample, 2),
        },
        "python-list/chunks.py#L13 allocates fresh chunks = [] per call",
    )

    results = {
        "task": "R32-T041",
        "target": "python-list/chunks.py:split_list",
        "native_test_command": (
            f"{pathlib.Path(sys.executable).name} -m unittest discover "
            "-s python-list/tests -p test_*.py -v"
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
