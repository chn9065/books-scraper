"""
Login-required scraper for http://quotes.toscrape.com/

A public sandbox site that requires a login form submission before you can
see the quotes. Demonstrates the session + CSRF-token + form-POST pattern
that real "logged-in" scrapers need.

Run:
    python books_scraper.py

Writes:
    quotes.csv
    quotes.json
in this same folder.
"""

import json
import random
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "http://quotes.toscrape.com/"
OUTPUT = Path(__file__).parent
HEADERS = {"User-Agent": "Mozilla/5.0 (practice scraper)"}

# The sandbox accepts any username/password, but the pattern is what matters:
# a real scraper would use real credentials here.
USERNAME = "practice_user"
PASSWORD = "practice_password"


def login(session: requests.Session) -> bool:
    """Log in via the site's form, carrying the CSRF token in the session."""
    resp = session.get(BASE_URL + "login", timeout=15, headers=HEADERS)
    resp.encoding = "utf-8"
    soup = BeautifulSoup(resp.text, "html.parser")

    form = soup.select_one("form")
    if not form:
        print("No login form found — the page structure may have changed.")
        return False

    # Pull the CSRF token out of the form and send it back with the POST.
    csrf_input = form.select_one("input[name=csrf_token]")
    csrf_token = csrf_input.get("value") if csrf_input else None

    payload = {
        "username": USERNAME,
        "password": PASSWORD,
        "csrf_token": csrf_token,
    }
    resp = session.post(BASE_URL + "login", data=payload, timeout=15,
                        headers=HEADERS, allow_redirects=True)
    resp.encoding = "utf-8"

    # We expect to be redirected to the home page after a successful login.
    return resp.status_code == 200 and resp.url == BASE_URL


def scrape_quotes(session: requests.Session) -> list[dict]:
    """Scrape the authenticated quotes page."""
    resp = session.get(BASE_URL, timeout=15, headers=HEADERS)
    resp.encoding = "utf-8"
    soup = BeautifulSoup(resp.text, "html.parser")

    books = []
    for quote in soup.select(".quote"):
        text = quote.select_one(".text").get_text(strip=True)
        author = quote.select_one(".author").get_text(strip=True)
        tags = [t.get_text(strip=True) for t in quote.select(".tags a.tag")]
        books.append({
            "text": text,
            "author": author,
            "tags": tags,
        })
    return books


def main() -> None:
    session = requests.Session()

    print("Logging in...")
    if not login(session):
        print("Login failed. Aborting.")
        return
    print("Login OK.")

    time.sleep(random.uniform(1, 2))  # polite scrape

    quotes = scrape_quotes(session)
    print(f"Scraped {len(quotes)} quotes.")

    csv_path = OUTPUT / "quotes.csv"
    json_path = OUTPUT / "quotes.json"

    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        f.write("text,author,tags\n")
        for q in quotes:
            f.write(f"{q['text']},{q['author']},{','.join(q['tags'])}\n")

    with json_path.open("w", encoding="utf-8") as f:
        json.dump(quotes, f, ensure_ascii=False, indent=2)

    print(f"Wrote {len(quotes)} quotes to {csv_path.name} and {json_path.name}.")


if __name__ == "__main__":
    main()
