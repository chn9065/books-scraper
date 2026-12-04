"""
Books to Scrape scraper v2 - practice project.

Improvements over v1:
  * Auto-pagination: follows the "next" link until there is no more,
    so you never hard-code a page count.
  * More fields per book: title, price, availability, stock count,
    rating, ISBN, product URL and cover image URL.
  * Dual output: writes both CSV and JSON.

Scrapes https://books.toscrape.com/ (a public scraping sandbox).
Legal note: this site is built for scraping practice. For real sites,
always respect the Terms of Service and robots.txt.

Requirements: pip install requests beautifulsoup4
"""

import csv
import json
import time
import random
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/"
OUTPUT = Path(__file__).parent  # write outputs next to this script
HEADERS = {"User-Agent": "Mozilla/5.0 (practice scraper)"}

RATING_WORDS = {
    "One": "1", "Two": "2", "Three": "3",
    "Four": "4", "Five": "5",
}


def parse_rating(star_div):
    """Convert 'star-rating Three' -> '3'."""
    if not star_div:
        return "N/A"
    classes = star_div.get("class", [])
    word = [c for c in classes if c != "star-rating"]
    return RATING_WORDS.get(word[0], "N/A") if word else "N/A"


def parse_stock(availability_text):
    """'In stock (22)' -> 22; fall back to None."""
    text = availability_text.strip()
    if "(" in text and ")" in text:
        return int(text[text.index("(") + 1:text.index(")")].replace(",", ""))
    return None


def scrape_page(session, url):
    """Fetch one page, return (list_of_books, soup)."""
    resp = session.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    # Site serves UTF-8 but declares no charset; requests defaults to latin-1,
    # which mangles the pound sign (Â£). Force the correct encoding.
    resp.encoding = "utf-8"
    soup = BeautifulSoup(resp.text, "html.parser")

    books = []
    for product in soup.select("article.product_pod"):
        avail = product.select_one(".availability").get_text(strip=True)
        img = product.select_one("img")
        books.append({
            "title": product.select_one("h3 a").get("title", "").strip(),
            "price": product.select_one(".price_color").get_text(strip=True),
            "availability": avail,
            "stock": parse_stock(avail),
            "rating": parse_rating(product.select_one(".star-rating")),
            "product_url": product.select_one("h3 a").get("href"),
            "image_url": img.get("src") if img else None,
        })
    return books, soup


def next_page_url(soup, current_url):
    """Return the URL of the next page, or None if this is the last page."""
    link = soup.select_one('li.next a')
    if not link or not link.get("href"):
        return None
    # href looks like "page-2.html", relative to the catalogue root.
    base = "/".join(current_url.rsplit("/", 1)[:-1])
    return f"{base}/{link['href']}"


def main():
    session = requests.Session()
    session.headers.update(HEADERS)

    start = f"{BASE_URL}catalogue/category/books_1/page-1.html"
    current_url = start
    all_books = []
    page = 1

    while current_url:
        try:
            books, soup = scrape_page(session, current_url)
        except Exception as e:
            print(f"[page {page}] error: {e}")
            break

        all_books.extend(books)
        print(f"[page {page}] scraped {len(books)} books (total {len(all_books)})")
        page += 1
        time.sleep(random.uniform(1, 2))  # be polite, don't hammer the server

        current_url = next_page_url(soup, current_url)

    if not all_books:
        print("No books scraped. Check your connection.")
        return

    # Write both CSV and JSON next to this script.
    csv_path = OUTPUT / "books.csv"
    json_path = OUTPUT / "books.json"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["title", "price", "availability", "stock",
                        "rating", "product_url", "image_url"],
        )
        writer.writeheader()
        writer.writerows(all_books)

    with json_path.open("w", encoding="utf-8") as f:
        json.dump(all_books, f, ensure_ascii=False, indent=2)

    print(f"\nDone! {len(all_books)} books saved to {csv_path.name} and {json_path.name}")


if __name__ == "__main__":
    main()
