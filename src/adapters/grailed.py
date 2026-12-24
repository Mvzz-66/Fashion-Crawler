from datetime import datetime, timezone
from decimal import Decimal

from src import models


def _parse_datetime(value: str | None) -> datetime | None:
    """Grailed timestamps look like '2026-12-24T15:02:19.058Z' (UTC)."""
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _parse_shipping(hit: dict) -> Decimal | None:
    """
    Return the shipping price for this hit, in USD, or None if unknown.

    Where the value lives depends on the hit:
      - sold hits:   hit["sold_shipping_price"] is either a number (19.98)
                     or a dict ({"source": "45.0", "parsedValue": 45})
      - active hits: hit["shipping"]["eu"] == {"amount": 80, "enabled": True}
                     (the cost to ship to Italy; "enabled" False = no EU shipping)
    """
    # TODO: implement (5-10 lines). Return a Decimal, built with Decimal(str(x)).

    return None


def parse_hit(hit: dict) -> models.Listing:
    """
    Parse a single Grailed hit into a Listing object.
    """
    cover = hit.get("cover_photo") or {}
    image_url = cover.get("image_url")
    sold = bool(hit.get("sold"))

    return models.Listing(
        platform="grailed",
        external_id=str(hit.get("id")),
        url=f"https://www.grailed.com/listings/{hit.get('id')}",
        title=hit.get("title"),
        brand_raw=hit.get("designer_names"),
        price=Decimal(str(hit["price"])),
        shipping_price=_parse_shipping(hit),
        currency="USD",
        size_raw=hit.get("size"),
        condition_raw=hit.get("condition"),
        image_url=image_url,
        status="sold" if sold else "active",
        fetched_at=datetime.now(timezone.utc),
        # Active hits carry sold_price = 0, not null: only trust it when sold.
        sold_price=Decimal(str(hit["sold_price"])) if sold else None,
        sold_at=_parse_datetime(hit.get("sold_at")) if sold else None,
    )


def parse(data: dict) -> list[models.Listing]:
    """
    Parse the fetched data into Listing objects.
    """
    results = data.get("results", [])

    if not results:
        return []

    hits = results[0].get("hits", [])

    return [parse_hit(hit) for hit in hits]


if __name__ == "__main__":
    import json

    with open("samples/grailed_hit.json", encoding="utf-8") as f:
        for listing in parse(json.load(f)):
            print(str(listing) + "\n")