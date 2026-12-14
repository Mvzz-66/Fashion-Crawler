import json, os
import httpx
from dotenv import load_dotenv   # pip install python-dotenv httpx

"""
    Check the status of the Algolia search endpoint.
    200 - OK: The endpoint is reachable and responding correctly.
    400 - Bad Request: The request was malformed or invalid, probably due to old api key.
"""

load_dotenv()
URL = "https://mnrwefss2q-dsn.algolia.net/1/indexes/*/queries"
headers = {
    "x-algolia-application-id": os.environ["ALGOLIA_APP_ID"],
    "x-algolia-api-key": os.environ["ALGOLIA_API_KEY"],
    "Origin": "https://www.grailed.com",
    "Referer": "https://www.grailed.com/",
}
body = {"requests": [{
    "indexName": "Listing_by_listing_quality_production",
    "params": 'query=number%20nine&hitsPerPage=5&page=0'
              '&numericFilters=["price_i>=0","price_i<=1000000"]',
}]}

r = httpx.post(URL, headers=headers, json=body, timeout=20)
print(r.status_code)
with open("samples/grailed_search.json", "w", encoding="utf-8") as f:
    json.dump(r.json(), f, ensure_ascii=False, indent=2)