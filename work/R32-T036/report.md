# R32-T036 Verification Evidence (`python-311/count.py`)

## Source Analysis (Baseline)
- Target: `python-311/count.py:print_at(row, text)` (baseline line 10)
- Public inputs: `row` (integer row offset), `text` (any `str`-convertible value)
- Return value & side effects: returns `None`; writes `Cursor.POS(1, 1 + row) + str(text)` via `print()`, then calls `time.sleep(0.03)`
- Precondition source lines:
  - `python-311/count.py#L7`: `colorama.init()` runs at import time
  - `python-311/count.py#L10-L13` (extracted from baseline `#L11`): `_format_line_at(row, text)` maps `row` to 1-based terminal line `terminal_row = 1 + row` and formats `Cursor.POS(1, terminal_row) + str(text)`
  - `python-311/count.py#L16-L19` (baseline `#L10-L12`): `print_at(row, text)` prints the formatted string and calls `time.sleep(0.03)`
- External dependencies mocked in checks: `colorama.init`, `builtins.print`, `time.sleep`

## Baseline Run
- Wrote `python-311/tests/test_count.py` before editing `python-311/count.py`.
- Baseline command: `.venv/bin/python -m unittest discover -s python-311/tests -p "test_*.py" -v`
- Result: `Ran 4 tests in 0.001s` — `OK`.

## Refactoring & Post-Edit Check
- Extracted `_format_line_at(row, text)` from `print_at(row, text)` in `python-311/count.py` so the 1-based `terminal_row = 1 + row` cursor-position calculation is named and separated from terminal I/O and throttling.
- Command: `.venv/bin/python work/R32-T036/check.py`
- Result: `4` unit tests passed, `3` direct checks passed, `ruff format --check` and `ruff check` passed (`ruff 0.14.1`).
- Negative check on broken copy (`terminal_row = row`): exited with code `1` (`FAILED (failures=4)`).
- Full expected/actual table and tool versions saved in `work/R32-T036/results.json`.
