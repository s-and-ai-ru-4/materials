# R32-T045 Verification Evidence (`consuming-apis-python/github.py`)

## Source Analysis (Baseline)
- Target: `consuming-apis-python/github.py:create_oauth_link` (line 18)
- Observable external dependencies:
  - `requests.get` HTTP network call (`github.py#L1,L41-L42`, baseline `#L1,L30`)
  - Module globals `CLIENT_ID` (`#L8`) and `REDIRECT_URI` (`#L13`)
  - Top-level interactive CLI execution (`#L86-L97` baseline) calling `create_oauth_link()`, `print()`, `input()`, `exchange_code_for_access_token()`, `print_user_info()` at import time.

## Baseline Mismatch & Minimal Dependency Seam
- Wrote `consuming-apis-python/tests/test_github.py` before modifying `github.py`.
- Baseline run against untouched `github.py` failed (`FAILED (failures=1, errors=3)`): importing `github.py` immediately executed line 87 `print(...)` and line 90 `input("GitHub code: ")` (`EOFError` with closed stdin, or blocking stdin otherwise).
- Added the smallest dependency seam in `consuming-apis-python/github.py`:
  1. Optional default parameters on `create_oauth_link(client_id=None, redirect_uri=None, scope="user", response_type="code", http_get=None)` preserving existing zero-arg callers.
  2. Guarded top-level interactive script under `def main():` + `if __name__ == "__main__": main()`.

## Post-Edit Check & Isolation Results
- Command: `python3 work/R32-T045/check.py` (with offline `requests` & `input` mocks)
- Result: 5 unit tests passed, 4 repeatability/isolation checks passed (fresh run 1, fresh run 2, ordinary run, fresh run after ordinary run), `ruff format --check` and `ruff check` passed.
