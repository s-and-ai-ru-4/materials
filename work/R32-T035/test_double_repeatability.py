"""Repeatability and input-isolation checks for the pure double function."""

import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "python-project-for-agentic-coding"
sys.path.insert(0, str(PROJECT / "src"))

from ai_agent_project import double  # noqa: E402


SOURCE = "src/ai_agent_project/__init__.py:1-2"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(0, 0, id="smallest-valid-integer"),
        pytest.param(21, 42, id="ordinary-positive-integer"),
    ],
)
def test_double_is_repeatable_for_fresh_equivalent_inputs(value, expected):
    assert SOURCE == "src/ai_agent_project/__init__.py:1-2"
    first_input = value
    second_input = value
    original_inputs = (first_input, second_input)

    first = double(first_input)
    second = double(second_input)

    assert type(first) is int
    assert first == expected
    assert second == expected
    assert first == second
    assert (first_input, second_input) == original_inputs


def test_prior_call_with_another_valid_input_does_not_change_result():
    first_fixture = 21
    expected = 42
    assert double(8) == 16
    result = double(first_fixture)
    assert type(result) is int
    assert result == expected
    assert first_fixture == 21
