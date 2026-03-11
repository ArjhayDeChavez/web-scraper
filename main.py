import csv
import json
import time
import logging
from dataclasses import dataclass, asdict
from typing import Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

# ── Setup ──────────────────────────────────────────────────────────────────────

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; PythonScraper/1.0; "
        "+https://github.com/your-repo)"
    )
}

# ── Data model ─────────────────────────────────────────────────────────────────

@dataclass
class JobPosting:
    title: str
    company: str
    location: str
    date: str
    apply_url: str


# ── Core scraper ───────────────────────────────────────────────────────────────

class WebScraper:
    def __init__(
        self,
        base_url: str,
        delay: float = 1.0,
        timeout: int = 10,
        max_retries: int = 3,
    ):
        self.base_url = base_url
        self.delay = delay          # seconds between requests (be polite!)
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

    # ── HTTP ───────────────────────────────────────────────────────────────────

    def fetch(self, url: str) -> Optional[str]:
        """Fetch a URL and return HTML, or None on failure."""
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()
                log.info(f"Fetched {url} ({response.status_code})")
                return response.text
            except requests.RequestException as exc:
                log.warning(f"Attempt {attempt}/{self.max_retries} failed for {url}: {exc}")
                if attempt < self.max_retries:
                    time.sleep(self.delay * attempt)  # back off
        return None

    # ── Parsing ────────────────────────────────────────────────────────────────

    def parse(self, html: str, url: str) -> list[JobPosting]:
        """Extract job postings from a page."""
        soup = BeautifulSoup(html, "html.parser")
        jobs = []

        # Find all job cards
        for card in soup.find_all("div", class_="card-content"):
            title_elem = card.find("h2")
            title = title_elem.get_text(strip=True) if title_elem else ""

            company_elem = card.find("h3")
            company = company_elem.get_text(strip=True) if company_elem else ""

            location_elem = card.find_all("p")[0] if card.find_all("p") else None
            location = location_elem.get_text(strip=True) if location_elem else ""

            date_elem = card.find_all("p")[1] if len(card.find_all("p")) > 1 else None
            date = date_elem.get_text(strip=True) if date_elem else ""

            apply_link = card.find("a", string="Apply")
            apply_url = urljoin(url, apply_link["href"]) if apply_link and apply_link.get("href") else ""

            jobs.append(JobPosting(
                title=title,
                company=company,
                location=location,
                date=date,
                apply_url=apply_url
            ))

        return jobs

    # ── Crawl multiple pages ───────────────────────────────────────────────────

    def scrape_urls(self, urls: list[str]) -> list[JobPosting]:
        results = []
        for url in urls:
            html = self.fetch(url)
            if html:
                jobs = self.parse(html, url)
                results.extend(jobs)
            time.sleep(self.delay)
        return results

    def crawl(self, start_url: str, max_pages: int = 10) -> list[JobPosting]:
        """
        Simple BFS crawler starting from start_url.
        Stays within the same domain and stops at max_pages.
        """
        visited: set[str] = set()
        queue = [start_url]
        results = []

        while queue and len(visited) < max_pages:
            url = queue.pop(0)
            if url in visited:
                continue

            html = self.fetch(url)
            if not html:
                continue

            visited.add(url)
            jobs = self.parse(html, url)
            results.extend(jobs)

            # For job sites, we might not need to crawl links, but if we do:
            # for job in jobs:
            #     if job.apply_url not in visited:
            #         queue.append(job.apply_url)

            time.sleep(self.delay)

        log.info(f"Crawled {len(visited)} pages, found {len(results)} jobs.")
        return results

    # ── Export ─────────────────────────────────────────────────────────────────

    @staticmethod
    def save_csv(jobs: list[JobPosting], path: str) -> None:
        if not jobs:
            log.warning("No jobs to save.")
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=asdict(jobs[0]).keys())
            writer.writeheader()
            for job in jobs:
                writer.writerow(asdict(job))
        log.info(f"Saved {len(jobs)} jobs → {path}")

    @staticmethod
    def save_json(jobs: list[JobPosting], path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump([asdict(j) for j in jobs], f, indent=2, ensure_ascii=False)
        log.info(f"Saved {len(jobs)} jobs → {path}")


# ── Example usage ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    TARGET = "https://realpython.github.io/fake-jobs/"   # fake job postings for testing

    scraper = WebScraper(base_url=TARGET, delay=1.0)

    # Scrape the main jobs page
    jobs = scraper.scrape_urls([TARGET])

    # Save results
    scraper.save_json(jobs, "jobs.json")
    scraper.save_csv(jobs, "jobs.csv")

    # Quick preview
    for job in jobs[:5]:  # show first 5
        print(f"\n{'='*60}")
        print(f"Title:   {job.title}")
        print(f"Company: {job.company}")
        print(f"Location: {job.location}")
        print(f"Date:    {job.date}")
        print(f"Apply:   {job.apply_url}")

