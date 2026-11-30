# R32-T044 Verification Evidence (`python315-sampling-profiler/make_assets.py`)

## Source Analysis (Baseline)
- Target: `python315-sampling-profiler/make_assets.py:main` (line 31)
- Public inputs / module configuration: zero-argument `main()` reading `ASSETS_DIR`, `SEGMENTS`, `RING_POINTS`, `TUBE_RADIUS`, `WALLPAPER_SIZE`, `WALLPAPERS`.
- External dependencies: filesystem directory creation and file writes (`ASSETS_DIR.mkdir`, `Path.open`) and stdout (`print`), all mocked in tests.
- Mutation behavior: does not mutate `WALLPAPERS`; writes fresh deterministic `.mdl` and `.ppm` assets.
- Domain preconditions:
  - `WALLPAPER_SIZE >= 2` (`make_assets.py#L75`, baseline `#L61`: `y / (size - 1)` raises `ZeroDivisionError` at `size = 1`).
  - `SEGMENTS >= 3` (`make_assets.py#L93-L96`, baseline `#L79-L82`: central-difference tangents).
  - RGB channel ints in `0..255` (`make_assets.py#L83`, baseline `#L69`: `bytearray.extend`).

## Baseline & Property Verification
- Wrote `python315-sampling-profiler/tests/test_make_assets.py` (smallest valid case, ordinary default case, 100 seeded cases with `random.Random(42)`) before modifying `make_assets.py`.
- Baseline run: `Ran 3 tests in 1.121s` — `OK`.
- Added invariant docstring next to `main()` and added smallest-failing boundary test (`WALLPAPER_SIZE = 1`).
- Ran `python3 work/R32-T044/check.py` (Python 3.14.10 and verified compatibility under Python 3.15.2): all 4 unit tests, 100 seeded property cases, Ruff checks, and broken-invariant temporary copy check (non-zero exit code `1`) passed.
