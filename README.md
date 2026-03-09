# Greenhouse Job Scraper + Autofill

Python application that:
1. Scrapes jobs from Greenhouse boards
2. Filters for `databricks`, `python`, or `data engineer` (customizable with required/excluded keywords)
3. Stores results in SQLite
4. Opens matching application pages in Playwright
5. Autofills email and resume upload fields

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

## Usage

```bash
python main.py --boards databricks stripe --email you@example.com --resume C:\path\to\resume.pdf --db-path jobs.db
```

You can also pass Greenhouse board URLs:

```bash
python main.py --boards https://boards.greenhouse.io/databricks --email you@example.com --resume C:\resume.pdf
```

## Useful Flags

- `--keywords databricks python "data engineer"` Broad keywords.
- `--required-keywords python airflow sql` Require all listed skills/terms.
- `--exclude-keywords senior principal staff manager` Exclude titles/roles you do not want.
- `--min-keyword-matches 2` Require at least N broad keyword matches.
- `--skip-autofill` Only scrape/filter/store.
- `--headless` Run browser invisibly.
- `--db-path path\to\jobs.db` Choose SQLite location.
- `--email` and `--resume` are required unless `--skip-autofill` is used.

Example: broaden search while keeping experience-fit

```bash
python main.py --boards databricks stripe snowflake ^
  --keywords data python etl analytics warehouse spark airflow ^
  --required-keywords python sql ^
  --exclude-keywords principal manager internship ^
  --min-keyword-matches 2 ^
  --skip-autofill
```

## SQLite Schema

Jobs are stored in a `jobs` table with:
- board token + greenhouse id (unique key)
- title, location, url, description content
- updated timestamp from Greenhouse
- matched keywords
- `is_match` flag
- first and last seen timestamps

## Notes

- This script does not submit applications; it only pre-fills fields.
- Greenhouse application DOM varies by company. The autofill logic uses common selectors and may need site-specific selector tuning.
