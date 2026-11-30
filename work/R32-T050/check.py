#!/usr/bin/env python3
"""Focused runner for task R32-T050 checks (mutation-resistant tests for examples.py).

Preconditions established by source lines in
``python-get-all-files-in-directory/examples.py``:
- Line 7: ``desktop = pathlib.Path("Desktop")`` defines the root Path.
- Line 64: ``SKIP_DIRS = ["temp", "temporary_files", "logs"]`` defines excluded dir names.
- Line 65: ``large_dir = pathlib.Path("large_dir")`` defines the recursive scan root.
- Lines 72, 80, 88: ``set(item.parts).isdisjoint(SKIP_DIRS)`` excludes any path
  whose components intersect ``SKIP_DIRS``, including nested descendants.
"""

import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
WORK_DIR = SCRIPT_PATH.parent
REPO_DIR = WORK_DIR.parent.parent
PROJECT_DIR = REPO_DIR / "python-get-all-files-in-directory"
EXAMPLES_PATH = PROJECT_DIR / "examples.py"
TEST_FILE = PROJECT_DIR / "tests" / "test_examples.py"


def get_tool_versions():
    """Collect tool versions for recording."""
    versions = {
        "python": sys.version,
        "python_version_tuple": list(sys.version_info),
        "platform": platform.platform(),
    }
    for name, cmd in [
        ("pytest", [sys.executable, "-m", "pytest", "--version"]),
        ("git", ["git", "--version"]),
    ]:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        versions[name] = proc.stdout.strip() or proc.stderr.strip()
    return versions


def run_pytest(
    examples_override: Path | None = None, node_filter: str | None = None
):
    """Run pytest against ``examples.py`` (or a temporary mutant copy)."""
    cmd = [sys.executable, "-m", "pytest", str(TEST_FILE), "-v"]
    if node_filter:
        cmd.extend(["-k", node_filter])
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT_DIR)
    if examples_override is not None:
        env["EXAMPLES_UNDER_TEST"] = str(examples_override)
    else:
        env.pop("EXAMPLES_UNDER_TEST", None)

    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(REPO_DIR),
        env=env,
    )


def parse_passed_count(stdout: str) -> int:
    count = 0
    for line in stdout.splitlines():
        if "passed" in line:
            parts = line.strip().split()
            for idx, token in enumerate(parts):
                if token == "passed" and idx > 0 and parts[idx - 1].isdigit():
                    count = int(parts[idx - 1])
                    break
    return count or stdout.count(" PASSED")


def verify_mutant_killed():
    """Mutate one line in a temporary copy and assert the regression catches it."""
    original_src = EXAMPLES_PATH.read_text(encoding="utf-8")
    target_line = "if set(item.parts).isdisjoint(SKIP_DIRS)"
    mutant_line = "if item.name not in SKIP_DIRS"
    assert target_line in original_src, (
        "Expected guarded condition missing in examples.py"
    )

    # Mutate the comprehension condition (one-line mistake)
    mutant_src = original_src.replace(target_line, mutant_line, 1)
    assert mutant_src != original_src

    with tempfile.TemporaryDirectory() as tmpdir:
        mutant_path = Path(tmpdir) / "examples_mutant.py"
        mutant_path.write_text(mutant_src, encoding="utf-8")

        orig_proc = run_pytest(
            node_filter="test_skip_dirs_excludes_nested_descendants"
        )
        mut_proc = run_pytest(
            examples_override=mutant_path,
            node_filter="test_skip_dirs_excludes_nested_descendants",
        )

    return {
        "mutant_description": "Replace first `set(item.parts).isdisjoint(SKIP_DIRS)` with `item.name not in SKIP_DIRS` in temporary copy.",
        "original_returncode": orig_proc.returncode,
        "mutant_returncode": mut_proc.returncode,
        "killed": orig_proc.returncode == 0 and mut_proc.returncode != 0,
        "mutant_failure_excerpt": "\n".join(
            mut_proc.stdout.splitlines()[-12:]
        ),
    }


def main():
    print(f"Running focused check for R32-T050 in {WORK_DIR}...")

    tool_versions = get_tool_versions()
    (WORK_DIR / "tool_versions.json").write_text(
        json.dumps(tool_versions, indent=2) + "\n", encoding="utf-8"
    )
    (WORK_DIR / "tool_versions.txt").write_text(
        "".join(f"{k}: {v}\n" for k, v in tool_versions.items()),
        encoding="utf-8",
    )

    fixture_specs = [
        {
            "name": "smallest_valid_empty_directories",
            "literal_input": {
                "desktop_all": [],
                "large_all": [],
                "SKIP_DIRS": ["temp", "temporary_files", "logs"],
            },
            "preconditions": [
                {
                    "source_line": 7,
                    "code": 'desktop = pathlib.Path("Desktop")',
                    "precondition": "Empty Desktop iterdir/glob yields [].",
                },
                {
                    "source_line": 64,
                    "code": 'SKIP_DIRS = ["temp", "temporary_files", "logs"]',
                    "precondition": "Anchor constant preserved unchanged.",
                },
                {
                    "source_line": 65,
                    "code": 'large_dir = pathlib.Path("large_dir")',
                    "precondition": "Empty large_dir rglob yields [].",
                },
            ],
            "expected_output": {
                "pp_call_count": 15,
                "comprehension_kept": [],
                "filter_kept": [],
            },
        },
        {
            "name": "ordinary_tree_and_nested_skip_dirs",
            "literal_input": {
                "large_all": [
                    "large_dir/keep.txt",
                    "large_dir/temp",
                    "large_dir/temp/secret.txt",
                    "large_dir/logs/app.log",
                    "large_dir/temporary_files/draft.md",
                ]
            },
            "preconditions": [
                {
                    "source_line": 72,
                    "code": "if set(item.parts).isdisjoint(SKIP_DIRS):",
                    "precondition": "Loop filter excludes nested paths under temp/logs/temporary_files.",
                },
                {
                    "source_line": 80,
                    "code": "if set(item.parts).isdisjoint(SKIP_DIRS)",
                    "precondition": "Comprehension filter excludes nested paths under SKIP_DIRS.",
                },
                {
                    "source_line": 88,
                    "code": "lambda item: set(item.parts).isdisjoint(SKIP_DIRS)",
                    "precondition": "filter() excludes nested paths under SKIP_DIRS.",
                },
            ],
            "expected_output": {
                "kept": ["large_dir/keep.txt"],
                "mutant_killed": True,
            },
        },
    ]

    (WORK_DIR / "inputs.json").write_text(
        json.dumps(fixture_specs, indent=2) + "\n", encoding="utf-8"
    )

    native_proc = run_pytest()
    if native_proc.returncode != 0:
        print("Native test runner failed:")
        print(native_proc.stdout)
        print(native_proc.stderr)
        sys.exit(native_proc.returncode)

    test_count = parse_passed_count(native_proc.stdout)
    if test_count <= 0:
        print(f"Error: Nonzero test count expected, got {test_count}")
        sys.exit(1)

    actual_command = (
        f"PYTHONPATH={PROJECT_DIR} {sys.executable} -m pytest {TEST_FILE} -v"
    )
    print(
        f"Native check passed: command={actual_command!r}, count={test_count}"
    )

    mutant_info = verify_mutant_killed()
    clean_source_ok = (
        "item.name not in SKIP_DIRS"
        not in EXAMPLES_PATH.read_text(encoding="utf-8")
    )

    all_passed = mutant_info["killed"] and clean_source_ok
    summary = {
        "all_passed": all_passed,
        "clean_source_has_no_mutant": clean_source_ok,
        "native_tests": {
            "actual_command": actual_command,
            "test_count": test_count,
        },
        "mutation_check": mutant_info,
    }
    (WORK_DIR / "results.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )

    if not all_passed:
        print("Assertion failure: mutant was not killed or source is dirty!")
        sys.exit(1)

    print(
        f"All R32-T050 checks passed (native={test_count}, "
        f"mutant killed with rc={mutant_info['mutant_returncode']})."
    )


if __name__ == "__main__":
    main()
