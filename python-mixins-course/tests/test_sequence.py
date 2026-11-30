"""Failure-path and contract tests for python-mixins-course/sequence.py:Sequence."""

import importlib.util
import pathlib
import sys
import unittest

SEQUENCE_PATH = pathlib.Path(__file__).resolve().parents[1] / "sequence.py"

PRECONDITIONS = (
    "python-mixins-course/sequence.py#L4: Sequence(ABC) enforces abstract base contract",
    "python-mixins-course/sequence.py#L5-L7: @abstractmethod __getitem__(self, index)",
    "python-mixins-course/sequence.py#L9-L11: @abstractmethod __len__(self)",
)


def load_sequence_module():
    module_name = "sequence_under_test"
    sys.modules.pop(module_name, None)
    spec = importlib.util.spec_from_file_location(module_name, SEQUENCE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sequence_mod = load_sequence_module()


class TestSequenceFailurePath(unittest.TestCase):
    """Verify ABC rejection path, caller state preservation, and valid calls."""

    def test_direct_instantiation_rejects_with_type_error(self):
        # Precondition: sequence.py#L4-L11 marks __getitem__ and __len__ abstract
        with self.assertRaises(TypeError) as ctx:
            sequence_mod.Sequence()

        message = str(ctx.exception)
        self.assertIn("__getitem__", message)
        self.assertIn("__len__", message)

    def test_incomplete_subclass_rejects_missing_method_and_preserves_state(
        self,
    ):
        # Precondition: sequence.py#L9-L11 requires concrete __len__
        class MissingLenSequence(sequence_mod.Sequence):
            def __init__(self, items):
                self._items = items

            def __getitem__(self, index):
                return self._items[index]

        class ConcreteSequence(sequence_mod.Sequence):
            def __init__(self, items):
                self._items = list(items)

            def __getitem__(self, index):
                return self._items[index]

            def __len__(self):
                return len(self._items)

        caller_items = [10, 20, 30]
        with self.assertRaises(TypeError) as ctx:
            MissingLenSequence(caller_items)

        self.assertIn("__len__", str(ctx.exception))
        # Caller-owned state remains intact after the failed instantiation
        self.assertEqual(caller_items, [10, 20, 30])

        # An ordinary valid call still succeeds after the failure case
        valid = ConcreteSequence(caller_items)
        self.assertEqual(len(valid), 3)
        self.assertEqual(valid[0], 10)
        self.assertEqual(valid[2], 30)

    def test_smallest_valid_and_ordinary_concrete_subclasses(self):
        # Precondition: sequence.py#L4-L11 satisfied when __getitem__ & __len__ defined
        class ConcreteSequence(sequence_mod.Sequence):
            def __init__(self, items):
                self._items = list(items)

            def __getitem__(self, index):
                return self._items[index]

            def __len__(self):
                return len(self._items)

        # Smallest valid input: empty sequence []
        empty_seq = ConcreteSequence([])
        self.assertEqual(len(empty_seq), 0)
        with self.assertRaises(IndexError):
            _ = empty_seq[0]

        # Ordinary input: non-empty sequence
        ordinary_seq = ConcreteSequence(["a", "b", "c"])
        self.assertEqual(len(ordinary_seq), 3)
        self.assertEqual(
            [ordinary_seq[i] for i in range(len(ordinary_seq))],
            ["a", "b", "c"],
        )


if __name__ == "__main__":
    unittest.main()
