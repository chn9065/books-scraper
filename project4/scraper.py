#!/usr/bin/env python3
"""
Robust web scraper that demonstrates LEGAL anti-bot handling.

This is a portfolio piece showing how to scrape responsibly against sites
that employ anti-automation measures (429 rate-limit, 5xx errors, connection
drops). It does NOT bypass captchas or any access control.

Techniques demonstrated:
  1. Browser-level request headers (User-Agent, Accept, Accept-Language).
  2. User-Agent rotation across a small pool.
  3. Retry with exponential backoff + jitter on 429/5xx / connection errors.
  4. polite rate limiting (min delay between requests).
  5. Pagination over a real, legal dataset (books.toscrape.com).
  6. Export to CSV + JSON.

A built-in --demo mode proves the retry/backoff logic against httpbin.org's
/status/429 and /status/500 endpoints, which return those codes on purpose.

Usage:
  python scraper.py                 # scrape books.toscrape.com -> output/
  python scraper.py --demo          # prove retry/backoff on httpbin 429/500
  python scraper.py --pages 2       # scrape only the first 2 pages
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import requests

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

BASE_URL = "http://books.toscrape.com"
CATALOGUE_LIST = f"{BASE_URL}/catalogue/page-1.html"

# A small pool of realistic desktop User-Agents. Rotating them makes automated
# traffic look less like a single scripted bot. These are real browser strings,
# not "python-requests" or "Scrapy/2.5" which are dead giveaways.
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) "
    "Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
]

# Status codes that mean "try again later" rather than "give up".
RETRYABLE_STATUS = {429, 500, 502, 503, 504}

# How long to wait between requests (seconds). Keep it human-scale: polite,
# not a hammer.
MIN_REQUEST_DELAY = 1.0


# --------------------------------------------------------------------------- #
# Data model
# --------------------------------------------------------------------------- #

@dataclass
class Book:
    title: str
    price: str
    availability: str
    url: str


# --------------------------------------------------------------------------- #
# The robust client
# --------------------------------------------------------------------------- #

class RobustClient:
    """A requests.Session wrapper that handles anti-bot responses gracefully."""

    def __init__(
        self,
        min_delay: float = MIN_REQUEST_DELAY,
        max_retries: int = 5,
        backoff_factor: float = 1.2,
    ) -> None:
        self.min_delay = min_delay
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.session = requests.Session()
        self._last_ua_switch = 0.0
        self._current_ua = random.choice(USER_AGENTS)

    def _build_headers(self) -> dict:
        # Rotate the User-Agent at most once per second so we don't look
        # frantic. Everything else stays browser-like.
        if time.monotonic() - self._last_ua_switch > 1.0:
            self._last_ua_switch = time.monotonic()
            self._current_ua = random.choice(USER_AGENTS)
        return {
            "User-Agent": self._current_ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Connection": "keep-alive",
            "Referer": BASE_URL + "/",
        }

    def _sleep(self, seconds: float) -> None:
        print(f"    zzz sleeping {seconds:.1f}s ...")
        time.sleep(seconds)

    def get(self, url: str) -> requests.Response:
        """GET with UA rotation, polite delay, and exponential-backoff retries."""
        delay = self.min_delay
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = self.session.get(url, headers=self._build_headers(), timeout=20)
            except requests.RequestException as exc:
                # Connection reset / timeout / DNS — transient, retry.
                print(f"    [attempt {attempt}] connection error: {exc}")
            else:
                if resp.status_code in RETRYABLE_STATUS:
                    print(
                        f"    [attempt {attempt}] HTTP {resp.status_code} "
                        f"({resp.reason}) — backing off"
                    )
                else:
                    return resp  # 200 (or any non-retryable code)

            # Compute next delay: exponential backoff with jitter.
            delay = min(delay * self.backoff_factor, 60.0)
            jitter = random.uniform(0, min(2.0, delay))
            self.sleep(delay + jitter)
            if attempt < self.max_retries:
                print(f"    retrying in {delay + jitter:.1f}s")

        raise RuntimeError(
            f"Failed after {self.max_retries} retries for {url} "
            f"(last status: {resp.status_code})"
        )

    def sleep(self, seconds: float) -> None:  # thin wrapper for easy testing
        self._sleep(seconds)


# --------------------------------------------------------------------------- #
# Parsing
# --------------------------------------------------------------------------- #

def parse_list_page(html: str) -> list[Book]:
    """Extract book links + titles from a category listing page."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    books: list[Book] = []
    for item in soup.select("article.product_pod"):
        link = item.select_one("h3 a")
        title = link.get("title", "").strip() if link else ""
        href = link.get("href", "") if link else ""
        url = BASE_URL + "/" + href if href else ""
        books.append(Book(title=title, price="?", availability="?", url=url))
    return books


def fetch_book_details(client: RobustClient, book: Book) -> Book:
    """Fill in price + availability from the product page."""
    if not book.url:
        return book
    html = client.get(book.url).text
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    book.price = (soup.select_one(".price_color").get_text(strip=True)
                  if soup.select_one(".price_color") else "?")
    book.availability = (
        soup.select_one(".availability.in-stock").get_text(strip=True)
        if soup.select_one(".availability.in-stock")
        else "?"
    )
    return book


def next_page_url(html: str) -> str | None:
    """Follow the 'next' pagination link, if present."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    link = soup.select_one("li.next a")
    if not link or not link.get("href"):
        return None
    href = link["href"]
    if href.startswith("/"):
        return BASE_URL + href
    if href.startswith("page-"):
        # e.g. "page-2.html" relative to the catalogue dir
        return f"{BASE_URL}/catalogue/{href}"
    # relative link like "../index.html" or "page-3.html"
    return f"{BASE_URL}/catalogue/{href}"


# --------------------------------------------------------------------------- #
# Orchestration
# --------------------------------------------------------------------------- #

def scrape_books(pages: int) -> list[Book]:
    client = RobustClient()
    all_books: list[Book] = []
    url = CATALOGUE_LIST

    for page in range(1, pages + 1):
        print(f"\n=== Page {page}: {url} ===")
        resp = client.get(url)
        if resp.status_code != 200:
            raise RuntimeError(f"Unexpected status {resp.status_code}")

        books = parse_list_page(resp.text)
        print(f"  found {len(books)} books on listing page")

        for book in books:
            book = fetch_book_details(client, book)
            all_books.append(book)
            print(f"  ✓ {book.title} — {book.price} ({book.availability})")

        url = next_page_url(resp.text)
        if not url:
            print("  no more pages")
            break
        client.sleep(MIN_REQUEST_DELAY)  # polite pause between pages

    return all_books


def export(books: list[Book], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "books.csv"
    json_path = out_dir / "books.json"

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["title", "price", "availability", "url"])
        w.writeheader()
        for b in books:
            w.writerow(b.__dict__)

    with json_path.open("w", encoding="utf-8") as f:
        json.dump([b.__dict__ for b in books], f, ensure_ascii=False, indent=2)

    print(f"\nExported {len(books)} books -> {csv_path} and {json_path}")
    return csv_path


# --------------------------------------------------------------------------- #
# Demo mode: prove retry/backoff against real anti-bot responses
# --------------------------------------------------------------------------- #

def run_demo() -> None:
    """Hit httpbin's purpose-built 429/500 endpoints to show backoff working."""
    print("DEMO: proving retry/backoff against real 429/500 responses\n")
    client = RobustClient(min_delay=0.2, max_retries=3, backoff_factor=2.0)

    # 1) A 500 that we expect to keep failing on (httpbin always returns 500).
    print("[1] GET /status/500 (always fails — should exhaust retries):")
    try:
        client.get("https://httpbin.org/status/500")
    except RuntimeError as exc:
        print(f"    -> correctly gave up: {exc}")

    # 2) A 429 that we simulate clearing after a couple of retries.
    #    httpbin doesn't auto-clear 429, so we just show the backoff timing
    #    against a single 429 and confirm the client waited and retried.
    print("\n[2] GET /status/429 (rate-limited — show backoff + retry):")
    start = time.monotonic()
    try:
        client.get("https://httpbin.org/status/429")
    except RuntimeError as exc:
        elapsed = time.monotonic() - start
        print(f"    -> gave up after {elapsed:.1f}s of backoff: {exc}")


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=int, default=3,
                        help="how many listing pages to scrape (default: 3)")
    parser.add_argument("--demo", action="store_true",
                        help="run the anti-bot retry demo instead of scraping")
    parser.add_argument("--out", default="output",
                        help="output directory for CSV/JSON (default: output)")
    args = parser.parse_args()

    if args.demo:
        run_demo()
        return

    books = scrape_books(args.pages)
    export(books, Path(args.out))


if __name__ == "__main__":
    main()
