# Fashion-Crawler

Strumento personale per cercare annunci di moda di seconda mano su più marketplace, con l'obiettivo di capire a colpo d'occhio se un prezzo è conveniente e quanto si può guadagnare rivendendo il capo.

> Progetto personale, non commerciale, pensato per uso proprio e per essere eseguito in locale.

## Obiettivi

- Cercare capi per brand, taglia e fascia di prezzo su più piattaforme
- Aprire direttamente il link dell'annuncio originale
- Confrontare il prezzo con il mercato (annunci attivi e venduti)
- Stimare i margini di guadagno per la rivendita
- Monitorare nel tempo i capi di maggiore interesse

## Stato del progetto

| Piattaforma | Stato |
|---|---|
| Grailed | Ricerca e `parse()` funzionanti, testati su annunci attivi |
| Vinted | Da fare |
| Mercari JP | Da fare |
| The RealReal, Vestiaire Collective | Rimandati |

Per Grailed manca ancora la verifica sugli annunci **venduti** (campi `sold`, `sold_at`, `sold_price`), che servirà per il confronto con il prezzo di mercato.

## Come funziona

Ogni piattaforma ha un *adapter* che scarica i dati grezzi e li trasforma in un oggetto `Listing` comune. Il resto dell'app lavora solo su `Listing`, quindi aggiungere una nuova piattaforma significa scrivere un nuovo adapter.

```
risposta grezza della piattaforma  →  parse()  →  Listing
```

Campi di `Listing`:

| Campo | Descrizione |
|---|---|
| `platform` | Piattaforma di origine (es. `grailed`) |
| `external_id` | ID dell'annuncio sulla piattaforma |
| `url` | Link diretto all'annuncio |
| `title` | Titolo dell'annuncio |
| `brand_raw` | Brand così come scritto nell'annuncio |
| `price` | Prezzo (`Decimal`), spedizione esclusa |
| `currency` | Valuta (Grailed: USD) |
| `size_raw` | Taglia grezza |
| `condition_raw` | Condizione grezza (es. `is_new`, `is_gently_used`) |
| `image_url` | Immagine di copertina |
| `status` | `active` oppure `sold` |
| `fetched_at` | Data e ora (UTC) in cui il dato è stato scaricato |

## Struttura della repository

```
Fashion-Crawler/
├── pytest.ini
├── samples/                  # risposte reali salvate, usate nei test
│   └── grailed_hit.json
├── scripts/                  # script di esplorazione dei payload
├── src/
│   ├── __init__.py
│   ├── models.py             # dataclass Listing
│   └── adapters/
│       ├── __init__.py
│       └── grailed.py        # parse_hit() e parse() per Grailed
└── tests/
    └── test_grailed.py
```

## Requisiti

- Python 3.10 o superiore
- `pytest` per i test

```bash
pip install pytest
```

## Utilizzo

Lancia sempre i comandi dalla radice della repository.

Eseguire i test:

```bash
python -m pytest
```

Provare il parsing su un campione salvato:

```bash
python -c "import json; from src.adapters.grailed import parse; data = json.load(open('samples/grailed_hit.json', encoding='utf-8')); [print(l) for l in parse(data)]"
```

Eseguire un modulo del progetto (punti al posto delle barre, senza `.py`):

```bash
python -m src.adapters.grailed
```

## Note su Grailed

- La ricerca passa dall'endpoint Algolia usato dal sito.
- La chiave di accesso copiata dal browser **scade dopo circa un'ora**: va rigenerata, probabilmente in modo automatico con Playwright.
- Gli annunci stanno in `data["results"][0]["hits"]`.
- L'ID dell'annuncio è `objectID` (stringa) e l'URL ha il formato `https://www.grailed.com/listings/<id>`.

## Roadmap

1. Verificare i campi degli annunci venduti su Grailed e aggiungere il relativo test
2. Rigenerazione automatica della chiave Algolia
3. Salvataggio dei listing in locale (SQLite)
4. Adapter per Vinted e Mercari JP
5. Calcolo prezzo di mercato e margine di rivendita
6. Filtri per brand, taglia e prezzo
7. Web app, con possibile accesso da mobile in seguito

## Avvertenze

I dati vengono letti da endpoint non documentati ufficialmente, che possono cambiare senza preavviso. Il progetto va usato con volumi bassi, per uso personale, nel rispetto dei termini di servizio delle piattaforme.
