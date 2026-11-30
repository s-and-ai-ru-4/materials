# R32-T041 Verification Evidence (`python-list/chunks.py`)

## Source Analysis (Baseline)
- Target: `python-list/chunks.py:split_list(list_object, chunk_size)` (line 1)
- Public inputs: `list_object` (sliceable sequence with `__len__`), `chunk_size` (non-zero integer step for `range`)
- Source fixture/data anchor: `chunks = []` (baseline line 2, current line 13)
- Precondition source lines:
  - `python-list/chunks.py#L1`: signature `split_list(list_object, chunk_size)`
  - `python-list/chunks.py#L13` (baseline `#L2`): `chunks = []` allocates a fresh output list per call
  - `python-list/chunks.py#L14` (baseline `#L3`): `range(0, len(list_object), chunk_size)` requires `__len__`, integer `chunk_size`, and `chunk_size != 0`
  - `python-list/chunks.py#L16` (baseline `#L5`): `list_object[start:stop]` requires sliceable sequence input
  - `python-list/chunks.py#L17` (baseline `#L6`): returns accumulated `chunks` list without mutating `list_object`
- External dependencies: none (pure Python built-ins only)

## Baseline Run
- Wrote `python-list/tests/test_chunks.py` before editing `python-list/chunks.py`.
- Baseline command: `.venv/bin/python -m unittest discover -s python-list/tests -p "test_*.py" -v`
- Result: `Ran 10 tests in 0.000s` — `OK` (0 mismatches).

## Post-Edit Check & Failure Propagation
- Added concise input/output contract docstring to `split_list` in `python-list/chunks.py`.
- Command: `python3 work/R32-T041/check.py` (with `.venv` Python 3.14.10 / ruff 0.14.1)
- Result: `10` unit tests passed, `7` direct cases passed, `ruff format --check` and `ruff check` passed.
- Negative check on temporary broken copy (`return []`): exited with code `1` (`FAILED (failures=8)`).
- Full expected/actual table and tool versions saved in `work/R32-T041/results.json`.
