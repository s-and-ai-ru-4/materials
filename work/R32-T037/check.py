"""Focused verification runner for R32-T037 (SpaceRocks in game.py)."""

from __future__ import annotations

import doctest
import importlib.util
import io
import json
import pathlib
import re
import subprocess
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK_DIR = pathlib.Path(__file__).resolve().parent
PROJECT_DIR = ROOT / "asterioids-pygame-project" / "source_code_final"
GAME_PATH = PROJECT_DIR / "space_rocks" / "game.py"
TEST_DIR = PROJECT_DIR / "tests"
TEST_FILE = TEST_DIR / "test_game.py"

PRECONDITIONS = [
    {
        "line": "asterioids-pygame-project/source_code_final/space_rocks/game.py#L6",
        "rule": "class SpaceRocks defines the game controller",
    },
    {
        "line": "asterioids-pygame-project/source_code_final/space_rocks/game.py#L43 (baseline #L7)",
        "rule": "MIN_ASTEROID_DISTANCE = 250 enforces spawn clearance around (400, 300)",
    },
    {
        "line": "asterioids-pygame-project/source_code_final/space_rocks/game.py#L53-L54 (baseline #L16-L17)",
        "rule": "Source fixture anchors self.asteroids = [] and self.bullets = []",
    },
    {
        "line": "asterioids-pygame-project/source_code_final/space_rocks/game.py#L101-L125 (baseline #L58-L82)",
        "rule": "_process_game_logic moves objects, resolves ship/bullet collisions, removes off-screen bullets, and sets 'You won!' when asteroids is empty and spaceship is alive",
    },
]


def load_test_module():
    module_name = "r32_t037_test_game"
    sys.modules.pop(module_name, None)
    spec = importlib.util.spec_from_file_location(module_name, TEST_FILE)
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

    combined = f"{unittest_proc.stdout}\n{unittest_proc.stderr}"
    match = re.search(r"Ran (\d+) tests?", combined)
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
            str(GAME_PATH.relative_to(ROOT)),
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

    test_mod = load_test_module()
    game_mod = test_mod.load_game_module()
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

    # 1. Smallest valid input: empty asteroids=[] and bullets=[]
    game_empty = object.__new__(game_mod.SpaceRocks)
    game_empty.screen = types.SimpleNamespace(
        get_rect=lambda: test_mod.FakeRect(800, 600)
    )
    game_empty.asteroids = []
    game_empty.bullets = []
    game_empty.spaceship = test_mod.FakeEntity((400, 300))
    game_empty.message = ""
    game_empty._process_game_logic()
    record_case(
        "smallest_valid_input",
        {"asteroids": [], "bullets": [], "spaceship_pos": [400, 300]},
        {"asteroids_len": 0, "bullets_len": 0, "message": "You won!"},
        {
            "asteroids_len": len(game_empty.asteroids),
            "bullets_len": len(game_empty.bullets),
            "message": game_empty.message,
        },
        "game.py#L53-L54 (asteroids=[], bullets=[]) & #L124-L125",
    )

    # 2. Ordinary input: bullet moves onto last asteroid -> collision -> win
    game_hit = object.__new__(game_mod.SpaceRocks)
    game_hit.screen = types.SimpleNamespace(
        get_rect=lambda: test_mod.FakeRect(800, 600)
    )
    asteroid = test_mod.FakeEntity((100, 100))
    bullet = test_mod.FakeEntity((95, 100), move_delta=(5, 0))
    game_hit.asteroids = [asteroid]
    game_hit.bullets = [bullet]
    game_hit.spaceship = test_mod.FakeEntity((400, 300))
    game_hit.message = ""
    game_hit._process_game_logic()
    record_case(
        "ordinary_bullet_clears_last_asteroid",
        {
            "asteroids": [[100, 100]],
            "bullets": [{"pos": [95, 100], "move_delta": [5, 0]}],
            "spaceship_pos": [400, 300],
        },
        {
            "asteroids_len": 0,
            "bullets_len": 0,
            "split_count": 1,
            "message": "You won!",
        },
        {
            "asteroids_len": len(game_hit.asteroids),
            "bullets_len": len(game_hit.bullets),
            "split_count": asteroid.split_count,
            "message": game_hit.message,
        },
        "game.py#L112-L118 (collision/split) & #L124-L125 (win)",
    )

    # 3. Executable docstring example check
    parser = doctest.DocTestParser()
    dt = parser.get_doctest(
        game_mod.SpaceRocks.__doc__,
        {"SpaceRocks": game_mod.SpaceRocks},
        "SpaceRocks",
        str(GAME_PATH),
        0,
    )
    buf = io.StringIO()
    dt_res = doctest.DocTestRunner(verbose=False).run(dt, out=buf.write)
    wants = [ex.want.strip() for ex in dt.examples if ex.want.strip()]
    record_case(
        "docstring_worked_example",
        {"docstring_target": "SpaceRocks.__doc__"},
        {"failed": 0, "wants": ["(1, 1, '')", "(0, 0, 'You won!')"]},
        {"failed": dt_res.failed, "wants": wants},
        "game.py#L6-L41 executable doctest example",
    )

    results = {
        "task": "R32-T037",
        "target": "asterioids-pygame-project/source_code_final/space_rocks/game.py:SpaceRocks",
        "native_test_command": (
            f"{pathlib.Path(sys.executable).name} -m unittest discover "
            "-s asterioids-pygame-project/source_code_final/tests "
            "-p test_*.py -v"
        ),
        "nonzero_test_count": test_count,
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
        f"All {len(cases)} direct checks and {test_count} unit tests passed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_focused_checks())
