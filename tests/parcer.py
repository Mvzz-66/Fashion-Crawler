import json

"""
    Prints out the keys of the first hit in the search results from the Algolia search endpoint.
"""

with open("samples/grailed_search.json", encoding="utf-8") as f:
    data = json.load(f)

hit = data["results"][0]["hits"][0]
campi = {k: v for k, v in hit.items() if not k.startswith("DZ_")}

print("Chiavi:", sorted(campi.keys()))
print(json.dumps(campi, ensure_ascii=False, indent=2)[:4000])