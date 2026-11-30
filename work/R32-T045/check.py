"""Focused deterministic verification runner for R32-T045."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK_DIR = pathlib.Path(__file__).resolve().parent
GITHUB_PATH = ROOT / "consuming-apis-python" / "github.py"
TEST_DIR = ROOT / "consuming-apis-python" / "tests"
TEST_FILE = TEST_DIR / "test_github.py"

PRECONDITIONS = [
    {
        "line": "consuming-apis-python/github.py#L1",
        "rule": "import requests provides external HTTP transport",
    },
    {
        "line": "consuming-apis-python/github.py#L8,L13",
        "rule": "CLIENT_ID and REDIRECT_URI serve as defaults for zero-arg callers",
    },
    {
        "line": "consuming-apis-python/github.py#L18-L48 (baseline #L18-L36)",
        "rule": "create_oauth_link builds params and delegates GET to http_get or requests.get",
    },
    {
        "line": "consuming-apis-python/github.py#L30-L35 (baseline #L19-L24)",
        "rule": "Source anchor params = {client_id, redirect_uri, scope: 'user', response_type: 'code'}",
    },
    {
        "line": "consuming-apis-python/github.py#L63 (baseline #L51)",
        "rule": "Source anchor headers = {'Accept': 'application/json'} in exchange_code_for_access_token",
    },
    {
        "line": "consuming-apis-python/github.py#L96-L114 (baseline #L86-L97)",
        "rule": "Interactive CLI flow runs only inside main() under __main__",
    },
]


def load_test_helper():
    spec = importlib.util.spec_from_file_location("test_github", TEST_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def resolve_ruff_command() -> list[str] | None:
    venv_python = ROOT / ".venv" / "bin" / "python"
    for candidate in (sys.executable, str(venv_python)):
        if not pathlib.Path(candidate).exists():
            continue
        probe = subprocess.run(
            [candidate, "-m", "ruff", "--version"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if probe.returncode == 0:
            return [candidate, "-m", "ruff"]
    return None


def run_focused_checks() -> int:
    unittest_cmd = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        str(TEST_DIR),
        "-p",
        "test_*.py",
        "-v",
    ]
    unittest_proc = subprocess.run(
        unittest_cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if unittest_proc.stdout:
        print(unittest_proc.stdout, end="")
    if unittest_proc.stderr:
        print(unittest_proc.stderr, file=sys.stderr, end="")
    if unittest_proc.returncode != 0:
        return unittest_proc.returncode

    combined_output = f"{unittest_proc.stdout}\n{unittest_proc.stderr}"
    match = re.search(r"Ran (\d+) tests?", combined_output)
    test_count = int(match.group(1)) if match else 0
    if test_count <= 0:
        print("Expected nonzero unittest count, got 0", file=sys.stderr)
        return 1

    ruff_cmd = resolve_ruff_command()
    ruff_version = "unavailable"
    lint_results: list[dict[str, object]] = []
    if ruff_cmd is not None:
        version_proc = subprocess.run(
            [*ruff_cmd, "--version"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        ruff_version = version_proc.stdout.strip()
        scoped_paths = [
            str(GITHUB_PATH.relative_to(ROOT)),
            str(TEST_FILE.relative_to(ROOT)),
            str(pathlib.Path(__file__).resolve().relative_to(ROOT)),
        ]
        for args in (["format", "--check"], ["check"]):
            cmd = [*ruff_cmd, *args, *scoped_paths]
            proc = subprocess.run(
                cmd, cwd=ROOT, capture_output=True, text=True
            )
            lint_results.append(
                {
                    "command": " ".join(cmd),
                    "returncode": proc.returncode,
                    "stdout": proc.stdout.strip(),
                    "stderr": proc.stderr.strip(),
                }
            )
            if proc.returncode != 0:
                print(proc.stdout, proc.stderr, file=sys.stderr)
                return proc.returncode

    helper = load_test_helper()
    cases: list[dict[str, object]] = []

    def record_case(
        name: str,
        inputs: dict[str, object],
        expected: object,
        actual: object,
        precondition: str,
    ) -> None:
        passed = actual == expected
        cases.append(
            {
                "name": name,
                "inputs": inputs,
                "expected": expected,
                "actual": actual,
                "precondition": precondition,
                "passed": passed,
            }
        )
        if not passed:
            raise AssertionError(
                f"{name} failed: expected {expected!r}, got {actual!r}"
            )

    expected_smallest = (
        "https://github.com/login/oauth/authorize?"
        "client_id=a&redirect_uri=https%3A%2F%2Fa"
        "&scope=user&response_type=code"
    )
    expected_ordinary = (
        "https://github.com/login/oauth/authorize?"
        "client_id=demo-client-123"
        "&redirect_uri=https%3A%2F%2Fexample.com%2Fcallback"
        "&scope=user&response_type=code"
    )

    with helper.load_github_isolated() as mod1:
        calls1 = []
        actual_smallest_1 = mod1.create_oauth_link(
            client_id="a",
            redirect_uri="https://a",
            http_get=helper.make_fake_http_get(calls1),
        )
    record_case(
        "smallest_valid_isolated_run_1",
        {"client_id": "a", "redirect_uri": "https://a"},
        expected_smallest,
        actual_smallest_1,
        "consuming-apis-python/github.py#L18-L48",
    )

    with helper.load_github_isolated() as mod2:
        actual_smallest_2 = mod2.create_oauth_link(
            client_id="a",
            redirect_uri="https://a",
            http_get=helper.make_fake_http_get([]),
        )
        actual_ordinary = mod2.create_oauth_link(
            client_id="demo-client-123",
            redirect_uri="https://example.com/callback",
            http_get=helper.make_fake_http_get([]),
        )
        actual_smallest_after_ordinary = mod2.create_oauth_link(
            client_id="a",
            redirect_uri="https://a",
            http_get=helper.make_fake_http_get([]),
        )
    record_case(
        "smallest_valid_isolated_run_2",
        {"client_id": "a", "redirect_uri": "https://a"},
        expected_smallest,
        actual_smallest_2,
        "consuming-apis-python/github.py#L18-L48",
    )
    record_case(
        "ordinary_input",
        {
            "client_id": "demo-client-123",
            "redirect_uri": "https://example.com/callback",
        },
        expected_ordinary,
        actual_ordinary,
        "consuming-apis-python/github.py#L30-L35",
    )
    record_case(
        "smallest_after_ordinary_input_isolation",
        {"client_id": "a", "redirect_uri": "https://a"},
        expected_smallest,
        actual_smallest_after_ordinary,
        "consuming-apis-python/github.py#L18-L48",
    )

    results = {
        "task": "R32-T045",
        "target": "consuming-apis-python/github.py:create_oauth_link",
        "native_test_command": (
            f"{pathlib.Path(sys.executable).name} -m unittest discover "
            "-s consuming-apis-python/tests -p test_*.py -v"
        ),
        "nonzero_test_count": test_count,
        "observable_dependencies": [
            "CLIENT_ID module global (default if client_id is None)",
            "REDIRECT_URI module global (default if redirect_uri is None)",
            "requests.get network call (default if http_get is None)",
            "__main__ guard isolating top-level CLI input()/print()/network flow",
        ],
        "tool_versions": {
            "python": sys.version.split()[0],
            "ruff": ruff_version,
        },
        "preconditions": PRECONDITIONS,
        "lint_checks": lint_results,
        "cases": cases,
    }
    (WORK_DIR / "results.json").write_text(
        json.dumps(results, indent=2) + "\n",
        encoding="utf-8",
    )

    for case in cases:
        print(
            f"[PASS] {case['name']}: expected={case['expected']!r} "
            f"actual={case['actual']!r}"
        )
    print(
        f"All {len(cases)} deterministic checks and {test_count} unit tests passed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_focused_checks())
