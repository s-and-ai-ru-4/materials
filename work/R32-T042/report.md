# R32-T042 Verification Evidence (`python-circular-imports/broken/main.py`)

## Source Analysis (Baseline)
- Target: `python-circular-imports/broken/main.py` (`from shop.product import Product` at baseline line 1, current line 11)
- Public inputs / contract:
  - Script entry point with no parameters; imports `Product` from `shop.product` and runs `Product("Laptop", 1000.0).order(1)` + `add_shipping()` + `print(order.get_total())`.
  - Documented intentional failure (`python-circular-imports/README.md#L18,L26`): cold import fails with `ImportError` due to the cycle `shop.product -> shop.order -> shop.product`.
- External dependencies: `shop.product`, `shop.order`, `sys.modules` import state, and `sys.stdout` (`print` on baseline line 7 / current line 17).
- Mutation behavior: `order.add_shipping()` appends `Product("Shipping", 4.99)` to `order.extras`; `Product` attributes (`name`, `price`) are not mutated.

## Boundary Partition Table
| Partition | Input / Condition | Source Contract | Expected Result |
| --- | --- | --- | --- |
| Unsupported / failing cycle (product first) | Cold `broken/main.py` import | `broken/main.py#L11`, `shop/order.py#L1` | `ImportError` on `shop.product` |
| Unsupported / failing cycle (order first) | Cold `shop.order` import | `shop/order.py#L1`, `shop/product.py#L1` | `ImportError` on `shop.order` |
| Valid boundary (pre-bound modules) | Pre-seeded `shop.product` & `shop.order` | `broken/main.py#L13-L17` | Prints `1004.99` |
| Valid domain minimum | `Product("", 0.0).order(0)` | `shop/order.py#L3,L15-L17` | `0.0` before / `4.99` after shipping |
| Valid interior | `Product("Laptop", 1000.0).order(2)` | `shop/order.py#L3,L15-L17` | `2004.99` after shipping |

## Baseline & Post-Edit Verification
- Wrote `python-circular-imports/tests/test_broken_main.py` before modifying `broken/main.py`.
- Baseline run: `Ran 5 tests in 0.003s` — `OK`.
- Updated `python-circular-imports/broken/main.py` with a concise boundary contract docstring (no behavioral changes or arbitrary rejection rules).
- Ran `python3 work/R32-T042/check.py`: 5 unit tests and 5 boundary checks passed; `ruff format --check` and `ruff check` passed.
