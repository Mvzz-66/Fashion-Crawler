from datetime import datetime, timezone
from decimal import Decimal

from src import models


def parse_hit(hit: dict) -> models.Listing:
    """
    Parse a single Grailed hit into a Listing object.
    """
    cover = hit.get("cover_photo") or {}
    image_url = cover.get("image_url")

    return models.Listing(
        platform="grailed",
        external_id=str(hit.get("id")),
        url=f"https://www.grailed.com/listings/{hit.get('id')}",
        title=hit.get("title"),
        brand_raw=hit.get("designer_names"),
        price=Decimal(str(hit["price"])),
        currency="USD",
        size_raw=hit.get("size"),
        condition_raw=hit.get("condition"),
        image_url=image_url,
        status="sold" if hit.get("sold") else "active",
        fetched_at=datetime.now(timezone.utc),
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