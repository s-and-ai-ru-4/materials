#!/usr/bin/env python3
"""Focused runner for task R32-T049 checks (complexity experiment for Hangman).

Preconditions established by source lines in
``hangman-pysimplegui/source_code_final/hangman.py``:
- Line 6: ``MAX_WRONG_GUESSES = 6`` bounds drawing work per round to O(1).
- Line 9: ``class Hangman:`` defines the game state and event methods.
- Line 145: ``head = (100, 290)`` defines circle center for 1st wrong guess.
- Line 146: ``torso = [((100, 270), (100, 170))]`` defines torso line for 2nd wrong guess.
- Lines 176-180: ``_draw_hanged_man`` draws at most one body part per miss.
- Lines 187-194: ``_build_guessed_word`` loops over all ``L = len(_target_word)`` chars.
- Lines 234-240: ``is_over`` checks ``_wrong_guesses == 6`` and ``set(_target_word) <= _guessed_letters``.
"""

import importlib.util
import io
import json
import os
import platform
import random
import statistics
import string
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType
from unittest.mock import MagicMock, patch

SCRIPT_PATH = Path(__file__).resolve()
WORK_DIR = SCRIPT_PATH.parent
REPO_DIR = WORK_DIR.parent.parent
PROJECT_DIR = REPO_DIR / "hangman-pysimplegui"
HANGMAN_PATH = PROJECT_DIR / "source_code_final" / "hangman.py"


class _FakeWindow:
    def __init__(self, title=None, layout=None, finalize=False):
        self.canvas = MagicMock()
        self.elements = {"-CANVAS-": self.canvas}

    def __getitem__(self, key):
        if key not in self.elements:
            self.elements[key] = MagicMock()
        return self.elements[key]

    def read(self):
        return None

    def close(self):
        return None


def load_hangman_module():
    """Import only ``hangman`` with ``PySimpleGUI`` mocked."""
    fake_sg = ModuleType("PySimpleGUI")
    fake_sg.Window = _FakeWindow
    fake_sg.Frame = lambda *args, **kwargs: ("Frame", args, kwargs)
    fake_sg.Graph = lambda *args, **kwargs: ("Graph", args, kwargs)
    fake_sg.Button = lambda *args, **kwargs: ("Button", args, kwargs)
    fake_sg.Column = lambda *args, **kwargs: ("Column", args, kwargs)
    fake_sg.Sizer = lambda *args, **kwargs: ("Sizer", args, kwargs)
    fake_sg.Text = lambda *args, **kwargs: ("Text", args, kwargs)
    fake_sg.PopupYesNo = MagicMock(return_value="No")
    fake_sg.WIN_CLOSED = None
    fake_sg.theme_background_color = lambda: "#FFFFFF"

    with patch.dict(sys.modules, {"PySimpleGUI": fake_sg}):
        spec = importlib.util.spec_from_file_location(
            "hangman_under_test", HANGMAN_PATH
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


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


def run_native_tests():
    """Run focused pytest tests on ``hangman-pysimplegui/tests/test_hangman.py``."""
    test_file = PROJECT_DIR / "tests" / "test_hangman.py"
    cmd = [sys.executable, "-m", "pytest", str(test_file), "-v"]
    env = os.environ.copy()

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(REPO_DIR),
        env=env,
    )
    if proc.returncode != 0:
        print("Native test runner failed:")
        print(proc.stdout)
        print(proc.stderr)
        sys.exit(proc.returncode)

    test_count = 0
    for line in proc.stdout.splitlines():
        if "passed" in line:
            parts = line.strip().split()
            for idx, token in enumerate(parts):
                if token == "passed" and idx > 0 and parts[idx - 1].isdigit():
                    test_count = int(parts[idx - 1])
                    break
    if test_count <= 0:
        test_count = proc.stdout.count(" PASSED")
    if test_count <= 0:
        print(f"Error: Nonzero test count expected, got {test_count}")
        sys.exit(1)

    return {
        "actual_command": f"{sys.executable} -m pytest {test_file} -v",
        "returncode": proc.returncode,
        "test_count": test_count,
        "stdout": proc.stdout,
    }


def run_scaling_experiment(hangman_mod):
    """Measure CPU-only scaling across word lengths L in [100, 1000, 10000]."""
    sizes = [100, 1000, 10000]
    repetitions = 5
    rng = random.Random(2601010197)

    measurements = []
    all_correct = True

    for size_l in sizes:
        timings_ns = []
        op_counts = []
        for _ in range(repetitions):
            word = "".join(
                rng.choice(string.ascii_uppercase) for _ in range(size_l)
            )
            guessed = set(rng.sample(string.ascii_uppercase, k=13))
            with patch("builtins.open", return_value=io.StringIO(word + "\n")):
                game = hangman_mod.Hangman()
            game._guessed_letters = guessed
            game._wrong_guesses = 0

            # Timed CPU-only interval: no I/O, no GUI creation
            start = time.perf_counter_ns()
            built = game._build_guessed_word()
            over = game.is_over()
            elapsed = time.perf_counter_ns() - start

            # Correctness verified outside timed interval
            expected_built = " ".join(
                ch if ch in guessed else "_" for ch in word
            )
            expected_over = set(word) <= guessed
            if built != expected_built or over != expected_over:
                all_correct = False

            timings_ns.append(elapsed)
            op_counts.append(len(word))

        measurements.append(
            {
                "input_size_L": size_l,
                "repetitions": repetitions,
                "timings_ns": timings_ns,
                "median_ns": statistics.median(timings_ns),
                "min_ns": min(timings_ns),
                "max_ns": max(timings_ns),
                "char_iterations_per_build": op_counts[0],
            }
        )

    return {
        "input_size_variable": "L = len(self._target_word)",
        "seed": 2601010197,
        "repetitions": repetitions,
        "all_correct": all_correct,
        "worst_case_claim": (
            "Worst-case per turn: _build_guessed_word() iterates over all L characters "
            "and is_over() builds a set from L characters, giving O(L) time and O(L) "
            "auxiliary space (with _draw_hanged_man bounded at O(1) by MAX_WRONG_GUESSES = 6)."
        ),
        "measurements": measurements,
    }


def main():
    print(f"Running focused check for R32-T049 in {WORK_DIR}...")
    hangman_mod = load_hangman_module()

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
            "name": "smallest_valid_word",
            "literal_input": {"word": "A", "guesses": ["Z", "A"]},
            "preconditions": [
                {
                    "source_line": 145,
                    "code": "head = (100, 290)",
                    "precondition": "Wrong guess 1 draws circle centered at (100, 290) with radius 20.",
                },
                {
                    "source_line": 187,
                    "code": "def _build_guessed_word(self):",
                    "precondition": "Single-letter word initializes to '_' and becomes 'A' after guessing 'A'.",
                },
            ],
            "expected_output": {
                "initial": "_",
                "after_Z": "_",
                "wrong_after_Z": 1,
                "head_center": [100, 290],
                "after_A": "A",
                "is_over": True,
            },
        },
        {
            "name": "ordinary_word_with_torso_anchor",
            "literal_input": {"word": "PYTHON", "guesses": ["P", "Z", "X"]},
            "preconditions": [
                {
                    "source_line": 145,
                    "code": "head = (100, 290)",
                    "precondition": "Wrong guess 1 ('Z') draws head at (100, 290).",
                },
                {
                    "source_line": 146,
                    "code": "torso = [((100, 270), (100, 170))]",
                    "precondition": "Wrong guess 2 ('X') draws torso line ((100, 270), (100, 170)).",
                },
            ],
            "expected_output": {
                "initial": "_ _ _ _ _ _",
                "after_P": "P _ _ _ _ _",
                "wrong_after_X": 2,
                "torso_segment": [[100, 270], [100, 170]],
            },
        },
    ]

    (WORK_DIR / "inputs.json").write_text(
        json.dumps(fixture_specs, indent=2) + "\n", encoding="utf-8"
    )

    native_result = run_native_tests()
    print(
        f"Native check passed: command={native_result['actual_command']!r}, "
        f"count={native_result['test_count']}"
    )

    # Verify fixture 1
    with patch("builtins.open", return_value=io.StringIO("a\n")):
        g1 = hangman_mod.Hangman()
    init1 = g1._guessed_word
    g1.process_event("-letter-Z-")
    after_z = g1._guessed_word
    wrong_z = g1._wrong_guesses
    head_center = list(g1._canvas.DrawCircle.call_args.args[0])
    g1.process_event("-letter-A-")
    actual_1 = {
        "initial": init1,
        "after_Z": after_z,
        "wrong_after_Z": wrong_z,
        "head_center": head_center,
        "after_A": g1._guessed_word,
        "is_over": g1.is_over(),
    }
    pass_1 = actual_1 == fixture_specs[0]["expected_output"]

    # Verify fixture 2
    with patch("builtins.open", return_value=io.StringIO("python\n")):
        g2 = hangman_mod.Hangman()
    init2 = g2._guessed_word
    g2.process_event("-letter-P-")
    after_p = g2._guessed_word
    g2.process_event("-letter-Z-")
    g2._canvas.DrawLine.reset_mock()
    g2.process_event("-letter-X-")
    torso_call = g2._canvas.DrawLine.call_args.args
    actual_2 = {
        "initial": init2,
        "after_P": after_p,
        "wrong_after_X": g2._wrong_guesses,
        "torso_segment": [list(torso_call[0]), list(torso_call[1])],
    }
    pass_2 = actual_2 == fixture_specs[1]["expected_output"]

    # Run scaling experiment (no wall-clock pass/fail threshold)
    experiment = run_scaling_experiment(hangman_mod)

    results = [
        {
            "name": fixture_specs[0]["name"],
            "input": fixture_specs[0]["literal_input"],
            "expected": fixture_specs[0]["expected_output"],
            "actual": actual_1,
            "passed": pass_1,
            "preconditions": fixture_specs[0]["preconditions"],
        },
        {
            "name": fixture_specs[1]["name"],
            "input": fixture_specs[1]["literal_input"],
            "expected": fixture_specs[1]["expected_output"],
            "actual": actual_2,
            "passed": pass_2,
            "preconditions": fixture_specs[1]["preconditions"],
        },
    ]

    all_passed = pass_1 and pass_2 and experiment["all_correct"]
    summary = {
        "all_passed": all_passed,
        "native_tests": {
            "actual_command": native_result["actual_command"],
            "test_count": native_result["test_count"],
        },
        "results": results,
        "complexity_experiment": experiment,
    }
    (WORK_DIR / "results.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )

    for m in experiment["measurements"]:
        print(
            f"  L={m['input_size_L']}: median={m['median_ns']:.0f} ns "
            f"(range {m['min_ns']}..{m['max_ns']} ns), ops={m['char_iterations_per_build']}"
        )

    if not all_passed:
        print("Assertion failure in R32-T049 checks!")
        sys.exit(1)

    print("All R32-T049 fixture and scaling correctness checks passed.")


if __name__ == "__main__":
    main()
