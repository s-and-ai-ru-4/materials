"""Focused verification and mutation check runner for R32-T040 (rounding.py)."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK_DIR = pathlib.Path(__file__).resolve().parent
ROUNDING_PATH = ROOT / "python-rounding" / "rounding.py"
TEST_DIR = ROOT / "python-rounding" / "tests"
TEST_FILE = TEST_DIR / "test_rounding.py"

PRECONDITIONS = [
    {
        "line": "python-rounding/rounding.py#L4",
        "rule": "Public signature truncate(n, decimals=0)",
    },
    {
        "line": "python-rounding/rounding.py#L11 (baseline #L5)",
        "rule": "multiplier = 10**decimals scales n by 10**decimals",
    },
    {
        "line": "python-rounding/rounding.py#L12 (baseline #L6)",
        "rule": "int(n * multiplier) / multiplier truncates toward zero and returns float",
    },
]


def load_rounding_module(path: pathlib.Path = ROUNDING_PATH):
    module_name = f"rounding_r32_t040_{path.stem}"
    sys.modules.pop(module_name, None)
    spec = importlib.util.spec_from_file_location(module_name, path)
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


def verify_mutant_detection() -> dict[str, object]:
    original_src = ROUNDING_PATH.read_text(encoding="utf-8")
    mutant_src = original_src.replace(
        "return int(n * multiplier) / multiplier",
        "return math.floor(n * multiplier) / multiplier",
        1,
    )
    if mutant_src == original_src:
        raise RuntimeError("Failed to construct semantic mutant for truncate")

    with tempfile.TemporaryDirectory() as tmp_dir:
        mutant_path = pathlib.Path(tmp_dir) / "rounding.py"
        mutant_path.write_text(mutant_src, encoding="utf-8")

        runner_code = (
            "import pathlib, sys, unittest; "
            f"sys.path.insert(0, {str(TEST_DIR)!r}); "
            "import test_rounding; "
            f"test_rounding.rounding_mod = test_rounding.load_rounding_module(pathlib.Path({str(mutant_path)!r})); "
            "suite = unittest.defaultTestLoader.loadTestsFromName("
            "'TestTruncate.test_negative_number_truncates_toward_zero', test_rounding); "
            "res = unittest.TextTestRunner(verbosity=2).run(suite); "
            "raise SystemExit(0 if res.wasSuccessful() else 1)"
        )
        proc = subprocess.run(
            [sys.executable, "-c", runner_code],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            raise AssertionError(
                "Mutant unexpectedly passed test_negative_number_truncates_toward_zero"
            )
        return {
            "mutant_change": "int(n * multiplier) -> math.floor(n * multiplier)",
            "protected_test": "TestTruncate.test_negative_number_truncates_toward_zero",
            "mutant_returncode": proc.returncode,
            "mutant_killed": True,
            "mutant_output_excerpt": proc.stderr.strip().splitlines()[-1]
            if proc.stderr.strip()
            else "",
        }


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
            str(ROUNDING_PATH.relative_to(ROOT)),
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

    rounding_mod = load_rounding_module()
    cases: list[dict[str, object]] = []

    def record_case(
        name: str,
        inputs: dict[str, object],
        expected: object,
        actual: object,
        precondition: str,
    ) -> None:
        passed = actual == expected and type(actual) is type(expected)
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
        "smallest_valid_input",
        {"n": 0, "decimals": 0},
        0.0,
        rounding_mod.truncate(0, 0),
        "python-rounding/rounding.py#L11-L12 (10**0=1, int(0)/1=0.0)",
    )
    record_case(
        "ordinary_positive_input",
        {"n": 12.345, "decimals": 2},
        12.34,
        rounding_mod.truncate(12.345, 2),
        "python-rounding/rounding.py#L11-L12 (10**2=100, int(1234.5)/100=12.34)",
    )
    record_case(
        "negative_truncates_toward_zero",
        {"n": -1.9, "decimals": 0},
        -1.0,
        rounding_mod.truncate(-1.9, 0),
        "python-rounding/rounding.py#L12 int(-1.9)/1=-1.0 (differs from math.floor=-2.0)",
    )
    record_case(
        "negative_decimals_input",
        {"n": 1234, "decimals": -2},
        1200.0,
        rounding_mod.truncate(1234, -2),
        "python-rounding/rounding.py#L11-L12 (10**-2=0.01)",
    )

    mutant_check = verify_mutant_detection()

    results = {
        "task": "R32-T040",
        "target": "python-rounding/rounding.py:truncate",
        "native_test_command": (
            f"{pathlib.Path(sys.executable).name} -m unittest discover "
            "-s python-rounding/tests -p test_*.py -v"
        ),
        "nonzero_test_count": test_count,
        "tool_versions": {
            "python": sys.version.split()[0],
            "ruff": ruff_version,
        },
        "preconditions": PRECONDITIONS,
        "lint_checks": lint_results,
        "cases": cases,
        "mutant_verification": mutant_check,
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
        f"[MUTANT KILLED] {mutant_check['protected_test']} failed on "
        f"{mutant_check['mutant_change']} (rc={mutant_check['mutant_returncode']})"
    )
    print(
        f"All {len(cases)} direct checks, mutant detection, and "
        f"{test_count} unit tests passed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_focused_checks())
