# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Personal, local-only tool that searches second-hand fashion marketplaces to judge whether a price is good and estimate resale margin. Python 3.10+. The README is in Italian and holds the status table and roadmap. Only Grailed is implemented; Vinted and Mercari JP are planned.

`docs/PLAN.md` is the source of truth for scope, design (schema, pricing and margin formulas, `config/costs.toml`) and the phased roadmap. Check it before adding features, and keep it in sync when a design decision changes.

## Commands

Run everything from the repository root: sample paths are relative and imports use the `src.` package prefix.

```bash
pip install pytest httpx python-dotenv     # no requirements file; httpx/dotenv are only used by the live scripts

python -m pytest                                     # all tests
python -m pytest tests/test_grailed.py::test_parse   # single test
python -m src.adapters.grailed                       # parse samples/grailed_hit.json and print the listings
```

No linter or build step is configured.

Some files in `tests/` are manual scripts that pytest does not collect. Run them directly:

```bash
python tests/algoliaApiTImeCheck.py   # time left on the Algolia key in .env
python tests/statusAlgoliaCheck.py "rick owens"   # LIVE search (default "number nine"); overwrites samples/grailed_search.json
python tests/parcerGrailed.py         # dump the fields of the first sample hit
```

## Architecture

Each platform has an adapter that turns raw responses into the common `Listing` dataclass (`src/models.py`); everything downstream should depend only on `Listing`.

- Parsing is separate from fetching. `src/adapters/grailed.py` has only the pure functions `parse(data)` and `parse_hit(hit)`, tested offline against saved real responses in `samples/`.
- Fetching is not implemented in `src/` yet. The only working request is in `tests/statusAlgoliaCheck.py`.
- `BaseAdapter` in `src/adapters/base.py` defines the intended interface, `fetch_listings(query, *, sold, limit)`, but nothing subclasses it. It currently fails to import: it uses `from models import Listing` instead of `from src.models import Listing`.
- `Listing` keeps `*_raw` fields as the platform wrote them. `price` is a `Decimal` in the original currency, excluding shipping; `status` is `"active"` or `"sold"`; `fetched_at` is UTC.

## Grailed

- Search goes through the site's undocumented Algolia endpoint, using `ALGOLIA_APP_ID` and `ALGOLIA_API_KEY` from `.env`. Keep request volume low.
- The key is copied from the browser and expires after about an hour, so a failing live request (e.g. a 400) usually means a stale key. Automatic renewal, probably with Playwright, is on the roadmap.
- Hits are in `data["results"][0]["hits"]`.
- Sold listings are unverified: `parse_hit` sets `status` from `sold` but always takes `price`, ignoring `sold_price` and `sold_at`. Check this against a real sold response before building market-price comparisons on it.
- `tests/test_grailed.py` asserts exact values from `samples/grailed_hit.json`, so don't regenerate that file casually.
