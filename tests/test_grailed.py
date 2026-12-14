import json

from src.adapters import grailed
from src import models

with open("samples/grailed_hit.json") as hit:
    hit_attr = json.load(hit)

listings = grailed.parse(hit_attr)

for listing in listings:
    print(listing)
