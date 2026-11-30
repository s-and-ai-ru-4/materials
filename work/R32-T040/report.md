# R32-T040 Verification Evidence (`python-rounding/rounding.py`)

## Source Analysis (Baseline)
- Target: `python-rounding/rounding.py:truncate(n, decimals=0)` (line 4)
- Public inputs: `n` (numeric value), `decimals` (integer, default `0`)
- Return value & side effects: returns `float` (`int(n * 10**decimals) / 10**decimals`) without mutating inputs.
- Protected condition: `int(n * multiplier)` (`#L12`, baseline `#L6`) truncates toward zero rather than flooring toward $-\infty$. Changing `int(...)` to `math.floor(...)` produces identical outputs for non-negative inputs (`0`, `12.345`) but diverges on negative values (`truncate(-1.9, 0)` is `-1.0` vs `-2.0`).

## Baseline Run
- Wrote `python-rounding/tests/test_rounding.py` before editing `rounding.py`.
- Baseline command: `.venv/bin/python -m unittest discover -s python-rounding/tests -p "test_*.py" -v`
- Result: `Ran 5 tests in 0.000s` — `OK`.

## Post-Edit Check & Mutation Verification
- Documented the protected toward-zero truncation condition in `truncate` (`python-rounding/rounding.py#L4-L12`), keeping no mutant or test-only branch in source.
- Command: `.venv/bin/python work/R32-T040/check.py`
- Result: `5` unit tests passed, `4` direct checks passed, `ruff format --check` and `ruff check` passed (`ruff 0.14.1`), and the temporary `math.floor` mutant copy failed `TestTruncate.test_negative_number_truncates_toward_zero` with exit code `1`.
- Full expected/actual table, mutant proof, and tool versions saved in `work/R32-T040/results.json`.
