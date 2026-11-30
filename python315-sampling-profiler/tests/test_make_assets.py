"""Invariant and property tests for python315-sampling-profiler/make_assets.py."""

import contextlib
import copy
import importlib.util
import io
import math
import pathlib
import random
import unittest
from unittest.mock import patch

MAKE_ASSETS_PATH = (
    pathlib.Path(__file__).resolve().parents[1] / "make_assets.py"
)

PRECONDITIONS = (
    "python315-sampling-profiler/make_assets.py#L17: ASSETS_DIR target path for output artifacts",
    "python315-sampling-profiler/make_assets.py#L19-L28: SEGMENTS, RING_POINTS, TUBE_RADIUS, WALLPAPER_SIZE, WALLPAPERS",
    "python315-sampling-profiler/make_assets.py#L31-L49 (baseline #L31-L35): main() creates ASSETS_DIR and writes pretzel.mdl plus each wallpaper",
    "python315-sampling-profiler/make_assets.py#L68-L72 (baseline #L54-L58): source anchor lights = [(size*0.25, ...), ...]",
    "python315-sampling-profiler/make_assets.py#L75 (baseline #L61): vertical = y / (size - 1) requires WALLPAPER_SIZE >= 2",
    "python315-sampling-profiler/make_assets.py#L83-L86 (baseline #L69-L72): RGB channels must be integers in 0..255 for PPM P6",
    "python315-sampling-profiler/make_assets.py#L93-L98 (baseline #L79-L84): source anchor vertices = [] and central-difference tangents require SEGMENTS >= 3",
)


def load_make_assets_module():
    spec = importlib.util.spec_from_file_location(
        "make_assets", MAKE_ASSETS_PATH
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _ClosingStringIO(io.StringIO):
    """In-memory text stream preserving buffer contents after close()."""

    def __init__(self, sink: dict[str, bytes | str], key: str) -> None:
        super().__init__()
        self._sink = sink
        self._key = key

    def close(self) -> None:
        self._sink[self._key] = self.getvalue()
        super().close()


class _ClosingBytesIO(io.BytesIO):
    """In-memory binary stream preserving buffer contents after close()."""

    def __init__(self, sink: dict[str, bytes | str], key: str) -> None:
        super().__init__()
        self._sink = sink
        self._key = key

    def close(self) -> None:
        self._sink[self._key] = self.getvalue()
        super().close()


@contextlib.contextmanager
def mocked_main_io(
    module, *, segments, ring_points, tube_radius, wallpaper_size, wallpapers
):
    """Run make_assets.main() under controlled globals with all file/stdout I/O mocked."""
    virtual_files: dict[str, bytes | str] = {}
    write_order: list[str] = []
    mkdir_calls: list[tuple[pathlib.Path, bool, bool]] = []
    printed: list[str] = []

    fake_assets_dir = pathlib.Path("/virtual/pretzel/assets")

    def fake_mkdir(self, parents=False, exist_ok=False):
        mkdir_calls.append((self, parents, exist_ok))

    def fake_open(self, mode="r", *args, **kwargs):
        rel = self.name
        write_order.append(rel)
        if "b" in mode:
            return _ClosingBytesIO(virtual_files, rel)
        return _ClosingStringIO(virtual_files, rel)

    def fake_print(*args, **kwargs):
        printed.append(" ".join(str(a) for a in args))

    with (
        patch.object(module, "ASSETS_DIR", fake_assets_dir),
        patch.object(module, "SEGMENTS", segments),
        patch.object(module, "RING_POINTS", ring_points),
        patch.object(module, "TUBE_RADIUS", tube_radius),
        patch.object(module, "WALLPAPER_SIZE", wallpaper_size),
        patch.object(module, "WALLPAPERS", wallpapers),
        patch.object(pathlib.Path, "mkdir", fake_mkdir),
        patch.object(pathlib.Path, "open", fake_open),
        patch("builtins.print", fake_print),
    ):
        result = module.main()

    yield result, virtual_files, write_order, mkdir_calls, printed


def parse_mdl(mdl_text: str):
    """Parse Wavefront-style .mdl text into header, vertices, and faces."""
    lines = mdl_text.splitlines()
    header = lines[0]
    vertices = []
    faces = []
    for line in lines[1:]:
        parts = line.split()
        if parts[0] == "v":
            vertices.append(tuple(float(v) for v in parts[1:]))
        elif parts[0] == "f":
            faces.append(tuple(int(idx) for idx in parts[1:]))
    return header, vertices, faces


def assert_asset_invariants(
    test_case: unittest.TestCase,
    module,
    virtual_files: dict[str, bytes | str],
    write_order: list[str],
    *,
    segments: int,
    ring_points: int,
    tube_radius: float,
    wallpaper_size: int,
    wallpapers: dict[str, tuple[tuple[int, int, int], ...]],
) -> None:
    expected_order = ["pretzel.mdl", *wallpapers.keys()]
    test_case.assertEqual(write_order, expected_order)
    test_case.assertEqual(set(virtual_files), set(expected_order))

    mdl_text = virtual_files["pretzel.mdl"]
    test_case.assertIsInstance(mdl_text, str)
    header, vertices, faces = parse_mdl(mdl_text)
    expected_v_count = segments * ring_points
    expected_f_count = 2 * segments * ring_points
    test_case.assertEqual(
        header,
        f"# Trefoil-knot pretzel: {expected_v_count} vertices, "
        f"{expected_f_count} faces",
    )
    test_case.assertEqual(len(vertices), expected_v_count)
    test_case.assertEqual(len(faces), expected_f_count)

    step = 2.0 * math.pi / segments
    for v_idx, (x, y, z) in enumerate(vertices):
        seg = v_idx // ring_points
        cx, cy, cz = module.trace_trefoil(seg * step)
        dist = math.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2)
        test_case.assertAlmostEqual(dist, tube_radius, delta=1e-4)

    for a, b, c in faces:
        test_case.assertEqual(len({a, b, c}), 3)
        for idx in (a, b, c):
            test_case.assertGreaterEqual(idx, 1)
            test_case.assertLessEqual(idx, expected_v_count)

    expected_ppm_header = (
        f"P6\n{wallpaper_size} {wallpaper_size}\n255\n".encode("ascii")
    )
    expected_payload_len = 3 * wallpaper_size * wallpaper_size
    for name in wallpapers:
        raw = virtual_files[name]
        test_case.assertIsInstance(raw, bytes)
        test_case.assertTrue(raw.startswith(expected_ppm_header))
        payload = raw[len(expected_ppm_header) :]
        test_case.assertEqual(len(payload), expected_payload_len)


class TestMakeAssetsProperties(unittest.TestCase):
    """Property and fixture regression checks for make_assets.main()."""

    def test_smallest_valid_input_exact_outputs(self):
        # Smallest valid domain: SEGMENTS=3, RING_POINTS=3, WALLPAPER_SIZE=2
        mod = load_make_assets_module()
        wallpapers = {
            "tiny.ppm": ((0, 0, 0), (255, 255, 255), (100, 150, 200)),
        }
        snapshot = copy.deepcopy(wallpapers)

        with mocked_main_io(
            mod,
            segments=3,
            ring_points=3,
            tube_radius=0.5,
            wallpaper_size=2,
            wallpapers=wallpapers,
        ) as (result, files, order, mkdirs, printed):
            pass

        self.assertIsNone(result)
        self.assertEqual(wallpapers, snapshot)
        self.assertEqual(order, ["pretzel.mdl", "tiny.ppm"])
        self.assertEqual(
            mkdirs, [(pathlib.Path("/virtual/pretzel/assets"), True, True)]
        )
        self.assertEqual(len(printed), 2)

        expected_ppm = b"P6\n2 2\n255\n" + bytes(
            [0, 0, 0, 0, 0, 0, 255, 255, 255, 240, 245, 250]
        )
        self.assertEqual(files["tiny.ppm"], expected_ppm)

        header, vertices, faces = parse_mdl(files["pretzel.mdl"])
        self.assertEqual(
            header, "# Trefoil-knot pretzel: 9 vertices, 18 faces"
        )
        self.assertEqual(len(vertices), 9)
        self.assertEqual(len(faces), 18)
        assert_asset_invariants(
            self,
            mod,
            files,
            order,
            segments=3,
            ring_points=3,
            tube_radius=0.5,
            wallpaper_size=2,
            wallpapers=wallpapers,
        )

    def test_ordinary_default_configuration_and_repeatability(self):
        # Ordinary input: module defaults (240, 16, 0.62, 512, 3 wallpapers)
        mod = load_make_assets_module()
        wallpapers_snapshot = copy.deepcopy(mod.WALLPAPERS)

        with mocked_main_io(
            mod,
            segments=mod.SEGMENTS,
            ring_points=mod.RING_POINTS,
            tube_radius=mod.TUBE_RADIUS,
            wallpaper_size=mod.WALLPAPER_SIZE,
            wallpapers=mod.WALLPAPERS,
        ) as (res1, files1, order1, _, _):
            pass

        with mocked_main_io(
            mod,
            segments=mod.SEGMENTS,
            ring_points=mod.RING_POINTS,
            tube_radius=mod.TUBE_RADIUS,
            wallpaper_size=mod.WALLPAPER_SIZE,
            wallpapers=mod.WALLPAPERS,
        ) as (res2, files2, order2, _, _):
            pass

        self.assertIsNone(res1)
        self.assertIsNone(res2)
        self.assertEqual(mod.WALLPAPERS, wallpapers_snapshot)
        self.assertEqual(order1, order2)
        self.assertEqual(files1, files2)
        assert_asset_invariants(
            self,
            mod,
            files1,
            order1,
            segments=240,
            ring_points=16,
            tube_radius=0.62,
            wallpaper_size=512,
            wallpapers=wallpapers_snapshot,
        )

    def test_seeded_100_bounded_valid_property_cases(self):
        # 100 bounded valid configurations generated with fixed seed 42
        mod = load_make_assets_module()
        rng = random.Random(42)

        for case_idx in range(100):
            segments = rng.randint(3, 18)
            ring_points = rng.randint(3, 10)
            tube_radius = round(rng.uniform(0.15, 1.5), 3)
            wallpaper_size = rng.randint(2, 12)
            num_wallpapers = rng.randint(1, 3)
            wallpapers = {}
            for w_idx in range(num_wallpapers):
                top = tuple(rng.randint(0, 255) for _ in range(3))
                bottom = tuple(rng.randint(0, 255) for _ in range(3))
                glow = tuple(rng.randint(0, 255) for _ in range(3))
                wallpapers[f"wp_{case_idx}_{w_idx}.ppm"] = (top, bottom, glow)
            snapshot = copy.deepcopy(wallpapers)

            with self.subTest(case=case_idx):
                with mocked_main_io(
                    mod,
                    segments=segments,
                    ring_points=ring_points,
                    tube_radius=tube_radius,
                    wallpaper_size=wallpaper_size,
                    wallpapers=wallpapers,
                ) as (res1, files1, order1, _, _):
                    pass

                with mocked_main_io(
                    mod,
                    segments=segments,
                    ring_points=ring_points,
                    tube_radius=tube_radius,
                    wallpaper_size=wallpaper_size,
                    wallpapers=copy.deepcopy(snapshot),
                ) as (res2, files2, order2, _, _):
                    pass

                self.assertIsNone(res1)
                self.assertIsNone(res2)
                self.assertEqual(wallpapers, snapshot)
                self.assertEqual(order1, order2)
                self.assertEqual(files1, files2)
                assert_asset_invariants(
                    self,
                    mod,
                    files1,
                    order1,
                    segments=segments,
                    ring_points=ring_points,
                    tube_radius=tube_radius,
                    wallpaper_size=wallpaper_size,
                    wallpapers=snapshot,
                )

    def test_smallest_failing_boundary_and_broken_invariant(self):
        # Smallest failing boundary: WALLPAPER_SIZE = 1 divides by (size - 1) == 0
        mod = load_make_assets_module()
        with self.assertRaises(ZeroDivisionError):
            with mocked_main_io(
                mod,
                segments=3,
                ring_points=3,
                tube_radius=0.5,
                wallpaper_size=1,
                wallpapers={"bad.ppm": ((0, 0, 0), (1, 1, 1), (2, 2, 2))},
            ):
                pass

        # Verify broken invariant detection catches tampered PPM payload length
        with mocked_main_io(
            mod,
            segments=3,
            ring_points=3,
            tube_radius=0.5,
            wallpaper_size=2,
            wallpapers={
                "tiny.ppm": ((0, 0, 0), (255, 255, 255), (100, 150, 200))
            },
        ) as (_, files, order, _, _):
            pass
        files["tiny.ppm"] = files["tiny.ppm"][:-1]
        with self.assertRaises(AssertionError):
            assert_asset_invariants(
                self,
                mod,
                files,
                order,
                segments=3,
                ring_points=3,
                tube_radius=0.5,
                wallpaper_size=2,
                wallpapers={
                    "tiny.ppm": ((0, 0, 0), (255, 255, 255), (100, 150, 200))
                },
            )


if __name__ == "__main__":
    unittest.main()
