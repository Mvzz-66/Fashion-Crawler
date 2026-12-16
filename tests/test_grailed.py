import json
from decimal import Decimal
from src.adapters.grailed import parse

def test_parse():
    with open("samples/grailed_hit.json", encoding="utf-8") as f:
        data = json.load(f)

    listings = parse(data)

    assert len(listings) == 5
    first = listings[0]
    assert first.external_id == "104987353"
    assert first.price == Decimal("180")
    assert first.size_raw == "30"
    assert first.brand_raw == "Number (N)ine"
    assert first.url == "https://www.grailed.com/listings/104987353"
    assert first.image_url is not None
    assert first.status == "active"