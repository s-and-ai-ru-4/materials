"""Focused verification runner for R32-T038 (python-mixins-course/sequence.py)."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK_DIR = pathlib.Path(__file__).resolve().parent
SEQUENCE_PATH = ROOT / "python-mixins-course" / "sequence.py"
TEST_DIR = ROOT / "python-mixins-course" / "tests"
TEST_FILE = TEST_DIR / "test_sequence.py"

PRECONDITIONS = [
    {
        "line": "python-mixins-course/sequence.py#L4",
        "rule": "class Sequence(ABC) enables ABC abstract-method enforcement",
    },
    {
        "line": "python-mixins-course/sequence.py#L13-L15 (baseline #L5-L7)",
        "rule": "@abstractmethod __getitem__(self, index) must be overridden",
    },
    {
        "line": "python-mixins-course/sequence.py#L17-L19 (baseline #L9-L11)",
        "rule": "@abstractmethod __len__(self) must be overridden",
    },
]


def load_sequence_module():
    module_name = "sequence_r32_t038"
    sys.modules.pop(module_name, None)
    spec = importlib.util.spec_from_file_location(module_name, SEQUENCE_PATH)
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

    combined = f"{unittest_proc.stdout}\n{unittest_proc.stderr}"
    match = re.search(r"Ran (\d+) tests?", combined)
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
            str(SEQUENCE_PATH.relative_to(ROOT)),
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

    sequence_mod = load_sequence_module()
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

    # 1. Direct instantiation failure branch
    try:
        sequence_mod.Sequence()
        direct_err = "NO_EXCEPTION"
    except TypeError as exc:
        direct_err = f"TypeError(has_getitem={'__getitem__' in str(exc)}, has_len={'__len__' in str(exc)})"
    record_case(
        "direct_abc_instantiation_failure",
        {"call": "Sequence()"},
        "TypeError(has_getitem=True, has_len=True)",
        direct_err,
        "python-mixins-course/sequence.py#L4, #L13-L19",
    )

    # 2. Incomplete subclass fails while preserving caller state, followed by valid call
    class MissingLen(sequence_mod.Sequence):
        def __init__(self, items):
            self._items = items

        def __getitem__(self, index):
            return self._items[index]

    class ConcreteSeq(sequence_mod.Sequence):
        def __init__(self, items):
            self._items = list(items)

        def __getitem__(self, index):
            return self._items[index]

        def __len__(self):
            return len(self._items)

    caller_data = [10, 20, 30]
    try:
        MissingLen(caller_data)
        missing_len_err = "NO_EXCEPTION"
    except TypeError as exc:
        missing_len_err = f"TypeError(has_len={'__len__' in str(exc)})"
    valid_after = ConcreteSeq(caller_data)
    record_case(
        "incomplete_subclass_failure_then_valid_call",
        {"caller_data": [10, 20, 30]},
        {
            "failure": "TypeError(has_len=True)",
            "caller_data_after": [10, 20, 30],
            "valid_len": 3,
            "valid_item_0": 10,
        },
        {
            "failure": missing_len_err,
            "caller_data_after": caller_data,
            "valid_len": len(valid_after),
            "valid_item_0": valid_after[0],
        },
        "python-mixins-course/sequence.py#L4, #L17-L19",
    )

    # 3. Smallest valid concrete sequence
    empty_seq = ConcreteSeq([])
    record_case(
        "smallest_valid_concrete_sequence",
        {"items": []},
        {"len": 0},
        {"len": len(empty_seq)},
        "python-mixins-course/sequence.py#L4-L19 satisfied by ConcreteSeq",
    )

    results = {
        "task": "R32-T038",
        "target": "python-mixins-course/sequence.py:Sequence",
        "native_test_command": (
            f"{pathlib.Path(sys.executable).name} -m unittest discover "
            "-s python-mixins-course/tests -p test_*.py -v"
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
