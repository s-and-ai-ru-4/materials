# R32-T037 Verification Evidence (`asterioids-pygame-project/source_code_final/space_rocks/game.py`)

## Source Analysis (Baseline)
- Target: `asterioids-pygame-project/source_code_final/space_rocks/game.py:SpaceRocks` (baseline line 6)
- Source fixture/data anchors: `self.asteroids = []` (baseline `#L16`, current `#L53`), `self.bullets = []` (baseline `#L17`, current `#L54`)
- Decisive state transition: `_process_game_logic()` moves entities, clears `spaceship` with `message = "You lost!"` on asteroid-ship impact, removes colliding bullet/asteroid pairs and calls `asteroid.split()`, and transitions `message` to `"You won!"` once `self.asteroids` is empty and `self.spaceship` is alive (`#L124-L125`, baseline `#L81-L82`).
- External dependencies mocked in tests: `pygame`, `models`, `utils` (`FakePoint`, `FakeRect`, `FakeEntity`, `MagicMock`)

## Baseline Run
- Wrote `asterioids-pygame-project/source_code_final/tests/test_game.py` before editing `game.py`.
- Baseline command: `.venv/bin/python -m unittest discover -s asterioids-pygame-project/source_code_final/tests -p "test_*.py" -v`
- Result: `Ran 4 tests in 0.003s` — `OK`.

## Documentation & Post-Edit Check
- Added an executable doctest worked example and state-transition summary to `SpaceRocks` in `asterioids-pygame-project/source_code_final/space_rocks/game.py` plus a `doctest` regression test in `test_game.py`.
- Command: `.venv/bin/python work/R32-T037/check.py`
- Result: `5` unit tests passed (including the executable docstring example), `3` direct checks passed, `ruff format --check` and `ruff check` passed (`ruff 0.14.1`).
- Negative check verified non-zero exit when the win transition is broken.
- Full expected/actual table and tool versions saved in `work/R32-T037/results.json`.
