import unittest

from ellipsis_example import do_nothing


class DoNothingTests(unittest.TestCase):
    def test_single_call_returns_none(self):
        # ellipsis_example.py:1 defines the zero-argument function.
        expected = None
        self.assertIsNone(do_nothing(), expected)

    def test_repeated_calls_return_none(self):
        # The API has no argument values; n=3 repeated calls is an ordinary workload.
        expected = [None, None, None]
        actual = [do_nothing() for _ in range(3)]
        self.assertEqual(actual, expected)

    def test_complexity_comment_separates_bound_from_observation(self):
        description = do_nothing.__doc__
        self.assertIn("worst-case O(1)", description)
        self.assertIn("n counts repeated", description)
        self.assertIn("are observations", description)


if __name__ == "__main__":
    unittest.main()
