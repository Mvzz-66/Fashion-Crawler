import json
from decimal import Decimal
from src.adapters.grailed import parse

def test_parse():
    with open("samples/grailed_hit.json", encoding="utf-8") as f:
        data = json.load(f)

    listings = parse(data)

    assert len(listings) == 40
    first = listings[0]
    assert first.external_id == "96615519"
    assert first.price == Decimal("120")
    assert first.size_raw == "l"
    assert first.brand_raw == "Rick Owens"
    assert first.url == "https://www.grailed.com/listings/96615519"
    assert first.image_url is not None
    assert first.status == "active"