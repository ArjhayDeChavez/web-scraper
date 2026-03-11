# Web Scraper

A flexible web scraper built with Python, requests, and BeautifulSoup. Currently configured to scrape job postings from fake job sites for testing purposes.

## Features

- Polite scraping with configurable delays and retries
- Support for scraping specific URLs or crawling within a domain
- Export results to JSON and CSV formats
- Configurable data models for different types of content

## Usage

Run the scraper:

```bash
python main.py
```

This will scrape job postings from https://realpython.github.io/fake-jobs/ and save them to `jobs.json` and `jobs.csv`.

## Customization

To scrape different sites, modify the `JobPosting` dataclass and the `parse` method in `main.py` to match the target site's structure.