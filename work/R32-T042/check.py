"""Focused boundary verification runner for R32-T042."""

from __future__ import annotations

import importlib
import importlib.util
import io
import json
import pathlib
import re
import subprocess
import sys
import types
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK_DIR = pathlib.Path(__file__).resolve().parent
BROKEN_DIR = ROOT / "python-circular-imports" / "broken"
MAIN_PATH = BROKEN_DIR / "main.py"
TEST_DIR = ROOT / "python-circular-imports" / "tests"
TEST_FILE = TEST_DIR / "test_broken_main.py"

PRECONDITIONS = [
    {
        "line": "python-circular-imports/broken/main.py#L11 (baseline #L1)",
        "rule": "from shop.product import Product triggers circular import on cold sys.modules",
    },
    {
        "line": "python-circular-imports/broken/shop/product.py#L1",
        "rule": "from shop.order import Order initiates cycle into shop.order",
    },
    {
        "line": "python-circular-imports/broken/shop/order.py#L1",
        "rule": "from shop.product import Product fails while shop.product lacks Product",
    },
    {
        "line": "python-circular-imports/broken/main.py#L13-L17 (baseline #L3-L7)",
        "rule": "Product('Laptop', 1000.0).order(1) + add_shipping() prints 1004.99 when pre-bound",
    },
    {
        "line": "python-circular-imports/broken/shop/order.py#L3,L13,L15-L17",
        "rule": "SHIPPING_FEE = 4.99; get_total() = product.price * quantity + sum(extras)",
    },
]


def load_test_helper():
    spec = importlib.util.spec_from_file_location(
        "test_broken_main", TEST_FILE
    )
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
            str(MAIN_PATH.relative_to(ROOT)),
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
    cases: list[dict[str, object]] = []

    def record_case(
        name: str,
        partition: str,
        inputs: dict[str, object],
        expected: object,
        actual: object,
        precondition: str,
    ) -> None:
        passed = actual == expected
        cases.append(
            {
                "name": name,
                "partition": partition,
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

    with helper.isolated_broken_sys_modules():
        try:
            helper._exec_module_from_path("broken_main", MAIN_PATH)
            cold_main_actual = "NO_EXCEPTION"
        except ImportError as exc:
            cold_main_actual = f"ImportError: {exc}".replace(
                str(ROOT), "<ROOT>"
            )
    record_case(
        "cold_main_import_circular_failure",
        "unsupported_cold_cycle",
        {"entry": "broken/main.py", "prebound_modules": False},
        (
            "ImportError: cannot import name 'Product' from partially "
            "initialized module 'shop.product' (most likely due to a "
            "circular import) (<ROOT>/python-circular-imports/broken/shop/"
            "product.py)"
        ),
        cold_main_actual,
        "python-circular-imports/broken/main.py#L11 (baseline #L1) & shop/order.py#L1",
    )

    with helper.isolated_broken_sys_modules():
        try:
            importlib.import_module("shop.order")
            cold_order_actual = "NO_EXCEPTION"
        except ImportError as exc:
            cold_order_actual = f"ImportError: {exc}".replace(
                str(ROOT), "<ROOT>"
            )
    record_case(
        "cold_order_first_circular_failure",
        "unsupported_cold_cycle",
        {"entry": "shop.order", "prebound_modules": False},
        (
            "ImportError: cannot import name 'Order' from partially "
            "initialized module 'shop.order' (most likely due to a "
            "circular import) (<ROOT>/python-circular-imports/broken/shop/"
            "order.py)"
        ),
        cold_order_actual,
        "python-circular-imports/broken/shop/order.py#L1 & shop/product.py#L1",
    )

    product_mod, order_mod = helper.load_resolved_shop_classes()
    stdout_buf = io.StringIO()
    with helper.isolated_broken_sys_modules():
        shop_pkg = types.ModuleType("shop")
        shop_pkg.__path__ = [str(BROKEN_DIR / "shop")]
        sys.modules["shop"] = shop_pkg
        sys.modules["shop.product"] = product_mod
        sys.modules["shop.order"] = order_mod
        with patch("sys.stdout", stdout_buf):
            helper._exec_module_from_path("broken_main", MAIN_PATH)
    record_case(
        "prebound_ordinary_main_execution",
        "valid_boundary_prebound",
        {
            "entry": "broken/main.py",
            "prebound_modules": True,
            "product": "Laptop",
            "price": 1000.0,
            "quantity": 1,
        },
        "1004.99",
        stdout_buf.getvalue().strip(),
        "python-circular-imports/broken/main.py#L13-L17 (baseline #L3-L7)",
    )

    zero_order = product_mod.Product("", 0.0).order(0)
    zero_before = zero_order.get_total()
    zero_order.add_shipping()
    zero_after = round(zero_order.get_total(), 2)
    record_case(
        "smallest_valid_zero_price_zero_quantity",
        "valid_boundary_domain_min",
        {"name": "", "price": 0.0, "quantity": 0},
        {"before_shipping": 0.0, "after_shipping": 4.99},
        {"before_shipping": zero_before, "after_shipping": zero_after},
        "python-circular-imports/broken/shop/order.py#L3,L15-L17",
    )

    interior_order = product_mod.Product("Laptop", 1000.0).order(2)
    interior_order.add_shipping()
    record_case(
        "valid_interior_quantity_two",
        "valid_interior",
        {"name": "Laptop", "price": 1000.0, "quantity": 2},
        2004.99,
        round(interior_order.get_total(), 2),
        "python-circular-imports/broken/shop/order.py#L3,L15-L17",
    )

    results = {
        "task": "R32-T042",
        "target": "python-circular-imports/broken/main.py",
        "native_test_command": (
            f"{pathlib.Path(sys.executable).name} -m unittest discover "
            "-s python-circular-imports/tests -p test_*.py -v"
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
            f"[PASS] {case['name']} ({case['partition']}): "
            f"expected={case['expected']!r} actual={case['actual']!r}"
        )
    print(
        f"All {len(cases)} boundary checks and {test_count} unit tests passed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_focused_checks())
