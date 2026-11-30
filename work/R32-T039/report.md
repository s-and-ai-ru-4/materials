# R32-T039 Verification Evidence (`python-list-comprehension/map.py`)

## Source Analysis (Baseline)
- Target: `python-list-comprehension/map.py:get_price_with_tax(price)` (baseline line 5)
- Source fixture anchor: `prices = [1.09, 23.56, 57.84, 4.56, 6.78]` (`#L1`), `TAX_RATE = 0.08` (`#L2`)
- Behavior: returns `price * (1 + TAX_RATE)` without mutating inputs; module-level `print(list(final_prices))` (`#L13`, baseline `#L10`) mocked during test import.
- Complexity statement:
  - Per call `get_price_with_tax(price)`: worst-case `O(1)` time and `O(1)` auxiliary space (1 addition + 1 multiplication).
  - Mapping across `n = len(batch)` prices via `list(map(get_price_with_tax, batch))`: worst-case `O(n)` time and `O(n)` output space.

## Baseline Run
- Wrote `python-list-comprehension/tests/test_map.py` before editing `map.py`.
- Baseline command: `.venv/bin/python -m unittest discover -s python-list-comprehension/tests -p "test_*.py" -v`
- Result: `Ran 4 tests in 0.000s` — `OK`.

## Scaling Experiment & Post-Edit Check
- Added complexity comment to `get_price_with_tax` in `python-list-comprehension/map.py`.
- Experiment design: seed `2601010232`, fresh inputs generated outside timed interval for `n in {1000, 10000, 50000}`, `5` repetitions per size, correctness asserted outside timed interval, no wall-clock pass/fail threshold.
- Command: `.venv/bin/python work/R32-T039/check.py`
- Result: `4` unit tests passed, `3` direct cases passed, `3` scaling sizes passed correctness checks, `ruff format --check` and `ruff check` passed (`ruff 0.14.1`).
- Negative check (`1 - TAX_RATE`) exited with code `1` (`FAILED (failures=3)`).
- Full timings (median and range), expected/actual table, and tool versions saved in `work/R32-T039/results.json`.
