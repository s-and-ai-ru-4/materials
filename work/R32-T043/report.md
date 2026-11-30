# R32-T043 Verification Evidence (`python-formatted-output/format.py`)

## Source Analysis (Baseline)
- Target: `python-formatted-output/format.py` (110 `print(...)` formatting statements across lines 1–145 baseline / 13–157 current).
- External dependencies: `sys.stdout` via `print(...)` (mocked during all tests via `io.StringIO`).
- Mutation behavior: module defines `infinite`, `not_a_number`, `value = 16`, `width = 10`, `precision = 2`; formatting expressions are pure and do not mutate inputs across repeated isolated runs.

## Baseline & Reference Comparison
- Wrote `python-formatted-output/tests/test_format.py` with an explicit 110-line expected table and 26 independent small-domain oracle comparisons before editing `format.py`.
- Initial baseline run exposed a test-index off-by-one in the f-string vs `.format()` pair helper (`lines[86]` vs `lines[87]`), while all 110 lines matched `EXPECTED_FORMAT_LINES` (including Python 3.14 `.8_f` -> `"1.234_567_89"`). Fixed the test index and re-ran baseline: `Ran 4 tests in 0.001s` — `OK`.
- Added representative result explanation docstring to `python-formatted-output/format.py` without changing runtime behavior.
- Ran `python3 work/R32-T043/check.py`: 110 formatted lines, 26 oracle cases, 4 unit tests, `ruff format --check`, and `ruff check` all passed.
