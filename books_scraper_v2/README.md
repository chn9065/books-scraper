# Books to Scrape Scraper v2

A polite, auto-paginating web scraper for [books.toscrape.com](https://books.toscrape.com/) — a public sandbox site built specifically for scraping practice. It crawls **every page** of the Books category and exports the results to **both CSV and JSON**.

## What it collects

For each book:

| Field | Example |
|-------|---------|
| title | *A Light in the Attic* |
| price | £51.77 |
| availability | In stock |
| stock | 20 (parsed count, or `null` if not shown) |
| rating | 3 (1–5, from the star class) |
| product_url | relative link to the product page |
| image_url | relative link to the thumbnail |

## Requirements

```bash
pip install requests beautifulsoup4
```

## Usage

```bash
python books_scraper.py
```

Runs the scraper and writes `books.csv` and `books.json` in the same folder.

## How it works

1. `requests` fetches each catalogue page (with a polite random 1–2s sleep between requests).
2. `beautifulsoup4` parses the HTML and pulls out each product card (`article.product_pod`).
3. The star rating is read from the `star-rating` class (`star-rating Three` → `3`).
4. The stock count is parsed from the availability text (`In stock (20)` → `20`).
5. It follows the `li.next a` link automatically, so it crawls **all 50 pages (1000 books)** without hard-coding a page count.
6. Results are written to CSV and JSON (UTF-8, non-ASCII preserved).

## Key techniques

- **Auto-pagination:** the next-page URL is derived from the site's own `li.next a` link and joined onto the catalogue root — no fixed page count.
- **Encoding fix:** the site serves UTF-8 but declares no charset, so `requests` defaults to latin-1 and mangles the pound sign (`Â£`). The script forces `resp.encoding = "utf-8"`.
- **Polite scraping:** a random 1–2s sleep between requests so we don't hammer the server.

## Notes

- **Legal:** this site is a scraping sandbox. For real sites, always respect the Terms of Service and `robots.txt`.

## Project structure

```
books_scraper.py   # the scraper (auto-paginates, CSV + JSON output)
books.csv          # generated output (gitignored)
books.json         # generated output (gitignored)
README.md
```
