# Books Scraper — Robust, Legal Anti-Bot Handling

A small, well-documented scraper that demonstrates **legal** techniques for
handling sites that employ anti-automation measures. It scrapes
[books.toscrape.com](http://books.toscrape.com/) — a real, legal dataset that
explicitly invites scraping — and shows how to behave like a polite browser
instead of a hammer.

> **Scope note:** This project demonstrates *compliant* anti-bot handling only.
> It does **not** bypass captchas, login walls, or any access control. Bypassing
> those would violate the site's Terms of Service and is intentionally out of
> scope.

## What it does

1. **Browser-level request headers** — sends a realistic `User-Agent`,
   `Accept`, `Accept-Language`, `Connection`, and `Referer` so requests look
   like a real browser rather than a scripted bot.
2. **User-Agent rotation** — cycles through a small pool of real desktop
   browser strings (at most once per second) so traffic doesn't look frantic.
3. **Retry with exponential backoff + jitter** — on `429` (rate limited) and
   `5xx` / connection errors, it waits and retries with increasing delays.
4. **Polite rate limiting** — a minimum delay between requests to stay
   server-friendly.
5. **Pagination** — walks through the catalogue pages and collects book data.
6. **Export** — writes the results to both CSV and JSON.

## Install

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Scrape the first 3 listing pages -> output/books.csv + output/books.json
python scraper.py

# Scrape only the first 2 pages
python scraper.py --pages 2

# Change the output directory
python scraper.py --out data
```

## Demo mode (proves the retry/backoff logic)

The live site rarely returns `429`/`5xx`, so a built-in demo drives the client
against [httpbin.org](https://httpbin.org)'s `/status/429` and `/status/500`
endpoints, which return those codes on purpose:

```bash
python scraper.py --demo
```

You'll see the client back off and retry on a `429`, and correctly give up after
exhausting retries on a persistent `500`.

## Data model

Each book is captured as:

| Field         | Description                          |
| ------------- | ------------------------------------ |
| `title`       | Book title                         |
| `price`       | Price on the product page          |
| `availability`| In-stock / out-of-stock status     |
| `url`         | Product page URL                   |

## Project layout

```
scraper.py        # the scraper + demo
requirements.txt  # dependencies
.gitignore        # ignores output/ and Python caches
```

## Ethics & legality

- Scrapes only sites that permit it (books.toscrape.com).
- Respects rate limits with delays and backoff.
- Never attempts to defeat captchas, solve challenges, or bypass auth.
- Use scraped data responsibly and check each target site's `robots.txt` and
  Terms of Service.
