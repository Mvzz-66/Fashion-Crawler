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