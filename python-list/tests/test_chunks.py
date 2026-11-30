"""Contract regression tests for python-list/chunks.py:split_list."""

import importlib.util
import pathlib
import unittest

CHUNKS_PATH = pathlib.Path(__file__).resolve().parents[1] / "chunks.py"

PRECONDITIONS = (
    "python-list/chunks.py#L1: public signature split_list(list_object, chunk_size)",
    "python-list/chunks.py#L13 (baseline #L2): source anchor chunks = [] allocates a fresh list",
    "python-list/chunks.py#L14 (baseline #L3): range(0, len(list_object), chunk_size) requires __len__ and non-zero integer chunk_size",
    "python-list/chunks.py#L16 (baseline #L5): list_object[start:stop] requires sliceable input sequence",
    "python-list/chunks.py#L17 (baseline #L6): returns the accumulated list of slices",
)


def load_chunks_module():
    spec = importlib.util.spec_from_file_location("chunks", CHUNKS_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


chunks_mod = load_chunks_module()


class TestSplitListContract(unittest.TestCase):
    """Focused contract checks for split_list return values and mutation."""

    def test_smallest_valid_empty_list(self):
        # Precondition: chunks.py#L2 (chunks = []) and chunks.py#L3 (range(0, 0, 1))
        list_object = []
        chunk_size = 1
        expected = []
        actual = chunks_mod.split_list(list_object, chunk_size)
        self.assertEqual(actual, expected)
        self.assertIsInstance(actual, list)

    def test_smallest_nonempty_input(self):
        # Precondition: chunks.py#L3-L5 (single slice [0:1])
        list_object = [1]
        chunk_size = 1
        expected = [[1]]
        actual = chunks_mod.split_list(list_object, chunk_size)
        self.assertEqual(actual, expected)

    def test_ordinary_uneven_split(self):
        # Precondition: chunks.py#L3-L5 (slices [0:2], [2:4], [4:6])
        list_object = [1, 2, 3, 4, 5]
        chunk_size = 2
        expected = [[1, 2], [3, 4], [5]]
        actual = chunks_mod.split_list(list_object, chunk_size)
        self.assertEqual(actual, expected)

    def test_ordinary_even_split(self):
        # Precondition: chunks.py#L3-L5 (exact multiple of chunk_size)
        list_object = [10, 20, 30, 40]
        chunk_size = 2
        expected = [[10, 20], [30, 40]]
        actual = chunks_mod.split_list(list_object, chunk_size)
        self.assertEqual(actual, expected)

    def test_repeated_values_are_preserved(self):
        # Precondition: chunks.py#L5 preserves all duplicate elements in order
        even_repeated = [7, 7, 7, 7]
        odd_repeated = [7, 7, 7]
        self.assertEqual(
            chunks_mod.split_list(even_repeated, 2),
            [[7, 7], [7, 7]],
        )
        self.assertEqual(
            chunks_mod.split_list(odd_repeated, 2),
            [[7, 7], [7]],
        )

    def test_domain_boundaries(self):
        # Precondition: chunks.py#L3-L5 step=1, step==len, step>len, step<0
        self.assertEqual(
            chunks_mod.split_list(["a", "b", "c"], 1),
            [["a"], ["b"], ["c"]],
        )
        self.assertEqual(
            chunks_mod.split_list([1, 2, 3], 3),
            [[1, 2, 3]],
        )
        self.assertEqual(
            chunks_mod.split_list([1, 2], 5),
            [[1, 2]],
        )
        self.assertEqual(chunks_mod.split_list([1, 2, 3], -1), [])

    def test_zero_chunk_size_raises_value_error(self):
        # Precondition: chunks.py#L3 range(..., 0) raises ValueError
        with self.assertRaises(ValueError):
            chunks_mod.split_list([1, 2, 3], 0)

    def test_tuple_sequence_slices_preserve_slice_type(self):
        # Precondition: chunks.py#L5 appends list_object[start:stop] slices
        actual = chunks_mod.split_list((1, 2, 3), 2)
        self.assertEqual(actual, [(1, 2), (3,)])

    def test_input_sequence_is_not_mutated(self):
        # Observable mutation check separated from value checks
        original = [1, 2, 3, 4, 5]
        result = chunks_mod.split_list(original, 2)
        self.assertEqual(original, [1, 2, 3, 4, 5])
        self.assertIsNot(result, original)

    def test_returned_chunks_list_is_fresh_per_call(self):
        # Precondition: chunks.py#L2 creates a fresh chunks = [] per call
        original = [1, 2, 3, 4]
        first = chunks_mod.split_list(original, 2)
        first.append([99])
        first[0].append(99)
        second = chunks_mod.split_list(original, 2)
        self.assertEqual(original, [1, 2, 3, 4])
        self.assertEqual(second, [[1, 2], [3, 4]])
        self.assertIsNot(first, second)


if __name__ == "__main__":
    unittest.main()
