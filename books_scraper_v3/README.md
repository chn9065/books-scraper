# Login-Required Scraper (v3)

A scraper for [quotes.toscrape.com](http://quotes.toscrape.com/) — a public
sandbox site that **requires a login** before you can see its content. It
demonstrates the session + CSRF-token + form-POST pattern that real
"logged-in" scrapers need.

## What it collects

For each quote:

| Field | Example |
|-------|---------|
| text | *"It is our choices, Harry, that show what we truly are..."* |
| author | J.K. Rowling |
| tags | `abilities, choices` |

## Requirements

```bash
pip install requests beautifulsoup4
```

## Usage

```bash
python books_scraper.py
```

Logs in, then writes `quotes.csv` and `quotes.json` in the same folder.

## How it works

1. **`requests.Session()`** keeps cookies across requests so the login
   persists.
2. `GET /login` fetches the login page and pulls the **CSRF token** out of
   the form (`<input name="csrf_token">`).
3. `POST /login` submits `username`, `password`, and `csrf_token`. The site
   redirects back to `/` once authenticated.
4. `GET /` on the authenticated session returns the quotes, which are parsed
   from `.quote` cards.
5. Results are written to CSV and JSON (UTF-8, non-ASCII preserved).

## Key techniques

- **Session handling:** a `Session` object carries cookies automatically —
  without it, the login would be lost on the next request.
- **CSRF token:** the token is read from the live form and sent back with the
  POST. Hard-coding it would break as soon as the site rotates it.
- **Polite scraping:** a random 1–2s sleep between requests.
- **Encoding fix:** the site serves UTF-8 with no charset declared, so
  `resp.encoding = "utf-8"` is set explicitly.

## Notes

- The sandbox accepts **any** username/password. Swap `USERNAME` / `PASSWORD`
  at the top of the script for a real site's credentials.
- **Legal:** this is a scraping sandbox. For real sites, always respect the
  Terms of Service and `robots.txt`.

## Project structure

```
books_scraper.py   # the scraper (login + scrape, CSV + JSON output)
quotes.csv         # generated output (gitignored)
quotes.json        # generated output (gitignored)
README.md
```
