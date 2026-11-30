"""Boundary regression tests for python-circular-imports/broken/main.py."""

import contextlib
import importlib.util
import io
import pathlib
import sys
import types
import unittest
from unittest.mock import patch

BROKEN_DIR = pathlib.Path(__file__).resolve().parents[1] / "broken"
MAIN_PATH = BROKEN_DIR / "main.py"
PRODUCT_PATH = BROKEN_DIR / "shop" / "product.py"
ORDER_PATH = BROKEN_DIR / "shop" / "order.py"

PRECONDITIONS = (
    "python-circular-imports/broken/main.py#L11 (baseline #L1): from shop.product import Product triggers circular cycle",
    "python-circular-imports/broken/shop/product.py#L1: from shop.order import Order completes cycle",
    "python-circular-imports/broken/shop/order.py#L1: from shop.product import Product fails while shop.product is partially initialized",
    "python-circular-imports/broken/main.py#L13-L17 (baseline #L3-L7): ordinary domain call Product('Laptop', 1000.0).order(1) + add_shipping() -> 1004.99",
    "python-circular-imports/broken/shop/order.py#L3,L13,L15-L17: SHIPPING_FEE = 4.99, get_total() = price * quantity + sum(extras)",
)


def _exec_module_from_path(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@contextlib.contextmanager
def isolated_broken_sys_modules():
    """Provide an isolated sys.path and clean shop.* module namespace."""
    saved_modules = {
        key: sys.modules.pop(key)
        for key in list(sys.modules)
        if key == "shop" or key.startswith("shop.") or key == "broken_main"
    }
    sys.path.insert(0, str(BROKEN_DIR))
    try:
        yield
    finally:
        if sys.path and sys.path[0] == str(BROKEN_DIR):
            sys.path.pop(0)
        for key in list(sys.modules):
            if (
                key == "shop"
                or key.startswith("shop.")
                or key == "broken_main"
            ):
                sys.modules.pop(key, None)
        sys.modules.update(saved_modules)


def load_resolved_shop_classes():
    """Load real Product and Order classes by pre-binding cyclic references."""
    with isolated_broken_sys_modules():
        shop_pkg = types.ModuleType("shop")
        shop_pkg.__path__ = [str(BROKEN_DIR / "shop")]
        sys.modules["shop"] = shop_pkg

        # Pre-seed placeholder shop.order so shop.product imports cleanly.
        placeholder_order = types.ModuleType("shop.order")
        placeholder_order.Order = object
        sys.modules["shop.order"] = placeholder_order
        product_mod = _exec_module_from_path("shop.product", PRODUCT_PATH)

        # Now import real shop.order while shop.product.Product is bound.
        order_mod = _exec_module_from_path("shop.order", ORDER_PATH)
        product_mod.Order = order_mod.Order
        return product_mod, order_mod


class TestBrokenMainBoundaries(unittest.TestCase):
    """Boundary tests covering circular import failure vs pre-bound domain."""

    def test_cold_main_import_raises_circular_import_error(self):
        # Unsupported/failing boundary: broken/main.py#L1 with clean sys.modules
        with isolated_broken_sys_modules():
            with self.assertRaises(ImportError) as ctx:
                _exec_module_from_path("broken_main", MAIN_PATH)
        self.assertIn(
            "partially initialized module 'shop.product'", str(ctx.exception)
        )

    def test_cold_order_first_import_also_raises_circular_import_error(self):
        # Failing boundary from the opposite import entry (shop.order#L1)
        with isolated_broken_sys_modules():
            with self.assertRaises(ImportError) as ctx:
                importlib.import_module("shop.order")
        self.assertIn(
            "partially initialized module 'shop.order'", str(ctx.exception)
        )

    def test_prebound_main_execution_prints_expected_total_with_mocked_io(
        self,
    ):
        # Valid side of circular boundary: shop.product pre-bound in sys.modules
        product_mod, order_mod = load_resolved_shop_classes()
        stdout_buf = io.StringIO()
        with isolated_broken_sys_modules():
            shop_pkg = types.ModuleType("shop")
            shop_pkg.__path__ = [str(BROKEN_DIR / "shop")]
            sys.modules["shop"] = shop_pkg
            sys.modules["shop.product"] = product_mod
            sys.modules["shop.order"] = order_mod
            with patch("sys.stdout", stdout_buf):
                main_mod = _exec_module_from_path("broken_main", MAIN_PATH)
        self.assertEqual(stdout_buf.getvalue().strip(), "1004.99")
        self.assertEqual(main_mod.laptop.name, "Laptop")
        self.assertEqual(main_mod.laptop.price, 1000.0)
        self.assertAlmostEqual(main_mod.order.get_total(), 1004.99)

    def test_smallest_valid_product_and_order_boundaries(self):
        # Smallest valid boundary: empty name, price=0.0, quantity=0 and quantity=1
        product_mod, _ = load_resolved_shop_classes()
        zero_item = product_mod.Product("", 0.0)
        zero_qty_order = zero_item.order(0)
        self.assertEqual(zero_qty_order.get_total(), 0.0)
        zero_qty_order.add_shipping()
        self.assertAlmostEqual(zero_qty_order.get_total(), 4.99)

        unit_order = product_mod.Product("A", 0.0).order(1)
        self.assertEqual(unit_order.get_total(), 0.0)
        unit_order.add_shipping()
        self.assertAlmostEqual(unit_order.get_total(), 4.99)

    def test_ordinary_order_and_mutation_behavior(self):
        # Ordinary inputs from broken/main.py#L3-L7 and quantity=2 interior case
        product_mod, _ = load_resolved_shop_classes()
        laptop = product_mod.Product("Laptop", 1000.0)
        order_one = laptop.order(1)
        self.assertEqual(order_one.extras, [])
        self.assertAlmostEqual(order_one.get_total(), 1000.0)

        order_one.add_shipping()
        self.assertEqual(len(order_one.extras), 1)
        self.assertEqual(order_one.extras[0].name, "Shipping")
        self.assertAlmostEqual(order_one.extras[0].price, 4.99)
        self.assertAlmostEqual(order_one.get_total(), 1004.99)
        self.assertEqual((laptop.name, laptop.price), ("Laptop", 1000.0))

        order_two = laptop.order(2)
        order_two.add_shipping()
        self.assertAlmostEqual(order_two.get_total(), 2004.99)
        self.assertTrue(laptop.is_in_order(order_two))
        self.assertFalse(
            product_mod.Product("Mouse", 25.0).is_in_order(order_two)
        )


if __name__ == "__main__":
    unittest.main()
