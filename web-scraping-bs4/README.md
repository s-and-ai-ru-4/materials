# Beautiful Soup: Build a Web Scraper With Python

This repository contains `scraper.py`, which is the sample script built in the Real Python tutorial [Beautiful Soup: Build a Web Scraper With Python](https://realpython.com/beautiful-soup-web-scraper-python/).

## Installation and Setup

1. Create a Python virtual environment

```sh
$ python -m venv venv/
$ source venv/bin/activate
(venv) $
```

2. Install the requirements

```sh
(venv) $ python -m pip install -r requirements.txt
```

## Run the Scraper

Run the scraper script:

```sh
(venv) $ python scraper.py
```

You'll see the filtered and formatted Python job listings from the Fake Python job board printed to your console.

## Supported Page Boundaries

`extract_python_jobs(html)` parses the static HTML response for the configured
Fake Python job board. It supports pages with a `ResultsContainer` and listing
cards that contain a title, company, location, and an apply link in the second
`a` element. It returns dictionaries with those four values. A present but
empty results container is valid and returns an empty list.

| Input condition | Behavior | Source |
| --- | --- | --- |
| Empty `ResultsContainer` | Supported; returns `[]`. | `scraper.py:16, 18, 26-40` |
| Listing title containing `python` in any letter case | Supported; returns that listing's title, company, location, and second link URL. | `scraper.py:18-19, 27-38` |
| Listing title without `python` | Supported page content; that listing is skipped. | `scraper.py:18-19` |
| Missing container, missing card fields or link, arbitrary site markup, or content rendered only by JavaScript | Outside the supported contract; the scraper does not promise a result or a particular exception. | `scraper.py:15-19, 27-38, 44-45` |

The scraper does not follow pagination or accept a configurable site URL.
Network fetching remains in `main()`, while `extract_python_jobs()` can be
checked against local HTML without a network connection.

## About the Author

Martin Breuss - Email: martin@realpython.com

## License

Distributed under the MIT license. See ``LICENSE`` for more information.
