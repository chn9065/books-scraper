"""
Books to Scrape scraper - practice project.
Scrapes book data (title, price, availability, rating) from
https://books.toscrape.com/ (a public scraping sandbox) and saves to CSV.

Legal note: This site is built specifically for scraping practice.
Always respect a real site's Terms of Service and robots.txt.

Requirements: pip install requests beautifulsoup4
"""

import csv
import time
import random
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/"
PAGE_COUNT = 3  # how many category pages to scrape
OUTPUT = Path("books.csv")
HEADERS = {"User-Agent": "Mozilla/5.0 (practice scraper)"}


def parse_rating(star_div):
    """Convert 'star-rating Three' -> '3 stars'."""
    if not star_div:
        return "N/A"
    classes = star_div.get("class", [])
    word = [c for c in classes if c != "star-rating"]
    return {
        "One": "1", "Two": "2", "Three": "3",
        "Four": "4", "Five": "5",
    }.get(word[0], "N/A") if word else "N/A"


def scrape_page(session, url):
    resp = session.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    # Site serves UTF-8 but declares no charset; requests defaults to latin-1,
    # which mangles the pound sign (Â£). Force the correct encoding.
    resp.encoding = "utf-8"
    soup = BeautifulSoup(resp.text, "html.parser")
    books = []
    for product in soup.select("article.product_pod"):
        title = product.select_one("h3 a").get("title", "").strip()
        price = product.select_one(".price_color").get_text(strip=True)
        availability = product.select_one(".availability").get_text(strip=True)
        rating = parse_rating(product.select_one(".star-rating"))
        books.append({
            "title": title,
            "price": price,
            "availability": availability,
            "rating": rating,
        })
    return books


def main():
    session = requests.Session()
    session.headers.update(HEADERS)

    all_books = []
    for page in range(1, PAGE_COUNT + 1):
        url = f"{BASE_URL}catalogue/category/books_1/page-{page}.html"
        try:
            books = scrape_page(session, url)
        except Exception as e:
            print(f"[page {page}] error: {e}")
            continue
        all_books.extend(books)
        print(f"[page {page}] scraped {len(books)} books")
        time.sleep(random.uniform(1, 2))  # be polite, don't hammer the server

    if all_books:
        with OUTPUT.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["title", "price", "availability", "rating"])
            writer.writeheader()
            writer.writerows(all_books)
        print(f"\nDone! {len(all_books)} books saved to {OUTPUT}")
    else:
        print("No books scraped. Check your connection.")


if __name__ == "__main__":
    main()
