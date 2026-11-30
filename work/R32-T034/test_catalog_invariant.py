"""Invariant checks for the bookstore catalog's author lookup."""

import json
import random
import sys
import tempfile
from copy import deepcopy
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "ai-python-test-generation" / "bookstore-project"
sys.path.insert(0, str(PROJECT))

from bookstore.catalog import Catalog  # noqa: E402


SOURCE = "bookstore/catalog.py:41-45; README.md:15-24"
AUTHOR_NAMES = ("Ada Author", "Grace Writer", "Nobody")
SMALLEST_INPUT = []
SMALLEST_AUTHOR = "Ada Author"
SMALLEST_EXPECTED = []
ORDINARY_INPUT = [
    {"isbn": "B", "title": "Second", "author": "Ada Author", "price": "2.00"},
    {"isbn": "A", "title": "First", "author": "Grace Writer", "price": "1.00"},
    {"isbn": "C", "title": "Third", "author": "Ada Author", "price": "3.00"},
]
ORDINARY_AUTHOR = "Ada Author"
ORDINARY_EXPECTED = [
    {"isbn": "B", "title": "Second", "author": "Ada Author", "price": "2.00"},
    {"isbn": "C", "title": "Third", "author": "Ada Author", "price": "3.00"},
]
ORDER_MUTANT_INPUT = [
    {"isbn": "A", "title": "First", "author": "Ada Author", "price": "1.00"},
    {"isbn": "B", "title": "Second", "author": "Ada Author", "price": "2.00"},
]
ORDER_MUTANT_EXPECTED = [
    {"isbn": "A", "title": "First", "author": "Ada Author", "price": "1.00"},
    {"isbn": "B", "title": "Second", "author": "Ada Author", "price": "2.00"},
]


def generated_cases():
    rng = random.Random(2601010430)
    cases = []
    for case_number in range(100):
        count = rng.randint(0, 12)
        records = [
            {
                "isbn": f"{case_number:03d}-{index:02d}",
                "title": f"Book {case_number}-{index}",
                "author": rng.choice(AUTHOR_NAMES[:2]),
                "price": f"{rng.randint(0, 9999) / 100:.2f}",
            }
            for index in range(count)
        ]
        author = rng.choice(AUTHOR_NAMES)
        # Independent oracle: filter the literal input records directly; it
        # does not call Catalog or duplicate its file-backed implementation.
        expected = [
            record.copy() for record in records if record["author"] == author
        ]
        cases.append((records, author, expected))
    return cases


def query_from_fresh_catalog(records, author):
    with tempfile.TemporaryDirectory() as directory:
        catalog_path = Path(directory) / "books.json"
        catalog_path.write_text(json.dumps(records), encoding="utf-8")
        catalog = Catalog(catalog_path)
        before = deepcopy(catalog.books)
        result = catalog.by_author(author)
        after = deepcopy(catalog.books)
        return result, before == after


def assert_invariant(records, author, expected):
    original_records = deepcopy(records)
    first, first_catalog_unchanged = query_from_fresh_catalog(records, author)
    second, second_catalog_unchanged = query_from_fresh_catalog(
        deepcopy(records), author
    )
    assert isinstance(first, list)
    assert first == expected
    assert second == expected
    assert first == second
    assert first_catalog_unchanged
    assert second_catalog_unchanged
    assert records == original_records
    assert all(
        set(record) == {"isbn", "title", "author", "price"} for record in first
    )


@pytest.mark.parametrize(
    ("records", "author", "expected"),
    [
        pytest.param(
            SMALLEST_INPUT,
            SMALLEST_AUTHOR,
            SMALLEST_EXPECTED,
            id="smallest-empty-catalog",
        ),
        pytest.param(
            ORDINARY_INPUT,
            ORDINARY_AUTHOR,
            ORDINARY_EXPECTED,
            id="ordinary-order-and-shape",
        ),
    ],
)
def test_literal_examples_preserve_catalog_invariant(
    records, author, expected
):
    assert SOURCE == "bookstore/catalog.py:41-45; README.md:15-24"
    assert_invariant(records, author, expected)


def test_one_hundred_seeded_bounded_catalogs_preserve_invariant():
    assert len(generated_cases()) == 100
    for records, author, expected in generated_cases():
        assert_invariant(records, author, expected)


def test_reference_assertion_detects_reordered_result():
    original_method = Catalog.by_author

    def reversed_result(catalog, author):
        return list(reversed(original_method(catalog, author)))

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(Catalog, "by_author", reversed_result)
        with pytest.raises(AssertionError):
            assert_invariant(
                ORDER_MUTANT_INPUT, ORDINARY_AUTHOR, ORDER_MUTANT_EXPECTED
            )
