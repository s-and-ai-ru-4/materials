import requests
from bs4 import BeautifulSoup

URL = "https://realpython.github.io/fake-jobs/"


def extract_python_jobs(html):
    """Extract Python job details from the tutorial site's static HTML.

    The supported page has a ``ResultsContainer`` and listing cards with a
    title, company, location, and a second link for applying. An empty results
    container is supported and returns an empty list. Other page structures
    are outside this scraper's contract.
    """
    soup = BeautifulSoup(html, "html.parser")
    results = soup.find(id="ResultsContainer")

    python_jobs = results.find_all(
        "h2", string=lambda text: "python" in text.lower()
    )

    python_job_cards = [
        h2_element.parent.parent.parent for h2_element in python_jobs
    ]

    jobs = []
    for job_card in python_job_cards:
        title_element = job_card.find("h2", class_="title")
        company_element = job_card.find("h3", class_="company")
        location_element = job_card.find("p", class_="location")
        link_url = job_card.find_all("a")[1]["href"]
        jobs.append(
            {
                "title": title_element.text.strip(),
                "company": company_element.text.strip(),
                "location": location_element.text.strip(),
                "apply_url": link_url,
            }
        )
    return jobs


def main():
    page = requests.get(URL)
    for job in extract_python_jobs(page.content):
        print(job["title"])
        print(job["company"])
        print(job["location"])
        print(f"Apply here: {job['apply_url']}\n")


if __name__ == "__main__":
    main()
