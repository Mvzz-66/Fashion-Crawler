# Fashion-Crawler

A personal tool for searching second-hand fashion listings across multiple marketplaces, with the goal of quickly identifying good deals and estimating potential resale profits.

> Personal, non-commercial project designed for individual use and local execution.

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
| The RealReal, Vestiaire Collective | Postponed |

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
├── samples/                  # Saved real responses used for testing
│   └── grailed_hit.json
├── scripts/                  # Payload exploration scripts
├── src/
│   ├── __init__.py
│   ├── models.py             # Listing dataclass
│   └── adapters/
│       ├── __init__.py
│       └── grailed.py        # parse_hit() and parse() for Grailed
└── tests/
    └── test_grailed.py
```

## Requirements

- Python 3.10 or higher
- `pytest` for testing

```bash
pip install pytest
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

## Grailed Notes

- Search requests are sent through the Algolia endpoint used by the website.
- The API key copied from the browser **expires after approximately one hour**. It needs to be regenerated, potentially through an automated Playwright workflow.
- Listings are located in `data["results"][0]["hits"]`.
- The listing ID is `objectID` (string), and the URL follows this format: `https://www.grailed.com/listings/<id>`.

## Roadmap

1. Verify the fields available on sold Grailed listings and add the corresponding tests.
2. Implement automatic Algolia API key regeneration.
3. Store listings locally using SQLite.
4. Implement adapters for Vinted and Mercari JP.
5. Develop market price evaluation and resale margin calculations.
6. Implement filters for brand, size, and price.
7. Build a web application, with potential mobile access in the future.

## Important Notes

The project retrieves data from endpoints that are not officially documented and may change without notice. It should be used with low request volumes for personal purposes and in compliance with each platform's Terms of Service.
