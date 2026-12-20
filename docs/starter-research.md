# Craigslist Real Estate Scraper Starter research and live verification (2026-12-20)

## Product

- Live Actor: https://apify.com/benthepythondev/craigslist-real-estate-scraper (Apify actor id `Z5xc8Ctkm9ikROefR`, username `benthepythondev`, public).
- OpenAPI definition: https://apify.com/benthepythondev/craigslist-real-estate-scraper/api/openapi (HTTP 200 checked 2026-12-20).
- Live pricing from the Apify Store API (pricing entry started 2026-11-29): result event Free $0.010 per row ($10.00 per 1,000), Bronze $0.009, Silver $0.0085, Gold/Platinum/Diamond $0.007 ($7.00 per 1,000); Actor Start Free $0.00005 / Bronze $0.000045 / Silver $0.0000425 / Gold+ $0.000035 per GB (minimum one event).
- Live Store stats read 2026-12-20: 2,436 total runs, 164 total users; 30-day public run stats: 281 SUCCEEDED, 1 ABORTED, 0 FAILED, 0 TIMED-OUT of 282 runs; 0 reviews; 3 bookmarks. These are Store API figures, not uptime guarantees.
- Standby: the live actor record has no `actorStandby` configuration and no `standbyUrl`. Every request in this starter uses POST `run-sync-get-dataset-items`.
- Inputs (from `.actor/INPUT_SCHEMA.json`): `mode` (`search`, `direct_urls`), `city`, `category` (`apa`, `roo`, `rea`, `sub`, `vac`), `listingType` (`all`, `owner`, `dealer`), `minPrice`, `maxPrice`, `minBedrooms` (0 to 10), `searchQuery`, `postalCode`, `searchDistance` (0 to 100), `listingUrls`, `maxListings` (1 to 500), `includePhotos`, `includeContactInfo`, `includeLeadScore`, `onlyNew`, `trackPriceDrops`, `monitorId`, `seedOnly`.
- Monitoring: `onlyNew: true` uses the `craigslist-re-monitor-state` Key-Value Store (90 days or 5,000 posts) and emits only `new` and `price_drop` rows. `seedOnly: true` makes the first run record the baseline and emit 0 rows. Quiet runs produce 0 rows and $0 in item charges.
- Benchmarks and fraud guard: `priceVsMedianPct` needs at least 5 valid comps in the neighborhood and bedroom group, with a city and bedroom fallback. Placeholder prices under $300 for rentals and sublets, $100 for rooms and $25,000 for sale are excluded. `possibleScam` is true when `priceVsMedianPct <= -50%` with at least 5 comps.

## Live run (2026-12-20)

- `POST run-sync-get-dataset-items` with `{"mode":"search","city":"sfbay","category":"rea","listingType":"owner","minPrice":200000,"maxPrice":900000,"minBedrooms":2,"maxListings":2,"includeLeadScore":true,"includePhotos":false}` returned HTTP 201, 2 rows, run `FtpEIItnKc9LHKHMa`, dataset `rZRdK2crup2PLMIjD`.
- Row 0: post `8005920528`, 2BR 1.5BA 1150 sqft in San Jose, price $570,000, `by_owner` true, `lead_score` 77, `contactObfuscated` true, `posting_date` 2026-11-24, saved in `examples/sample-output.json`.
- Run usage on the account was $0.00035, under the $0.15 `maxTotalChargeUsd` cap.

## Apify Store search ranks (read 2026-12-20)

| Query | Rank of this Actor | Results in window |
|---|---|---:|
| `craigslist real estate scraper` | 40 | 100 |
| `craigslist scraper` | not found | 100 |
| `craigslist fsbo` | 3 | 100 |
| `craigslist api` | 11 | 100 |
| `craigslist rentals api` | 9 | 100 |
| `craigslist monitor` | 14 | 100 |

## Keyword and positioning choices

- Primary phrases: `craigslist real estate scraper`, `craigslist scraper`, `craigslist fsbo`, `craigslist api`, `craigslist rentals api`, `craigslist monitor`.
- Integration phrases: `craigslist n8n workflow`, `craigslist Clay enrichment`, `craigslist scraper Python`, `craigslist scraper Node.js`.
- The starter leads with the three features generic classifieds scrapers lack on this Store listing: stateful `onlyNew` and `trackPriceDrops` monitor mode, the neighborhood `priceVsMedianPct` and `possibleScam` guard, and the 0 to 100 `lead_score`.
- There is no Standby endpoint, so the README, CLI and Clay guide state that every mode uses run-sync POST with `maxTotalChargeUsd` instead of implying a GET endpoint exists.

## Files and verification

- Python CLI: `python/fetch_craigslist.py` (Python 3.9+, standard library only).
- Node CLI: `node/fetch_craigslist.mjs` (Node 18+ ESM, built-in `fetch`, no packages).
- n8n: `n8n/craigslist-fsbo-monitor.json`, validated as JSON; its Code node was executed with Node against a real row turned into a `price_drop` event and against an empty array (empty array stops the chain).
- Clay: `clay/craigslist-clay-enrichment.json`, every declared field path resolved against the real sample row; sample table in `clay/sample-markets.csv`.
- Offline suite: `python3 -m unittest discover -s tests -p 'test_*.py'` passed 10 tests on 2026-12-20.
- No API tokens, no off-platform payment or marketplace links, and no secrets are stored in this repository.

## Sources

- https://apify.com/benthepythondev/craigslist-real-estate-scraper
- https://apify.com/benthepythondev/craigslist-real-estate-scraper/api/openapi
- https://docs.apify.com/actors/promote/seo
- https://docs.apify.com/api/v2
- Live Apify API reads and run-sync sample on 2026-12-20
