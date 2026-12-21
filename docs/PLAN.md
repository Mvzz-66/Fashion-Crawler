# Fashion-Crawler: project plan

Design document and source of truth for scope, architecture and roadmap. The README covers setup and day-to-day usage.

**Status legend:** *exists* = in the repo today; *planned* = not built yet; *to verify* = an assumption that must be checked against the live platform or current rules before relying on it.

## 0. Scope and goals

A personal, local tool that searches second-hand fashion listings, says whether a price is good, and estimates the profit from reselling the item.

| Platform | Role | In scope |
|---|---|---|
| Grailed | buying, and the main source of **sold** prices | yes, implemented first |
| Vinted (Italy) | **resale channel**, and also buying | yes |
| Mercari JP | buying, through a proxy service | yes |
| The RealReal, Vestiaire Collective | — | **no**: no public API, aggressive anti-bot protection, sold prices not exposed. Reconsider only if a legitimate feed (e.g. an affiliate programme) becomes available. |

Margins are always calculated in **EUR, for a resale on Vinted Italy**.

What already exists: `Listing` in `src/models.py`, `parse()` / `parse_hit()` in `src/adapters/grailed.py` (tested on active listings), the `BaseAdapter` interface in `src/adapters/base.py` (unused, with a broken import), and a manual live search in `tests/statusAlgoliaCheck.py`.

---

## 1. Architecture and technology stack

```mermaid
flowchart LR
    CLI[CLI / Streamlit UI] --> S[Search service]
    T[systemd timer] --> S
    S -->|asyncio, in parallel| GA[Grailed adapter]
    S --> VA[Vinted adapter]
    S --> MA[Mercari JP adapter]
    PW[Playwright token helper] -.keys / cookies.-> GA & VA
    GA & VA & MA --> RAW[(data/raw/*.json)]
    GA & VA & MA -->|parse| N[Normaliser: brand, size, condition, FX]
    N --> DB[(SQLite)]
    FX[ECB daily rates] --> N
    DB --> P[Pricing engine: comparables, market price]
    CFG[config/costs.toml] --> M
    P --> M[Margin calculator]
    M --> CLI
```

- **Adapters** (one per platform) only fetch data and `parse()` it into `Listing`. Nothing else in the app knows a platform's format. They implement `BaseAdapter.fetch_listings(query, *, sold, limit)`.
- **Unified search** runs every adapter concurrently. If one fails, the others' results are still shown, with a warning for the failed platform.
- **Raw responses** are saved to `data/raw/` before parsing, so parsing can be replayed and new test samples created without new requests.
- **Pricing and margin logic** are pure functions in `src/pricing/` (*planned*), with no database or HTTP inside them. That keeps them unit-testable and leaves the UI replaceable.

| Choice | Why | Rejected alternatives |
|---|---|---|
| Python 3.10+, `httpx` (async) | existing code; all three platforms answer with JSON | Scrapy: built for crawling HTML sites, too heavy for a few JSON calls |
| SQLite via stdlib `sqlite3` + `schema.sql` | one local file, no server, fast for millions of rows | PostgreSQL: needs a running server, no benefit at this scale. An ORM can wait until the schema settles. |
| Playwright, **only** to get keys and cookies | runs the site's JavaScript once to obtain short-lived credentials | Selenium (slower, clumsier); scraping every page in a browser (slow and fragile) |
| Streamlit UI | filters, image cards and charts in very little code; reachable from a phone on the LAN | React SPA (a second codebase); Django (heavy for one user). FastAPI + HTMX is the upgrade path if Streamlit gets too limiting. |
| `config/costs.toml`, read with `tomllib` | fees and shipping change often, and editing text is easier than a migration | fees hard-coded in Python or stored in DB tables |
| ECB euro reference rates (free daily XML) | official, free, EUR-based, no key needed | paid FX APIs |
| `rapidfuzz` | fast local fuzzy matching for brands and titles | ML or embedding matching: not enough labelled data early on |
| systemd user timer | already on the machine (Linux), free | cloud schedulers: cost, and data leaves the machine |

---

## 2. Data model

SQLite schema (*planned*, `src/db/schema.sql`). Money is stored as `TEXT` decimal strings, matching the `Decimal` type in `Listing`; times are UTC ISO-8601.

```sql
CREATE TABLE platforms (
  id        INTEGER PRIMARY KEY,
  code      TEXT UNIQUE NOT NULL,      -- 'grailed' | 'vinted' | 'mercari_jp'
  name      TEXT NOT NULL,
  currency  TEXT NOT NULL,             -- USD | EUR | JPY
  base_url  TEXT NOT NULL
);

CREATE TABLE brands (
  id              INTEGER PRIMARY KEY,
  canonical_name  TEXT UNIQUE NOT NULL  -- 'Number (N)ine'
);

CREATE TABLE brand_aliases (
  alias        TEXT NOT NULL,            -- normalised: lowercase, no accents
  brand_id     INTEGER NOT NULL REFERENCES brands(id),
  platform_id  INTEGER REFERENCES platforms(id),  -- NULL = any platform
  approved     INTEGER NOT NULL DEFAULT 0,        -- fuzzy suggestions start unapproved
  PRIMARY KEY (alias, platform_id)
);  -- includes Japanese spellings, e.g. 'ナンバーナイン' → Number (N)ine

CREATE TABLE listings (
  id              INTEGER PRIMARY KEY,
  platform_id     INTEGER NOT NULL REFERENCES platforms(id),
  external_id     TEXT NOT NULL,
  url             TEXT NOT NULL,
  title           TEXT,
  brand_id        INTEGER REFERENCES brands(id),   -- NULL until matched
  brand_raw       TEXT,
  category        TEXT,                            -- 'jeans', 'outerwear', ...
  size_raw        TEXT,
  size_system     TEXT,                            -- 'US_WAIST', 'IT', 'LETTER', 'JP_1_4', ...
  size_norm       TEXT,                            -- NULL when it can't be mapped safely
  condition_raw   TEXT,
  condition_norm  INTEGER,                         -- 0..4, see section 4
  currency        TEXT NOT NULL,
  price           TEXT NOT NULL,                   -- original currency, excluding shipping
  shipping_price  TEXT,
  price_eur       TEXT,                            -- at the ECB rate of fetch day
  image_url       TEXT,
  status          TEXT NOT NULL CHECK (status IN ('active','sold')),
  listed_at       TEXT,
  sold_at         TEXT,
  first_seen      TEXT NOT NULL,
  last_seen       TEXT NOT NULL,
  UNIQUE (platform_id, external_id)
);
CREATE INDEX idx_listings_comps ON listings (brand_id, category, condition_norm, status);

CREATE TABLE price_snapshots (           -- price history, a row only when price or status changes
  listing_id   INTEGER NOT NULL REFERENCES listings(id),
  observed_at  TEXT NOT NULL,
  price        TEXT NOT NULL,
  currency     TEXT NOT NULL,
  status       TEXT NOT NULL,
  PRIMARY KEY (listing_id, observed_at)
);

CREATE TABLE fx_rates (
  date      TEXT NOT NULL,
  currency  TEXT NOT NULL,
  eur_rate  TEXT NOT NULL,               -- units of currency per 1 EUR (ECB convention)
  PRIMARY KEY (date, currency)
);

CREATE TABLE market_estimates (          -- cache; recomputed when new comparables arrive
  brand_id        INTEGER NOT NULL REFERENCES brands(id),
  category        TEXT NOT NULL,
  condition_band  INTEGER NOT NULL,
  size_norm       TEXT,                  -- NULL = any size
  market          TEXT NOT NULL,         -- 'vinted_it' (resale) | 'grailed' | 'mercari_jp'
  computed_at     TEXT NOT NULL,
  widening_level  INTEGER NOT NULL,      -- see section 5, step 4
  n_sold          INTEGER NOT NULL,
  n_active        INTEGER NOT NULL,
  median_eur      TEXT, p25_eur TEXT, p75_eur TEXT,
  source          TEXT NOT NULL          -- 'sold' | 'asking_adjusted'
);

CREATE TABLE watchlist (
  listing_id        INTEGER PRIMARY KEY REFERENCES listings(id),
  added_at          TEXT NOT NULL,
  target_price_eur  TEXT,
  note              TEXT
);

CREATE TABLE saved_searches (
  id          INTEGER PRIMARY KEY,
  query_json  TEXT NOT NULL,             -- query text + filters
  last_run    TEXT
);

CREATE TABLE my_sales (                  -- your real Vinted sales: ground truth for calibration
  id              INTEGER PRIMARY KEY,
  listing_id      INTEGER REFERENCES listings(id),  -- the purchase, if tracked
  brand_id        INTEGER REFERENCES brands(id),
  category        TEXT,
  condition_norm  INTEGER,
  asked_eur       TEXT,                  -- first asking price on Vinted
  sold_price_eur  TEXT NOT NULL,
  sold_at         TEXT NOT NULL,
  fees_eur        TEXT NOT NULL DEFAULT '0'
);
```

`Listing` in `src/models.py` gains the fields the table needs (`shipping_price`, `listed_at`, `sold_at`, `category`). Normalised fields (`brand_id`, `size_norm`, `condition_norm`, `price_eur`) are added by the normaliser, not by adapters.

---

## 3. Data collection strategy

None of the three platforms offers an official public API for searching listings. All access below uses the JSON endpoints the websites themselves call, at personal volume.

| | Grailed | Vinted (vinted.it) | Mercari JP |
|---|---|---|---|
| Endpoint | Algolia `…/1/indexes/*/queries` (*exists*, `tests/statusAlgoliaCheck.py`) | `/api/v2/catalog/items` (*to verify*) | `api.mercari.jp` search (*to verify*) |
| Authentication | Algolia key from the site, expires after about **1 hour** | session cookie set by loading the homepage | **DPoP** header: a signed JWT generated per request (*to verify*) |
| Active listings | yes, index `Listing_by_listing_quality_production` | yes | yes |
| Sold listings | separate sold index (**name to verify** in browser devtools); fields `sold_price`, `sold_at` | **not searchable**: asking prices only | yes, via a sold-out status filter (*to verify*) |
| Anti-bot / limits | low risk at low volume | Datadome-style protection, 403/429 under load | moderate |
| JavaScript rendering | not needed for data; needed once to get the key | needed once for the cookie | not needed if DPoP is generated in Python |
| Search language | English | Italian / English | **Japanese**: queries use brand aliases (ナンバーナイン) |
| Role in the app | buying + the most reliable sold prices | **resale market reference** + buying | buying; JP sold prices show what's cheap locally |

**Per platform:**

1. **Grailed (P1).** Move the request from `tests/statusAlgoliaCheck.py` into `GrailedAdapter.fetch_listings`. A Playwright helper opens grailed.com, captures the `x-algolia-api-key` header from the first search request and caches it with its `validUntil` (already decoded in `tests/algoliaApiTImeCheck.py`). It refreshes only when the key is about to expire. Confirm the sold index name, save a sold sample to `samples/`, and add a test.
2. **Vinted (P4).** Get the session cookie (plain HTTP first, Playwright if blocked), then query the catalog with filters for brand, size and condition IDs. Those IDs are Vinted's own, so they go in a mapping table. Because sold prices aren't available, Vinted asking prices are converted to an expected sale price (section 5) and calibrated against `my_sales`.
3. **Mercari JP (P5).** Generate the DPoP proof in Python (an ES256 key pair kept locally). If that proves unreliable, read listings from a buying-proxy site (Buyee / ZenMarket), which is also the actual purchase route.

**Rules for every adapter:**
- No more than about one request every 3–5 seconds per platform; small page sizes; results cached for a configurable time.
- Back off on 429. After repeated 403s, stop and report the error; don't use rotating proxies, fake fingerprints or CAPTCHA solvers.
- Save each raw response to `data/raw/<platform>/<timestamp>.json`.
- Keep only the fields `Listing` needs; images are linked, not downloaded.

**Legitimate alternatives and fallbacks:** manual CSV import of listings or sales; your own `my_sales` as the most reliable Vinted price data; for Mercari JP, the proxy services you'd buy through anyway; turning a platform off entirely if its access is withdrawn.

---

## 4. Data normalisation

**Currency.** Keep the original `price` + `currency` and add `price_eur` using the ECB rate for the fetch day (or the previous working day). Cost calculations add a configurable FX spread (card or proxy conversion costs more than the reference rate).

**Brand.**
1. Normalise text: lowercase, strip accents and punctuation, collapse spaces.
2. Look it up exactly in `brand_aliases`.
3. If there's no match, `rapidfuzz` suggests the closest brand (score ≥ 90) as an **unapproved** alias. You approve or reject suggestions; nothing is merged automatically.
4. Japanese aliases (katakana, romaji variants) are added by hand for the brands you follow and are used to build Mercari JP queries.

**Condition** (`condition_norm`, 0–4):

| Norm | Meaning | Grailed | Vinted | Mercari JP |
|---|---|---|---|---|
| 4 | new / unworn | `is_new` | new with tags | 1 新品、未使用 |
| 3 | like new | `is_gently_used` | new without tags, very good | 2 未使用に近い, 3 目立った傷や汚れなし |
| 2 | good, visible wear | `is_used` | good | 4 やや傷や汚れあり |
| 1 | worn / flawed | `is_worn` | satisfactory | 5 傷や汚れあり |
| 0 | poor | — | — | 6 全体的に状態が悪い |

The Grailed values come from the existing sample (`is_gently_used` is in `samples/grailed_hit.json`). The Vinted and Mercari values and IDs are *to verify*.

**Size.** Store `(size_system, size_norm)` together, because "2" can be a Japanese brand size (Number (N)ine 1–4), and "M" from a Japanese seller usually runs smaller than an Italian M. Conversion tables are per category (tops, bottoms, shoes) in `config/sizes.toml`. If a size can't be mapped with confidence, `size_norm` stays `NULL` instead of guessing; such listings still appear but don't count as same-size comparables.

**Identifying equivalent items.**
- **Comparable listings** (for pricing): same `brand_id` + `category` + condition band (±1). This is enough for most pricing.
- **Same model:** `rapidfuzz.token_set_ratio` on titles after removing brand and size words, with extra weight on season codes and model names (e.g. "SS04", "Dream baby dream"). A score of 85 or more counts as the same model and narrows the comparables.
- **Same physical item on several platforms** (*later*): perceptual image hashing (`imagehash`) of cover images.

---

## 5. Algorithms

All amounts in EUR. All parameters live in `config/costs.toml` (fees, shipping, duty, thresholds), so every number below can be changed without touching code.

### 5.1 Landed cost (what an item really costs to get to you)

```
landed = price
       + buyer_fees            # e.g. Vinted buyer protection: fixed + % of price (to verify)
       + proxy_fees            # Mercari JP via Buyee/ZenMarket: service + payment fees
       + domestic_ship         # inside the seller's country (JP)
       + intl_ship             # to Italy
       + fx_spread             # % on non-EUR amounts
       + duty                  # rule depends on origin and value (to verify, see 8)
       + import_vat            # 22% × (customs value + duty); 0 for intra-EU purchases
       + clearance_fee         # courier customs-handling fee
customs_value = price + domestic_ship + intl_ship
```

### 5.2 Market price

Calculated separately for each market, most importantly **`vinted_it`, the resale market**.

1. **Collect comparable listings:** same brand + category, condition band ±1, sold in the last 180 days.
2. **Weight each one:** `w = 0.5 ^ (age_days / 60) × (1.0 if same condition band else 0.5)`, and ×1.5 if it's the same model (section 4).
3. **If there are at least 5 sold comparables:** market median = weighted median of sold prices, p25 and p75 likewise. `source = 'sold'`.
4. **Otherwise use asking prices:** take active asking prices × `ask_to_sold` (default **0.85**). `source = 'asking_adjusted'`. The factor is calibrated first from Grailed, where both asking and sold prices exist, and then for Vinted from `my_sales` (`sold_price_eur / asked_eur`).
5. **If there are still fewer than 5 comparables, widen step by step:** (0) same size → (1) any size → (2) condition band ±2 → (3) brand only. Store `widening_level`.
6. **Confidence:**
   - **high:** n ≥ 10, IQR/median ≤ 0.4, level ≤ 1
   - **medium:** n ≥ 5, IQR/median ≤ 0.7
   - **low:** anything else (shown, but excluded from the minimum-margin filter by default)

### 5.3 Price label

```
ratio = landed / market_median(vinted_it)
ratio < 0.85          → "below market"
0.85 ≤ ratio ≤ 1.15   → "fair"
ratio > 1.15          → "above market"
```
The thresholds are configurable, and the label is always shown with its confidence and the number of comparables.

### 5.4 Resale margin

```
resale      = p25 of vinted_it market          # conservative; median shown as the optimistic case
profit      = resale − sale_fees − sale_shipping − packaging − landed − tax
tax         = max(0, resale − sale_fees − landed) × tax_rate   # 0 by default, see section 8
profit_pct  = profit / landed × 100
```
On Vinted Italy, private sellers currently pay no selling fee and the buyer pays shipping, so `sale_fees = sale_shipping = 0` by default (*to verify*; configurable).

### 5.5 Worked example (illustrative numbers, not current rates)

A Number (N)ine jacket on Mercari JP for ¥15,000, bought through a proxy. Assumed: 1 EUR = ¥165, 2% FX spread, flat €3 duty for a low-value parcel, €10 courier clearance fee.

| Line | JPY | EUR |
|---|---:|---:|
| Item price | 15,000 | 90.91 |
| Proxy service fee | 500 | 3.03 |
| JP domestic shipping | 800 | 4.85 |
| International shipping | 4,000 | 24.24 |
| **Subtotal in JPY** | **20,300** | **123.03** |
| FX spread 2% | | 2.46 |
| Duty (flat, *to verify*) | | 3.00 |
| Import VAT 22% × (customs value 120.00 + duty 3.00) | | 27.06 |
| Courier clearance fee | | 10.00 |
| **Landed cost** | | **165.55** |

Customs value = ¥15,000 + ¥800 + ¥4,000 = ¥19,800 = €120.00.

Vinted comparables: p25 €240, median €280. Packaging €2, Vinted sale fee €0, tax rate 0.

- Conservative: profit = 240 − 2 − 165.55 = **€72.45**, i.e. **43.8%**
- Optimistic: profit = 280 − 2 − 165.55 = **€112.45**, i.e. **67.9%**
- Label: 165.55 / 280 = 0.59 → **below market**

### 5.6 `config/costs.toml` (shape)

```toml
[meta]
last_checked = "2026-12-21"       # update whenever a fee is checked

[pricing]
ask_to_sold = 0.85
label_below = 0.85
label_above = 1.15
tax_rate = 0.0

[buy.mercari_jp_buyee]
currency = "JPY"
proxy_fee = 500
domestic_ship = 800
intl_ship = { light = 2500, medium = 4000, heavy = 6500 }   # by weight class
fx_spread = 0.02
duty = { mode = "flat_per_item", amount_eur = 3.0 }          # to verify
vat_rate = 0.22
clearance_fee_eur = 10.0

[buy.grailed_us]
currency = "USD"
# shipping is set by each seller and taken from the listing; duty and VAT as above

[buy.vinted_it]
currency = "EUR"
buyer_protection = { fixed = 0.70, pct = 0.05 }              # to verify
vat_rate = 0.0                                               # intra-EU

[sell.vinted_it]
sale_fee_pct = 0.0
sale_shipping = 0.0
packaging = 2.0
```

---

## 6. UI mockups

Streamlit, single user, opened at `localhost` (or from a phone on the same network).

**Search**
```
┌───────────────┬───────────────────────────────────────────────────────────┐
│ FILTERS       │ "number nine"  [Search]   Sort: [Margin € ▼]  42 results  │
│               │ ⚠ Vinted: temporarily blocked, showing Grailed + Mercari  │
│ Brand  [....] ├───────────────────────────────────────────────────────────┤
│ Size   [....] │ [img] SS04 "Dream baby dream" denim shorts   Grailed      │
│ Price € 0–500 │       $180 → landed €212   size 30   like new             │
│ Condition ☑☑☐ │       🟢 below market (high, n=14)   +€61  (+29%)  [open] │
│ Platform ☑☑☑  ├───────────────────────────────────────────────────────────┤
│ Min margin    │ [img] ナンバーナイン ジャケット                Mercari JP │
│  € [30] % [20]│       ¥15,000 → landed €166   size 2   like new           │
│ ☐ incl. low   │       🟢 below market (medium, n=7) +€72 (+44%)   [open]  │
│   confidence  ├───────────────────────────────────────────────────────────┤
│ Sort: price / │ ...                                                       │
│ margin / date │                                                           │
└───────────────┴───────────────────────────────────────────────────────────┘
```

**Listing detail:** a cost breakdown table (as in section 5.5), the comparables used (platform, price, sold date, condition, link), the widening level and confidence, a price-history line chart from `price_snapshots`, and buttons for *Add to watchlist* and *Open listing*.

**Watchlist:** saved items with current price, change since added, target price and status. Saved searches re-run on the timer and notify you about new listings above the margin threshold.

**Settings:** edit or view `costs.toml` profiles and their `last_checked` dates, the ask-to-sold factor (with the value calibrated from `my_sales`), alias approval queue, and `my_sales` CSV import.

---

## 7. Development roadmap

Each phase ends with a check you can run.

| Phase | Work | Done when |
|---|---|---|
| **P0 Clean-up** | `.gitignore` (`.env`, `__pycache__/`, `.venv/`, `data/`); stop tracking `.env`; fix the import in `src/adapters/base.py` (`from src.models import Listing`); `requirements.txt`; move the manual scripts (`statusAlgoliaCheck.py`, `algoliaApiTImeCheck.py`, `parcerGrailed.py`) from `tests/` to `scripts/`; a `200` check before `statusAlgoliaCheck.py` overwrites its sample | `git status` clean of secrets; `python -m pytest` passes |
| **P1 Grailed MVP** | `GrailedAdapter(BaseAdapter).fetch_listings`; Playwright key refresh; confirm the sold index and add a sold sample + test; SQLite schema and upsert of listings + snapshots; `python -m src.cli search "<brand>"` | one command stores and prints active **and** sold Grailed listings |
| **P2 Pricing** | brand aliases, condition mapping, ECB FX, `src/pricing/` (market price, label, margin), `costs.toml` with the Grailed→Vinted route | every listing shows label, confidence and margin; formulas covered by unit tests, including the 5.5 example |
| **P3 UI** | Streamlit search screen with every filter and sort option; detail screen | a search for a brand shows the cards and the filters work |
| **P4 Vinted** | adapter, condition/size/brand ID maps, Vinted as `vinted_it` resale market, `my_sales` import and ask-to-sold calibration | margins use Vinted comparables; calibration factor displayed |
| **P5 Mercari JP** | DPoP request signing (or proxy-site fallback), Japanese aliases, `mercari_jp_buyee` cost profile | a Japanese-alias search returns listings with landed cost in EUR |
| **P6 Tracking** | watchlist, saved searches on a systemd timer, price history, alerts (desktop notification or Telegram bot) | a price drop on a watched item triggers an alert |
| **Later** | image-hash deduplication across platforms; phone access over LAN or Tailscale; FastAPI + HTMX if Streamlit becomes limiting | — |

---

## 8. Main risks and mitigation

| Risk | Type | Mitigation |
|---|---|---|
| Undocumented endpoints change without notice | technical | Saved samples and parser tests per platform; raw responses archived for replay; each adapter fails on its own with a clear message |
| Anti-bot blocks (Vinted especially) | technical | Low request rate, caching, back-off; stop on repeated 403. No evasion techniques. Manual import as a fallback |
| Expiring credentials (Grailed key ~1 h, Vinted cookie) | technical | Automatic refresh using the decoded expiry time; refresh only when needed |
| Terms of service restrict automated access | legal | Personal use only, low volume, no redistribution or publication of data, store only needed fields, link to images instead of copying them; turn off any platform that objects |
| Regular reselling for profit counts as business activity | legal / tax | Vinted expects business sellers to use Vinted Pro; under DAC7, platforms report sellers with ≥ 30 sales or ≥ €2,000 a year to the tax authority (Agenzia delle Entrate). `tax_rate` in `costs.toml`; track sales in `my_sales`; get advice from a tax adviser (commercialista) before scaling up |
| Customs rules for low-value parcels are changing in the EU | cost | Duty is a configurable rule, not a constant; `last_checked` date per profile; recheck before relying on Mercari JP / Grailed margins |
| Asking prices ≠ sale prices; Vinted has no public sold data | data quality | Prefer sold comparables; ask-to-sold factor calibrated from Grailed and your own sales; conservative p25 resale |
| Too few comparables for niche items | data quality | Step-by-step widening with the level shown; low-confidence results hidden from margin filters by default |
| Counterfeits and mislabelled listings distort prices | data quality | Median/p25 instead of mean (robust to outliers); manual exclude per comparable in the detail screen |
| Fees, shipping or FX change | operational | One config file, FX fetched daily, fee assumptions dated |
| Secrets committed to git (`.env` is tracked today) | operational | Fixed in P0; old commits still contain the expired keys |
