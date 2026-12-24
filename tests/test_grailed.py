import json
from datetime import datetime, timezone
from decimal import Decimal
from src.adapters.grailed import parse


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def test_parse():
    listings = parse(load("samples/grailed_hit.json"))

    assert len(listings) == 40
    first = listings[0]
    assert first.external_id == "116171736"
    assert first.price == Decimal("999")
    assert first.shipping_price == Decimal("0")   # shipping.eu.amount
    assert first.size_raw == "s"
    assert first.brand_raw == "Balenciaga"
    assert first.url == "https://www.grailed.com/listings/116171736"
    assert first.image_url is not None
    assert first.status == "active"
    assert first.sold_price is None               # raw value is 0, not null
    assert first.sold_at is None


def test_parse_sold():
    listings = parse(load("samples/grailed_sold_hit.json"))

    assert len(listings) == 40
    assert all(l.status == "sold" for l in listings)
    first = listings[0]
    assert first.external_id == "109167759"
    assert first.price == Decimal("800")          # asking price
    assert first.sold_price == Decimal("500")     # final price
    assert first.sold_at == datetime(2026, 12, 24, 15, 2, 19, 58000, tzinfo=timezone.utc)
    assert first.shipping_price == Decimal("45")  # sold_shipping_price.parsedValue
    assert first.size_raw == "33"
    assert first.brand_raw == "Balenciaga"
