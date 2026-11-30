"""Reference-comparison tests for python-formatted-output/format.py."""

import importlib.util
import io
import math
import pathlib
import unittest
from unittest.mock import patch

FORMAT_PATH = pathlib.Path(__file__).resolve().parents[1] / "format.py"

PRECONDITIONS = (
    "python-formatted-output/format.py#L13-L14 (baseline #L1-L2): binary formatting of 257 via f-string and str.format",
    "python-formatted-output/format.py#L27-L36 (baseline #L15-L24): special float formatting for inf and nan",
    "python-formatted-output/format.py#L38-L90 (baseline #L26-L78): width, alignment (<, >, ^), sign (+, =, -), and fill rules",
    "python-formatted-output/format.py#L92-L135 (baseline #L80-L123): alternate form (#), zero padding, and thousands/digit grouping",
    "python-formatted-output/format.py#L137-L157 (baseline #L125-L145): float precision, string truncation (.6s), and dynamic width/precision",
)

EXPECTED_FORMAT_LINES = [
    # L1-L2: 257 in binary
    "100000001",
    "100000001",
    # L4-L5: ASCII 42
    "*",
    "*",
    # L7-L10: :g
    "3.14159",
    "-1.23457e+08",
    "3.14159",
    "-1.23457e+08",
    # L12-L13: :G
    "-1.23457E+08",
    "-1.23457E+08",
    # L17-L24: inf / nan
    "inf",
    "nan",
    "INF",
    "NAN",
    "inf",
    "nan",
    "INF",
    "NAN",
    # L26-L29: default width alignment
    "Hi      ",
    "     123",
    "Hi      ",
    "     123",
    # L31: width narrower than string does not truncate
    "Pythonista",
    # L33-L36: left align <
    "Hi      ",
    "123     ",
    "Hi      ",
    "123     ",
    # L38-L41: right align >
    "      Hi",
    "     123",
    "      Hi",
    "     123",
    # L43-L46: center align ^
    "   Hi   ",
    "  123   ",
    "   Hi   ",
    "  123   ",
    # L48-L51: +8d
    "    +123",
    "    -123",
    "    +123",
    "    -123",
    # L53-L56: =+8d
    "+    123",
    "-    123",
    "+    123",
    "-    123",
    # L58-L63: fill characters
    "------Hi",
    "123#####",
    "***Hi***",
    "------Hi",
    "123#####",
    "***Hi***",
    # L65-L68: +6d
    "  +123",
    "  -123",
    "  +123",
    "  -123",
    # L70-L73: -6d
    "   123",
    "  -123",
    "   123",
    "  -123",
    # L75-L78: *> 6d
    "** 123",
    "**-123",
    "** 123",
    "**-123",
    # L81-L86: value = 16 in binary, octal, hex
    "10000, 0b10000",
    "20, 0o20",
    "10, 0x10",
    "10000, 0b10000",
    "20, 0o20",
    "10, 0x10",
    # L88-L91: alternate form on floats
    "123, 123.",
    "1e+02, 1.e+02",
    "123, 123.",
    "1e+02, 1.e+02",
    # L93-L96: zero padding
    "00123",
    "000012.3",
    "00123",
    "000012.3",
    # L98-L99: >06s
    "0000Hi",
    "0000Hi",
    # L101-L102: *>05d
    "**123",
    "**123",
    # L104-L111: thousands separators
    "1,234,567",
    "1_234_567",
    "1,234,567.89",
    "1_234_567.89",
    "1,234,567",
    "1_234_567",
    "1,234,567.89",
    "1_234_567.89",
    # L113-L114: .8_f (fractional underscore grouping in Python 3.14)
    "1.234_567_89",
    "1.234_567_89",
    # L116-L123: _b, #_b, _x, #_x
    "1110_1010_0001",
    "0b1110_1010_0001",
    "ae12_3fcc_8ab2",
    "0xae12_3fcc_8ab2",
    "1110_1010_0001",
    "0b1110_1010_0001",
    "ae12_3fcc_8ab2",
    "0xae12_3fcc_8ab2",
    # L125-L132: fixed and scientific precision
    " 1234.57",
    "  1.2300",
    "1.23e+03",
    "1.2300e+00",
    " 1234.57",
    "  1.2300",
    "1.23e+03",
    "1.2300e+00",
    # L134-L135: string precision truncation
    "Python",
    "Python",
    # L139-L145: dynamic width=10, precision=2
    "    123.46",
    "    123.46",
    "    123.46",
]


def oracle_format_int_base(value: int, base: int, alt: bool = False) -> str:
    """Independent integer radix formatter without using format() or f-strings."""
    sign = "-" if value < 0 else ""
    mag = abs(value)
    digits_map = "0123456789abcdef"
    if mag == 0:
        body = "0"
    else:
        chars = []
        while mag > 0:
            mag, rem = divmod(mag, base)
            chars.append(digits_map[rem])
        body = "".join(reversed(chars))
    prefixes = {2: "0b", 8: "0o", 16: "0x"}
    prefix = prefixes[base] if alt else ""
    return sign + prefix + body


def oracle_group_digits(digits: str, group_size: int, sep: str) -> str:
    """Insert grouping separator every group_size characters from the right."""
    chunks = []
    idx = len(digits)
    while idx > 0:
        start = max(0, idx - group_size)
        chunks.append(digits[start:idx])
        idx = start
    return sep.join(reversed(chunks))


def oracle_align(text: str, width: int, align: str, fill: str = " ") -> str:
    """Independent width/fill/alignment formatter."""
    pad = max(0, width - len(text))
    if align == "<":
        return text + (fill * pad)
    if align == ">":
        return (fill * pad) + text
    if align == "^":
        left = pad // 2
        right = pad - left
        return (fill * left) + text + (fill * right)
    raise ValueError(f"Unsupported align: {align}")


def run_format_module():
    """Execute python-formatted-output/format.py in isolation with mocked stdout."""
    stdout_buf = io.StringIO()
    spec = importlib.util.spec_from_file_location("format_mod", FORMAT_PATH)
    module = importlib.util.module_from_spec(spec)
    with patch("sys.stdout", stdout_buf):
        spec.loader.exec_module(module)
    lines = stdout_buf.getvalue().splitlines()
    return module, lines


class TestFormattedOutputReference(unittest.TestCase):
    """Cross-check format.py output against independent expected table & oracle."""

    def test_full_output_matches_independent_expected_table(self):
        # Precondition: format.py#L1-L145 emits 110 deterministic lines
        _, lines = run_format_module()
        self.assertEqual(len(lines), len(EXPECTED_FORMAT_LINES))
        self.assertEqual(lines, EXPECTED_FORMAT_LINES)

    def test_smallest_and_ordinary_domain_against_independent_oracle(self):
        # Enumerate >= 24 small valid inputs and compare against independent oracle
        small_cases = [
            # (label, actual_python_expr_output, oracle_output)
            ("smallest_bin_0", f"{0:b}", oracle_format_int_base(0, 2)),
            ("small_bin_1", f"{1:b}", oracle_format_int_base(1, 2)),
            ("small_bin_5", f"{5:b}", oracle_format_int_base(5, 2)),
            ("ordinary_bin_257", f"{257:b}", oracle_format_int_base(257, 2)),
            (
                "bin_alt_16",
                f"{16:#b}",
                oracle_format_int_base(16, 2, alt=True),
            ),
            ("oct_0", f"{0:o}", oracle_format_int_base(0, 8)),
            ("oct_16", f"{16:#o}", oracle_format_int_base(16, 8, alt=True)),
            ("hex_0", f"{0:x}", oracle_format_int_base(0, 16)),
            ("hex_16", f"{16:#x}", oracle_format_int_base(16, 16, alt=True)),
            ("hex_255", f"{255:x}", oracle_format_int_base(255, 16)),
            ("char_space_32", f"{32:c}", chr(32)),
            ("char_star_42", f"{42:c}", chr(42)),
            ("char_A_65", f"{65:c}", chr(65)),
            ("empty_str_w4", f"{'':4s}", oracle_align("", 4, "<")),
            ("str_hi_left_8", f"{'Hi':<8s}", oracle_align("Hi", 8, "<")),
            ("str_hi_right_8", f"{'Hi':>8s}", oracle_align("Hi", 8, ">")),
            ("str_hi_center_8", f"{'Hi':^8s}", oracle_align("Hi", 8, "^")),
            ("str_fill_dash", f"{'Hi':->8s}", oracle_align("Hi", 8, ">", "-")),
            ("str_fill_star", f"{'Hi':*^8s}", oracle_align("Hi", 8, "^", "*")),
            ("str_zero_pad", f"{'Hi':>06s}", oracle_align("Hi", 6, ">", "0")),
            ("int_center_8", f"{123:^8d}", oracle_align("123", 8, "^")),
            ("int_zero_5", f"{123:05d}", oracle_align("123", 5, ">", "0")),
            (
                "group_comma",
                f"{1234567:,d}",
                oracle_group_digits("1234567", 3, ","),
            ),
            (
                "group_under",
                f"{1234567:_d}",
                oracle_group_digits("1234567", 3, "_"),
            ),
            (
                "group_bin",
                f"{0b111010100001:_b}",
                oracle_group_digits("111010100001", 4, "_"),
            ),
            (
                "group_hex",
                f"{0xAE123FCC8AB2:_x}",
                oracle_group_digits("ae123fcc8ab2", 4, "_"),
            ),
        ]
        self.assertGreaterEqual(len(small_cases), 20)
        for label, actual, expected in small_cases:
            with self.subTest(case=label):
                self.assertEqual(actual, expected)

    def test_fstring_and_str_format_pairs_agree_inside_format_py(self):
        # Verify f-string vs .format() pairs in format.py#L1-L145 match exactly
        _, lines = run_format_module()
        self.assertEqual(lines[0], lines[1])  # 257:b
        self.assertEqual(lines[2], lines[3])  # 42:c
        self.assertEqual(lines[4], lines[6])  # 3.14159:g
        self.assertEqual(lines[5], lines[7])  # -123456789.8765:g
        self.assertEqual(lines[8], lines[9])  # -123456789.8765:G
        self.assertEqual(lines[10:14], lines[14:18])  # inf/nan g/G
        self.assertEqual(lines[18:20], lines[20:22])  # 8s / 8d
        self.assertEqual(lines[87], lines[88])  # .8_f
        self.assertEqual(lines[105], lines[106])  # .6s
        self.assertEqual(lines[107], lines[108])  # dynamic width/precision
        self.assertEqual(lines[108], lines[109])

    def test_fresh_equivalent_runs_are_identical_and_preserve_globals(self):
        mod1, lines1 = run_format_module()
        mod2, lines2 = run_format_module()
        self.assertEqual(lines1, lines2)
        self.assertTrue(math.isinf(mod1.infinite))
        self.assertTrue(math.isnan(mod1.not_a_number))
        self.assertEqual(mod1.value, 16)
        self.assertEqual(mod1.width, 10)
        self.assertEqual(mod1.precision, 2)
        self.assertEqual(mod2.value, 16)
        self.assertEqual(mod2.width, 10)
        self.assertEqual(mod2.precision, 2)


if __name__ == "__main__":
    unittest.main()
