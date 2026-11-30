"""Focused verification and complexity runner for R32-T039 (map.py)."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import random
import re
import statistics
import subprocess
import sys
import time
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK_DIR = pathlib.Path(__file__).resolve().parent
MAP_PATH = ROOT / "python-list-comprehension" / "map.py"
TEST_DIR = ROOT / "python-list-comprehension" / "tests"
TEST_FILE = TEST_DIR / "test_map.py"

SEED = 2601010232
SIZES = (1_000, 10_000, 50_000)
REPETITIONS = 5

PRECONDITIONS = [
    {
        "line": "python-list-comprehension/map.py#L1",
        "rule": "Source fixture anchor prices = [1.09, 23.56, 57.84, 4.56, 6.78]",
    },
    {
        "line": "python-list-comprehension/map.py#L2",
        "rule": "TAX_RATE = 0.08 establishes constant multiplier 1.08",
    },
    {
        "line": "python-list-comprehension/map.py#L5-L9 (baseline #L5-L6)",
        "rule": "get_price_with_tax(price) returns price * (1 + TAX_RATE) in O(1) per call",
    },
    {
        "line": "python-list-comprehension/map.py#L12-L13 (baseline #L9-L10)",
        "rule": "map(get_price_with_tax, prices) evaluates across n = len(prices) inputs",
    },
]


def load_map_module():
    module_name = "map_r32_t039"
    sys.modules.pop(module_name, None)
    spec = importlib.util.spec_from_file_location(module_name, MAP_PATH)
    module = importlib.util.module_from_spec(spec)
    with patch("builtins.print"):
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


def run_scaling_experiment(map_mod) -> list[dict[str, object]]:
    rng = random.Random(SEED)
    measurements: list[dict[str, object]] = []

    for n in SIZES:
        durations_ns: list[int] = []
        for _ in range(REPETITIONS):
            # Fresh input generated outside the timed interval
            batch = [round(rng.uniform(0.01, 500.0), 2) for _ in range(n)]

            start_ns = time.perf_counter_ns()
            outputs = list(map(map_mod.get_price_with_tax, batch))
            elapsed_ns = time.perf_counter_ns() - start_ns
            durations_ns.append(elapsed_ns)

            # Correctness verified outside the timed interval
            if len(outputs) != n:
                raise AssertionError(
                    f"Length mismatch for n={n}: expected {n}, got {len(outputs)}"
                )
            for price, got in zip(batch, outputs, strict=True):
                expected = price * (1 + 0.08)
                if abs(got - expected) > 1e-12:
                    raise AssertionError(
                        f"Value mismatch for price={price}: "
                        f"expected {expected!r}, got {got!r}"
                    )

        min_ns = min(durations_ns)
        max_ns = max(durations_ns)
        median_ns = int(statistics.median(durations_ns))
        measurements.append(
            {
                "n": n,
                "repetitions": REPETITIONS,
                "calls_per_run": n,
                "scalar_ops_per_run": 2 * n,
                "durations_ns": durations_ns,
                "median_ns": median_ns,
                "min_ns": min_ns,
                "max_ns": max_ns,
                "range_ns": max_ns - min_ns,
                "median_ns_per_item": round(median_ns / n, 2),
                "correctness_passed": True,
            }
        )
    return measurements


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
            str(MAP_PATH.relative_to(ROOT)),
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

    map_mod = load_map_module()
    cases: list[dict[str, object]] = []

    def record_case(
        name: str,
        inputs: object,
        expected: object,
        actual: object,
        precondition: str,
        tol: float | None = None,
    ) -> None:
        if tol is not None and isinstance(expected, float):
            passed = abs(actual - expected) <= tol
        elif tol is not None and isinstance(expected, list):
            passed = len(actual) == len(expected) and all(
                abs(a - e) <= tol
                for a, e in zip(actual, expected, strict=True)
            )
        else:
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
        "smallest_valid_input",
        {"price": 0.0},
        0.0,
        map_mod.get_price_with_tax(0.0),
        "python-list-comprehension/map.py#L2, #L9 (0.0 * 1.08 == 0.0)",
    )
    record_case(
        "ordinary_anchor_price",
        {"price": 23.56},
        25.4448,
        map_mod.get_price_with_tax(23.56),
        "python-list-comprehension/map.py#L1, #L2, #L9 (23.56 * 1.08 == 25.4448)",
        tol=1e-12,
    )
    anchor_prices = [1.09, 23.56, 57.84, 4.56, 6.78]
    record_case(
        "anchor_batch_prices",
        {"prices": anchor_prices},
        [1.1772, 25.4448, 62.4672, 4.9248, 7.3224],
        list(map(map_mod.get_price_with_tax, anchor_prices)),
        "python-list-comprehension/map.py#L1, #L12",
        tol=1e-12,
    )

    measurements = run_scaling_experiment(map_mod)

    results = {
        "task": "R32-T039",
        "target": "python-list-comprehension/map.py:get_price_with_tax",
        "input_size_variable": "n = len(batch) prices passed to map(get_price_with_tax, batch)",
        "complexity_claim": (
            "Worst-case O(1) time and O(1) auxiliary space per call; "
            "worst-case O(n) time and O(n) output space over n prices."
        ),
        "seed": SEED,
        "native_test_command": (
            f"{pathlib.Path(sys.executable).name} -m unittest discover "
            "-s python-list-comprehension/tests -p test_*.py -v"
        ),
        "nonzero_test_count": test_count,
        "tool_versions": {
            "python": sys.version.split()[0],
            "ruff": ruff_version,
        },
        "preconditions": PRECONDITIONS,
        "lint_checks": lint_results,
        "cases": cases,
        "scaling_measurements": measurements,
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
    for m in measurements:
        print(
            f"[SCALE] n={m['n']}: calls={m['calls_per_run']}, "
            f"median_ns={m['median_ns']}, "
            f"range_ns={m['range_ns']} ({m['min_ns']}..{m['max_ns']}), "
            f"ns_per_item={m['median_ns_per_item']}"
        )
    print(
        f"All {len(cases)} direct checks, {len(measurements)} scaling sizes, "
        f"and {test_count} unit tests passed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_focused_checks())
