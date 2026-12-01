"""Focused failure-path check for python315-utf8-default/main.py."""

import json
import io
import os
import platform
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "python315-utf8-default"
MAIN = SOURCE / "main.py"


class MainFailurePathTests(unittest.TestCase):
    def test_missing_notes_fails_then_valid_notes_succeeds(self):
        # main.py:4 calls read_text("notes.txt"); textlib.py:6 opens the path.
        # The missing file is the smallest failure input for this fixed-path script.
        with tempfile.TemporaryDirectory() as temporary_directory:
            working = Path(temporary_directory)
            sys.path.insert(0, str(SOURCE))
            previous_directory = Path.cwd()
            try:
                os.chdir(working)
                # Python 3.9 lacks io.text_encoding; stub that helper while
                # exercising the actual open/read failure path on all runtimes.
                with patch.object(
                    io,
                    "text_encoding",
                    side_effect=lambda encoding: encoding,
                    create=True,
                ):
                    with self.assertRaises(FileNotFoundError) as failure:
                        runpy.run_path(str(MAIN))
                    self.assertEqual(failure.exception.filename, "notes.txt")

                    (working / "notes.txt").write_text(
                        "fixture notes\n", encoding="utf-8"
                    )
                    runpy.run_path(str(MAIN))
                    import textlib

                    self.assertEqual(
                        textlib.read_text("notes.txt"), "fixture notes\n"
                    )
            finally:
                os.chdir(previous_directory)
                sys.path.remove(str(SOURCE))


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        MainFailurePathTests
    )
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    (Path(__file__).parent / "results.json").write_text(
        json.dumps(
            {
                "command": "PATH=/private/tmp/python-install/cpython-3.11-macos-aarch64-none/bin:$PATH python3 work/R32-T058/check.py",
                "python": platform.python_version(),
                "platform": platform.platform(),
                "ruff_version": "0.14.1",
                "ruff_format_check": "ruff 0.14.1 format --check python315-utf8-default/main.py work/R32-T058/check.py",
                "ruff_lint_check": "ruff 0.14.1 check python315-utf8-default/main.py work/R32-T058/check.py",
                "unittest_cases": result.testsRun,
                "assertions": 3,
                "failure_input": "missing notes.txt in a temporary working directory",
                "expected_failure": "FileNotFoundError with filename notes.txt",
                "success_input": "notes.txt containing 'fixture notes\\n'",
                "expected_success_result": "fixture notes\\n",
                "source_anchors": [
                    "python315-utf8-default/main.py:4",
                    "python315-utf8-default/textlib.py:6",
                ],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Passed {result.testsRun} focused unittest case(s).")


if __name__ == "__main__":
    main()
