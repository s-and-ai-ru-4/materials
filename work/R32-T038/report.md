# R32-T038 Verification Evidence (`python-mixins-course/sequence.py`)

## Source Analysis (Baseline)
- Target: `python-mixins-course/sequence.py:Sequence` (line 4)
- Failure/rejection branch: `Sequence(ABC)` (`#L4`) marks `__getitem__` (`#L13-L15`, baseline `#L5-L7`) and `__len__` (`#L17-L19`, baseline `#L9-L11`) with `@abstractmethod`. Instantiating `Sequence()` or any subclass omitting either method raises `TypeError` before `__init__` runs.
- External dependencies: none (`abc.ABC` and `abc.abstractmethod` from stdlib).

## Baseline Run
- Wrote `python-mixins-course/tests/test_sequence.py` before editing `sequence.py`.
- Baseline command: `.venv/bin/python -m unittest discover -s python-mixins-course/tests -p "test_*.py" -v`
- Result: `Ran 3 tests in 0.000s` — `OK`.

## Post-Edit Check & Failure Propagation
- Added a concise docstring on `Sequence` explaining the `TypeError` rejection path for incomplete implementations while keeping the interface and contract unchanged.
- Command: `.venv/bin/python work/R32-T038/check.py`
- Result: `3` unit tests passed, `3` direct checks passed (including caller-state preservation and valid concrete subclass calls after failure), `ruff format --check` and `ruff check` passed (`ruff 0.14.1`).
- Negative check removing `@abstractmethod` on `__len__` exited with code `1` (`FAILED (failures=2)`).
- Full expected/actual table and tool versions saved in `work/R32-T038/results.json`.
