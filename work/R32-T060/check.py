"""Run the REPL regression and prove it detects a plausible mutant."""

import importlib.util
import json
import platform
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "structural-pattern-matching"
SOURCE_FILE = SOURCE / "repl.py"
sys.path.insert(0, str(SOURCE / "tests"))

import test_repl  # noqa: E402


def load_mutant():
    original = SOURCE_FILE.read_text(encoding="utf-8")
    target = "if _ is not None:"
    if original.count(target) != 1:
        raise AssertionError(
            "could not identify the unique non-None output condition"
        )
    mutated = original.replace(target, "if _ is None:")
    temporary_directory = tempfile.TemporaryDirectory()
    mutant_path = Path(temporary_directory.name) / "repl_mutant.py"
    mutant_path.write_text(mutated, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("repl_mutant", mutant_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return temporary_directory, module


def run_suite(test_case):
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(test_case)
    stream = __import__("io").StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    return result, stream.getvalue()


def main():
    original_result, original_log = run_suite(test_repl.ReplMainTests)
    if not original_result.wasSuccessful():
        print(original_log)
        raise SystemExit(1)

    temporary_directory, mutant = load_mutant()
    try:
        mutant_case = type(
            "MutantReplMainTests",
            (test_repl.ReplMainTests,),
            {"repl_module": mutant},
        )
        mutant_result, mutant_log = run_suite(mutant_case)
        expected_failure = "test_non_none_eval_result_is_printed"
        failed_ids = [test.id() for test, _ in mutant_result.failures]
        if (
            mutant_result.errors
            or len(failed_ids) != 1
            or not failed_ids[0].endswith(expected_failure)
        ):
            print(mutant_log)
            raise SystemExit(
                "the intended mutation was not caught by the named output assertion"
            )

        greeting = (
            'Type "help" for more information, "exit" or "quit" to finish.\n'
        )
        actual_mutant_output = test_repl.run_main(mutant, ["1 + 1", "exit"])
        if actual_mutant_output != greeting:
            raise SystemExit(
                "mutant output did not isolate the missing expression result"
            )
        (Path(__file__).parent / "results.json").write_text(
            json.dumps(
                {
                    "command": "PATH=/private/tmp/python-install/cpython-3.11-macos-aarch64-none/bin:$PATH python3 work/R32-T060/check.py",
                    "python": platform.python_version(),
                    "platform": platform.platform(),
                    "ruff_version": "0.14.1",
                    "ruff_format_check": "ruff 0.14.1 format --check structural-pattern-matching/repl.py structural-pattern-matching/tests/test_repl.py work/R32-T060/check.py",
                    "ruff_lint_check": "ruff 0.14.1 check structural-pattern-matching/repl.py structural-pattern-matching/tests/test_repl.py work/R32-T060/check.py",
                    "normal_test_command": "cd structural-pattern-matching && PATH=/private/tmp/python-install/cpython-3.11-macos-aarch64-none/bin:$PATH python3 -m unittest discover -s tests -v",
                    "unittest_cases_original": original_result.testsRun,
                    "original_failures": len(original_result.failures),
                    "mutant_failures": len(mutant_result.failures),
                    "mutant_failure_test": failed_ids[0],
                    "smallest_input": ["exit"],
                    "smallest_expected": greeting,
                    "smallest_actual": test_repl.run_main(
                        test_repl.ReplMainTests.repl_module, ["exit"]
                    ),
                    "ordinary_input": ["1 + 1", "exit"],
                    "ordinary_expected": greeting + "2\n",
                    "ordinary_actual": test_repl.run_main(
                        test_repl.ReplMainTests.repl_module, ["1 + 1", "exit"]
                    ),
                    "mutant_actual": actual_mutant_output,
                    "source_anchors": [
                        "structural-pattern-matching/repl.py:6",
                        "structural-pattern-matching/repl.py:20-24",
                    ],
                    "mutant_change": "if _ is not None: -> if _ is None:",
                    "mutation_detected_for_semantic_reason": actual_mutant_output
                    != greeting + "2\n",
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    finally:
        temporary_directory.cleanup()

    print(
        f"Original passed {original_result.testsRun} tests; mutant failed the named output assertion."
    )


if __name__ == "__main__":
    main()
