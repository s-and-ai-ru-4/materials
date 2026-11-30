"""Mutation-resistant regression tests for ``python-get-all-files-in-directory/examples.py``.

Preconditions established by source lines in
``python-get-all-files-in-directory/examples.py``:
- Line 7: ``desktop = pathlib.Path("Desktop")`` defines the root ``Path`` fixture.
- Lines 14-57: listing, globbing, and filtering operations over ``desktop``.
- Line 64: ``SKIP_DIRS = ["temp", "temporary_files", "logs"]`` defines excluded directory names.
- Line 65: ``large_dir = pathlib.Path("large_dir")`` defines the recursive scan root.
- Lines 71-73: loop filter ``if set(item.parts).isdisjoint(SKIP_DIRS):`` prints allowed paths.
- Lines 76-82: comprehension filter ``if set(item.parts).isdisjoint(SKIP_DIRS)`` keeps allowed paths.
- Lines 85-92: ``filter(lambda item: set(item.parts).isdisjoint(SKIP_DIRS), ...)`` keeps allowed paths.
"""

import os
import pathlib
import runpy
import sys
from types import ModuleType
from unittest.mock import patch

DEFAULT_EXAMPLES_PATH = (
    pathlib.Path(__file__).resolve().parents[1] / "examples.py"
)


def _target_examples_path() -> pathlib.Path:
    override = os.environ.get("EXAMPLES_UNDER_TEST")
    return pathlib.Path(override) if override else DEFAULT_EXAMPLES_PATH


def _execute_examples_mocked(
    desktop_top: list[pathlib.Path],
    desktop_all: list[pathlib.Path],
    large_all: list[pathlib.Path],
    dir_paths: set[pathlib.Path],
):
    """Run ``examples.py`` with filesystem, ``skip_dirs``, ``print``, and ``pp`` mocked."""
    pp_calls = []
    print_calls = []

    fake_skip_dirs = ModuleType("skip_dirs")
    fake_skip_dirs.get_all_items = lambda root: iter(())

    def fake_iterdir(self):
        return (
            iter(desktop_top) if self == pathlib.Path("Desktop") else iter(())
        )

    def fake_rglob(self, pattern):
        if self == pathlib.Path("Desktop"):
            items = desktop_all
        elif self == pathlib.Path("large_dir"):
            items = large_all
        else:
            items = []
        if pattern == "*":
            return iter(items)
        suffix = pattern.lstrip("*")
        return iter([p for p in items if p.name.endswith(suffix)])

    def fake_glob(self, pattern):
        if pattern.startswith("**/"):
            return fake_rglob(self, pattern[3:])
        if self != pathlib.Path("Desktop"):
            return iter(())
        if pattern == "*":
            return iter(desktop_top)
        if pattern == "real*":
            return iter([p for p in desktop_top if p.name.startswith("real")])
        if pattern == "*.txt":
            return iter([p for p in desktop_top if p.name.endswith(".txt")])
        return iter(())

    def fake_is_dir(self):
        return self in dir_paths

    def fake_is_file(self):
        return self not in dir_paths

    with (
        patch.dict(sys.modules, {"skip_dirs": fake_skip_dirs}),
        patch.object(pathlib.Path, "iterdir", fake_iterdir),
        patch.object(pathlib.Path, "rglob", fake_rglob),
        patch.object(pathlib.Path, "glob", fake_glob),
        patch.object(pathlib.Path, "is_dir", fake_is_dir),
        patch.object(pathlib.Path, "is_file", fake_is_file),
        patch("pprint.pp", side_effect=lambda obj: pp_calls.append(obj)),
        patch(
            "builtins.print",
            side_effect=lambda *args: print_calls.append(args),
        ),
    ):
        ns = runpy.run_path(str(_target_examples_path()))
    return ns, pp_calls, print_calls


def test_smallest_valid_empty_directories():
    """Smallest valid input (empty ``Desktop`` and ``large_dir``) yields empty lists and preserves ``SKIP_DIRS``."""
    ns, pp_calls, print_calls = _execute_examples_mocked(
        desktop_top=[],
        desktop_all=[],
        large_all=[],
        dir_paths=set(),
    )
    assert ns["SKIP_DIRS"] == ["temp", "temporary_files", "logs"]
    assert print_calls == []
    # 15 pp() calls total; indices 12 and 13 are the large_dir SKIP_DIRS filters
    assert len(pp_calls) == 15
    assert (
        pp_calls[12] == []
    )  # comprehension filter on large_dir (lines 76-82)
    assert pp_calls[13] == []  # filter() on large_dir (lines 85-92)


def test_ordinary_input_shape_order_and_repeatability():
    """Ordinary tree preserves list type, Path elements, exact order, and repeatability across fresh runs."""
    desktop_top = [
        pathlib.Path("Desktop/Notes"),
        pathlib.Path("Desktop/todo.txt"),
    ]
    desktop_all = [
        pathlib.Path("Desktop/Notes"),
        pathlib.Path("Desktop/Notes/hash-tables.md"),
        pathlib.Path("Desktop/todo.txt"),
    ]
    large_all = [
        pathlib.Path("large_dir/readme.md"),
        pathlib.Path("large_dir/temp"),
        pathlib.Path("large_dir/logs"),
        pathlib.Path("large_dir/src"),
        pathlib.Path("large_dir/src/app.py"),
    ]
    dirs = {
        pathlib.Path("Desktop/Notes"),
        pathlib.Path("large_dir/temp"),
        pathlib.Path("large_dir/logs"),
        pathlib.Path("large_dir/src"),
    }

    ns1, pp1, prints1 = _execute_examples_mocked(
        desktop_top, desktop_all, large_all, dirs
    )
    ns2, pp2, prints2 = _execute_examples_mocked(
        list(desktop_top), list(desktop_all), list(large_all), set(dirs)
    )

    expected_kept = [
        pathlib.Path("large_dir/readme.md"),
        pathlib.Path("large_dir/src"),
        pathlib.Path("large_dir/src/app.py"),
    ]
    assert isinstance(pp1[12], list)
    assert all(isinstance(p, pathlib.Path) for p in pp1[12])
    assert pp1[12] == expected_kept
    assert pp1[13] == expected_kept
    assert pp1 == pp2
    assert prints1 == prints2
    assert (
        ns1["SKIP_DIRS"]
        == ns2["SKIP_DIRS"]
        == ["temp", "temporary_files", "logs"]
    )


def test_skip_dirs_excludes_nested_descendants():
    """Reduced regression protecting ``set(item.parts).isdisjoint(SKIP_DIRS)`` against leaf-name-only checks.

    A plausible one-line bug (``item.name not in SKIP_DIRS``) excludes top-level
    ``large_dir/temp`` but wrongly admits nested descendants such as
    ``large_dir/temp/secret.txt`` or ``large_dir/logs/app.log``.
    """
    large_all = [
        pathlib.Path("large_dir/keep.txt"),
        pathlib.Path("large_dir/temp"),
        pathlib.Path("large_dir/temp/secret.txt"),
        pathlib.Path("large_dir/logs/app.log"),
        pathlib.Path("large_dir/temporary_files/draft.md"),
    ]
    dirs = {
        pathlib.Path("large_dir/temp"),
        pathlib.Path("large_dir/logs"),
        pathlib.Path("large_dir/temporary_files"),
    }

    _, pp_calls, print_calls = _execute_examples_mocked(
        [], [], large_all, dirs
    )

    expected_kept = [pathlib.Path("large_dir/keep.txt")]
    assert pp_calls[12] == expected_kept
    assert pp_calls[13] == expected_kept
    assert print_calls == [(pathlib.Path("large_dir/keep.txt"),)]
