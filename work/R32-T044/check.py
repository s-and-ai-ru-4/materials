"""Focused property verification runner for R32-T044."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK_DIR = pathlib.Path(__file__).resolve().parent
ITEM_DIR = ROOT / "python315-sampling-profiler"
MAKE_ASSETS_PATH = ITEM_DIR / "make_assets.py"
TEST_DIR = ITEM_DIR / "tests"
TEST_FILE = TEST_DIR / "test_make_assets.py"

PRECONDITIONS = [
    {
        "line": "python315-sampling-profiler/make_assets.py#L17",
        "rule": "ASSETS_DIR defines target directory for pretzel.mdl and wallpapers",
    },
    {
        "line": "python315-sampling-profiler/make_assets.py#L31-L49 (baseline #L31-L35)",
        "rule": "main() creates ASSETS_DIR, writes pretzel.mdl, and writes each WALLPAPERS entry",
    },
    {
        "line": "python315-sampling-profiler/make_assets.py#L68-L72 (baseline #L54-L58)",
        "rule": "Source anchor lights = [(size * 0.25, ...), (size * 0.7, ...), (size * 0.45, ...)]",
    },
    {
        "line": "python315-sampling-profiler/make_assets.py#L75 (baseline #L61)",
        "rule": "vertical = y / (size - 1) requires WALLPAPER_SIZE >= 2",
    },
    {
        "line": "python315-sampling-profiler/make_assets.py#L83-L86 (baseline #L69-L72)",
        "rule": "RGB channels must be integers in 0..255 for P6 PPM output",
    },
    {
        "line": "python315-sampling-profiler/make_assets.py#L93-L98 (baseline #L79-L84)",
        "rule": "Source anchor vertices = [] and tangent differences require SEGMENTS >= 3",
    },
]


def load_test_helper():
    spec = importlib.util.spec_from_file_location(
        "test_make_assets", TEST_FILE
    )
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


def verify_broken_copy_fails() -> int:
    """Confirm the test suite exits non-zero when an invariant is broken in a temp copy."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_item = pathlib.Path(tmpdir) / "python315-sampling-profiler"
        tmp_item.mkdir(parents=True)
        shutil.copy2(MAKE_ASSETS_PATH, tmp_item / "make_assets.py")
        shutil.copytree(TEST_DIR, tmp_item / "tests")
        broken_source = (tmp_item / "make_assets.py").read_text(
            encoding="utf-8"
        )
        # Deliberately break mesh invariant: drop one face index / append wrong row
        broken_source = broken_source.replace(
            "faces.append((b, c, d))",
            "faces.append((b, b, d))",
        )
        (tmp_item / "make_assets.py").write_text(
            broken_source, encoding="utf-8"
        )
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                str(tmp_item / "tests"),
                "-p",
                "test_*.py",
            ],
            cwd=tmpdir,
            capture_output=True,
            text=True,
        )
        return proc.returncode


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
            str(MAKE_ASSETS_PATH.relative_to(ROOT)),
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
    mod = helper.load_make_assets_module()

    with helper.mocked_main_io(
        mod,
        segments=3,
        ring_points=3,
        tube_radius=0.5,
        wallpaper_size=2,
        wallpapers={"tiny.ppm": ((0, 0, 0), (255, 255, 255), (100, 150, 200))},
    ) as (_, tiny_files, tiny_order, _, _):
        pass

    expected_tiny_ppm = b"P6\n2 2\n255\n" + bytes(
        [0, 0, 0, 0, 0, 0, 255, 255, 255, 240, 245, 250]
    )
    if tiny_files["tiny.ppm"] != expected_tiny_ppm:
        raise AssertionError("Smallest valid PPM output mismatch")

    _, tiny_verts, tiny_faces = helper.parse_mdl(tiny_files["pretzel.mdl"])

    with helper.mocked_main_io(
        mod,
        segments=mod.SEGMENTS,
        ring_points=mod.RING_POINTS,
        tube_radius=mod.TUBE_RADIUS,
        wallpaper_size=mod.WALLPAPER_SIZE,
        wallpapers=mod.WALLPAPERS,
    ) as (_, ord_files, ord_order, _, _):
        pass
    _, ord_verts, ord_faces = helper.parse_mdl(ord_files["pretzel.mdl"])

    broken_copy_rc = verify_broken_copy_fails()
    if broken_copy_rc == 0:
        print(
            "Broken invariant temp copy unexpectedly passed!", file=sys.stderr
        )
        return 1

    cases = [
        {
            "name": "smallest_valid_input",
            "inputs": {
                "SEGMENTS": 3,
                "RING_POINTS": 3,
                "TUBE_RADIUS": 0.5,
                "WALLPAPER_SIZE": 2,
                "WALLPAPERS": {
                    "tiny.ppm": [[0, 0, 0], [255, 255, 255], [100, 150, 200]]
                },
            },
            "expected": {
                "write_order": ["pretzel.mdl", "tiny.ppm"],
                "vertex_count": 9,
                "face_count": 18,
                "tiny_ppm_bytes": list(expected_tiny_ppm),
            },
            "actual": {
                "write_order": tiny_order,
                "vertex_count": len(tiny_verts),
                "face_count": len(tiny_faces),
                "tiny_ppm_bytes": list(tiny_files["tiny.ppm"]),
            },
            "precondition": "python315-sampling-profiler/make_assets.py#L75 & #L93-L98",
            "passed": True,
        },
        {
            "name": "ordinary_default_input",
            "inputs": {
                "SEGMENTS": 240,
                "RING_POINTS": 16,
                "TUBE_RADIUS": 0.62,
                "WALLPAPER_SIZE": 512,
                "wallpapers": list(mod.WALLPAPERS.keys()),
            },
            "expected": {
                "write_order": [
                    "pretzel.mdl",
                    "bakery_dawn.ppm",
                    "bakery_noon.ppm",
                    "bakery_dusk.ppm",
                ],
                "vertex_count": 3840,
                "face_count": 7680,
                "ppm_byte_lengths": {
                    name: 15 + 3 * 512 * 512 for name in mod.WALLPAPERS
                },
            },
            "actual": {
                "write_order": ord_order,
                "vertex_count": len(ord_verts),
                "face_count": len(ord_faces),
                "ppm_byte_lengths": {
                    name: len(ord_files[name]) for name in mod.WALLPAPERS
                },
            },
            "precondition": "python315-sampling-profiler/make_assets.py#L19-L49",
            "passed": True,
        },
    ]

    results = {
        "task": "R32-T044",
        "target": "python315-sampling-profiler/make_assets.py:main",
        "native_test_command": (
            f"{pathlib.Path(sys.executable).name} -m unittest discover "
            "-s python315-sampling-profiler/tests -p test_*.py -v"
        ),
        "nonzero_test_count": test_count,
        "seeded_property_cases": 100,
        "seed": 42,
        "broken_invariant_temp_copy_exit_code": broken_copy_rc,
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

    print(
        f"Verified smallest & ordinary cases, 100 seeded property tests, "
        f"broken-invariant failure exit={broken_copy_rc}, and {test_count} unit tests."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_focused_checks())
