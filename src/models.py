'''
    Models.py defines the structures of the listings.
    
'''

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

@dataclass
class Listing:
    platform: str            # "grailed" | "mercari_jp" | "vinted"
    external_id: str         # id dell'annuncio sulla piattaforma
    url: str                 # link diretto all'annuncio
    title: str
    brand_raw: str | None    # brand come scritto dalla piattaforma
    price: Decimal           # prezzo nella valuta originale
    currency: str            # "USD", "JPY", "EUR"
    size_raw: str | None
    condition_raw: str | None
    image_url: str | None
    status: str              # "active" | "sold"
    fetched_at: datetime

