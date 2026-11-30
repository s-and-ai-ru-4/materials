"""Focused boundary checks for the Beautiful Soup job scraper."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


PROJECT = Path(__file__).resolve().parents[2] / "web-scraping-bs4"
sys.path.insert(0, str(PROJECT))

with patch(
    "requests.get",
    return_value=SimpleNamespace(content=b'<div id="ResultsContainer"></div>'),
):
    from scraper import extract_python_jobs


CASES = [
    {
        "name": "smallest_supported_empty_results_page",
        "html": '<div id="ResultsContainer"></div>',
        "expected": [],
        "source_precondition": "scraper.py:16, 18: find the container and its headings",
    },
    {
        "name": "ordinary_page_filters_and_extracts_a_listing",
        "html": """
        <div id="ResultsContainer">
          <div class="card-content">
            <div class="media"><div class="media-content">
              <h2 class="title">Senior Python Developer</h2>
            </div></div>
            <h3 class="company">Example Labs</h3>
            <p class="location">Remote</p>
            <a href="/jobs/42">View</a>
            <a href="/apply/42">Apply</a>
          </div>
          <div class="card-content">
            <div class="media"><div class="media-content">
              <h2 class="title">Java Developer</h2>
            </div></div>
            <h3 class="company">Other Labs</h3>
            <p class="location">London</p>
            <a href="/jobs/43">View</a>
            <a href="/apply/43">Apply</a>
          </div>
        </div>
        """,
        "expected": [
            {
                "title": "Senior Python Developer",
                "company": "Example Labs",
                "location": "Remote",
                "apply_url": "/apply/42",
            }
        ],
        "source_precondition": "scraper.py:18-38: filter headings and extract the card fields",
    },
    {
        "name": "python_title_matching_is_case_insensitive",
        "html": """
        <div id="ResultsContainer">
          <div class="card-content">
            <div class="media"><div class="media-content">
              <h2 class="title">PYTHON Engineer</h2>
            </div></div>
            <h3 class="company">Example Labs</h3>
            <p class="location">Remote</p>
            <a href="/jobs/1">View</a>
            <a href="/apply/1">Apply</a>
          </div>
        </div>
        """,
        "expected": [
            {
                "title": "PYTHON Engineer",
                "company": "Example Labs",
                "location": "Remote",
                "apply_url": "/apply/1",
            }
        ],
        "source_precondition": 'scraper.py:19: lowercase the heading and match "python"',
    },
]


class ExtractPythonJobsTests(unittest.TestCase):
    def assert_case(self, case):
        actual = extract_python_jobs(case["html"])
        self.assertEqual(actual, case["expected"])

    def test_empty_results_container_is_the_smallest_supported_page(self):
        self.assert_case(CASES[0])

    def test_ordinary_page_returns_only_python_listing_fields(self):
        self.assert_case(CASES[1])

    def test_python_title_matching_is_case_insensitive(self):
        self.assert_case(CASES[2])


if __name__ == "__main__":
    unittest.main(verbosity=2)
