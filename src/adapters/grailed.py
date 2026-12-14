from src import models

def parse_hit(hit: dict) -> models.Listing:
    """
    Parse a single Grailed hit into a Listing object.
    """
    return models.Listing(
        platform="grailed",
        external_id=str(hit.get("id")),
        url=f"https://www.grailed.com/listings/{hit.get('id')}",
        title=hit.get("title"),
        brand_raw=hit.get("designer_names"),
        price=Decimal(str(hit.get("price"))),
        currency="USD",
        size_raw=hit.get("size"),
        condition_raw=hit.get("condition"),
        image_url=hit.get("cover_photo", {}).get("url"),
        status="active" if hit.get("sold_at") is None else "sold",
        fetched_at=datetime.fromisoformat(
            hit.get("created_at").replace("Z", "+00:00")
        )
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
