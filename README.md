# Books to Scrape Scraper

A small, polite web scraper that crawls [books.toscrape.com](https://books.toscrape.com/) — a public sandbox site built specifically for scraping practice — and exports book data to CSV.

## What it collects

For each book on the first 3 pages of the "Books" category:

| Field | Example |
|-------|---------|
| title | *A Light in the Attic* |
| price | £51.77 |
| availability | In stock (22) |
| rating | 3 |

## Requirements

```bash
pip install requests beautifulsoup4
```

## Usage

```bash
python books_scraper.py
```

Runs the scraper and writes `books.csv` in the same folder.

## How it works

1. `requests` fetches each category page.
2. `beautifulsoup4` parses the HTML and pulls out the product cards (`article.product_pod`).
3. Data is written to CSV with a UTF-8 header.

## Notes

- **Polite scraping:** a random 1–2s sleep between requests so we don't hammer the server.
- **Encoding fix:** the site serves UTF-8 but declares no charset, so `requests` defaults to latin-1 and mangles the pound sign (`Â£`). The script forces `resp.encoding = "utf-8"`.
- **Legal:** this site is a scraping sandbox. For real sites, always respect the Terms of Service and `robots.txt`.

## Project structure

```
books_scraper.py   # the scraper
books.csv          # generated output (gitignored)
.gitignore
README.md
```
