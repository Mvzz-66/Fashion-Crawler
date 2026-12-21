# Fashion-Crawler

A personal tool for searching second-hand fashion listings across multiple marketplaces, with the goal of quickly identifying good deals and estimating potential resale profits.

> Personal, non-commercial project designed for individual use and local execution.

The full plan (architecture, database schema, algorithms, roadmap and risks) is in [docs/PLAN.md](docs/PLAN.md).

## Objectives

- Search for items by brand, size, and price range across multiple platforms.
- Open the original listing directly through its URL.
- Compare listing prices against market prices (active and sold listings).
- Estimate potential resale profit margins.
- Track items of interest over time.

## Project Status

| Platform | Status |
|---|---|
| Grailed | Search and `parse()` working, tested on active listings |
| Vinted | Not implemented |
| Mercari JP | Not implemented |
| The RealReal, Vestiaire Collective | Out of scope (no public API, strong anti-bot protections) |

Margins are calculated in EUR for resale on **Vinted Italy**.

Grailed still needs to be tested against **sold listings** (fields such as `sold`, `sold_at`, and `sold_price`), which will be necessary for accurate market price comparisons.

## How It Works

Each platform has its own *adapter*, which retrieves raw data and transforms it into a common `Listing` object. The rest of the application works exclusively with `Listing`, meaning that adding a new platform only requires implementing a new adapter.

```text
Raw platform response → parse() → Listing
```

### `Listing` Fields

| Field | Description |
|---|---|
| `platform` | Source platform (e.g. `grailed`) |
| `external_id` | Listing ID on the platform |
| `url` | Direct link to the original listing |
| `title` | Listing title |
| `brand_raw` | Brand name as provided in the listing |
| `price` | Price (`Decimal`), excluding shipping |
| `currency` | Currency (Grailed: USD) |
| `size_raw` | Original size value |
| `condition_raw` | Original condition (e.g. `is_new`, `is_gently_used`) |
| `image_url` | Cover image URL |
| `status` | `active` or `sold` |
| `fetched_at` | Date and time (UTC) when the data was retrieved |

## Repository Structure

```text
Fashion-Crawler/
├── pytest.ini
├── requirements.txt
├── docs/
│   └── PLAN.md               # Project plan
├── samples/                  # Saved real responses used for testing
│   ├── grailed_hit.json      # Fixed sample used by the test
│   └── grailed_search.json   # Output of the last live search
├── scripts/                  # Manual scripts (Algolia), run directly
├── src/
│   ├── __init__.py
│   ├── models.py             # Listing dataclass
│   ├── db/
│   │   └── schema.sql        # SQLite schema
│   └── adapters/
│       ├── __init__.py
│       ├── base.py           # BaseAdapter interface
│       └── grailed.py        # parse_hit() and parse() for Grailed
└── tests/
    └── test_grailed.py
```

## Requirements

- Python 3.10 or higher
- `pytest` for testing; `httpx` and `python-dotenv` for the scripts that make live requests

```bash
pip install -r requirements.txt
```

## Usage

Always run commands from the repository root.

Run the tests:

```bash
python -m pytest
```

Test parsing against a saved sample:

```bash
python -c "import json; from src.adapters.grailed import parse; data = json.load(open('samples/grailed_hit.json', encoding='utf-8')); [print(l) for l in parse(data)]"
```

Run a project module (use dots instead of slashes, without the `.py` extension):

```bash
python -m src.adapters.grailed
```

Run a live Grailed search (requires a valid key in `.env`; overwrites `samples/grailed_search.json` only if the request succeeds):

```bash
python scripts/statusAlgoliaCheck.py "rick owens"
```

## Grailed Notes

- Search requests are sent through the Algolia endpoint used by the website.
- The API key copied from the browser **expires after approximately one hour**. It needs to be regenerated, potentially through an automated Playwright workflow.
- Listings are located in `data["results"][0]["hits"]`.
- The listing ID is `objectID` (string), and the URL follows this format: `https://www.grailed.com/listings/<id>`.

## Roadmap

Details and completion criteria are in [docs/PLAN.md](docs/PLAN.md#7-development-roadmap).

- **P0** Cleanup: `.gitignore`, `.env` out of git, `base.py` imports, `requirements.txt`
- **P1** Grailed MVP: fetching in `src/`, automatic key renewal, sold listings, SQLite, CLI
- **P2** Market price and margin (resale on Vinted)
- **P3** Streamlit interface with filters and sorting
- **P4–P6** Vinted, Mercari JP, watchlist and price history

## Important Notes

The project retrieves data from endpoints that are not officially documented and may change without notice. It should be used with low request volumes for personal purposes and in compliance with each platform's Terms of Service.
