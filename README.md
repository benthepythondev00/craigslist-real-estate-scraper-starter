# Craigslist Real Estate Scraper Starter: FSBO, Rentals, n8n and Clay

This starter calls the [Craigslist Real Estate Scraper Apify Actor](https://apify.com/benthepythondev/craigslist-real-estate-scraper) from Python, Node.js, n8n or Clay without third-party packages. It turns Craigslist city searches and tracked listing URLs into structured rows with price, bedrooms, bathrooms, square feet, coordinates, photos, contact availability, a 0 to 100 `lead_score`, a neighborhood `priceVsMedianPct` benchmark, a `possibleScam` guard and optional stateful new-listing and price-drop monitoring.

The Actor does not use a browser. It reads Craigslist's public search and posting pages, so no Craigslist login is needed. Pricing starts at $7.00 per 1,000 results on Gold and above, with $10.00 per 1,000 on the Free plan.

## What is included

| Component | Path | Purpose |
|---|---|---|
| Python CLI | `python/fetch_craigslist.py` | Python 3.9+ client for search, monitor and direct URL modes, JSON output, CSV export and `--dry-run` |
| Node.js CLI | `node/fetch_craigslist.mjs` | Node 18+ ESM client with the same flags and output |
| n8n workflow | `n8n/craigslist-fsbo-monitor.json` | Importable hourly stateful monitor for new FSBO listings and price drops with email digest |
| Clay HTTP enrichment | `clay/craigslist-clay-enrichment.json` | Presets for city market search and tracked listing URL lookup |
| Clay guide | `clay/CLAY-ENRICHMENT-GUIDE.md` | Connection setup and field mapping with December 20 values |
| Sample data | `examples/` | Real two-row FSBO search returned by the live Actor on December 20, 2026 |
| Tests | `tests/test_starter.py` | Offline tests for request builders, monitor flags, Clay paths, n8n code and both CLIs |
| Agent map | `llms.txt` | Short machine-readable summary for coding agents |

## Quick start

Create a free Apify API token at [console.apify.com/settings/integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.

```bash
export APIFY_TOKEN="apify_api_..."
```

### curl search

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~craigslist-real-estate-scraper/run-sync-get-dataset-items?token=$APIFY_TOKEN&maxTotalChargeUsd=0.20" \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "search",
    "city": "sfbay",
    "category": "rea",
    "listingType": "owner",
    "minPrice": 200000,
    "maxPrice": 900000,
    "minBedrooms": 2,
    "maxListings": 5,
    "includeLeadScore": true,
    "includePhotos": false
  }'
```

### Python

```bash
# FSBO homes in the Bay Area
python3 python/fetch_craigslist.py --city sfbay --category rea --listing-type owner \
  --min-price 200000 --max-price 900000 --min-bedrooms 2 --max-listings 5 --csv-out fsbo.csv

# Stateful monitor: first run with --seed-only stores the baseline and emits 0 rows
python3 python/fetch_craigslist.py --mode monitor --city sfbay --category apa \
  --max-price 4000 --min-bedrooms 2 --monitor-id sfbay-2br-rentals --seed-only

# Track specific postings and detect removed listings
python3 python/fetch_craigslist.py --mode direct \
  --urls "https://sfbay.craigslist.org/sfc/apa/d/example/7831089144.html"
```

### Node.js 18+

```bash
node node/fetch_craigslist.mjs --city sfbay --category rea --listing-type owner --min-price 200000 --max-price 900000 --max-listings 5
node node/fetch_craigslist.mjs --mode monitor --city sfbay --category apa --max-price 4000 --monitor-id sfbay-2br-rentals
```

Both CLIs print the raw JSON array to stdout and one HTTP and row line to stderr. Add `--dry-run` to inspect the request URL and JSON body without reading `APIFY_TOKEN` or spending money.

## CLI options

| Option | Default | Description |
|---|---|---|
| `--mode search\|monitor\|direct` | `search` | `monitor` sets `onlyNew: true`. `direct` uses `mode: "direct_urls"` |
| `--city` | `sfbay` | Craigslist city code such as `sfbay`, `newyork`, `losangeles`, `chicago` or `austin` |
| `--category apa\|roo\|rea\|sub\|vac` | `apa` | Apartments, rooms, real estate for sale, sublets or vacation rentals |
| `--listing-type all\|owner\|dealer` | `all` | Exact by-owner filter for `rea`; a wording heuristic for other categories |
| `--min-price`, `--max-price` | none | Price bounds in USD |
| `--min-bedrooms` | none | Minimum bedrooms, 0 to 10 |
| `--search-query` | none | Optional keyword filter |
| `--postal-code`, `--search-distance` | none, `0` | Radius search around a ZIP code, up to 100 miles |
| `--urls` | none | Comma-separated listing URLs for `--mode direct` |
| `--max-listings` | `10` | Cap from 1 to 500 returned listings |
| `--include-photos` | off | Include up to 20 photo URLs per listing |
| `--no-contact-info`, `--no-lead-score` | contact and score on | Turn off extra fields |
| `--monitor-id`, `--seed-only`, `--no-price-drops` | none, off, drops on | Stateful monitor identity, quiet first baseline and price-drop switch |
| `--max-charge` | `0.5` | Sent as `maxTotalChargeUsd` |
| `--timeout`, `--memory` | `240`, `512` | Apify run timeout and memory |
| `--csv-out` | off | Write a flat CSV with listing and monitor columns |
| `--dry-run` | off | Print the request without calling Apify |

This Actor has no Standby HTTP endpoint. Every mode uses `run-sync-get-dataset-items` with a POST body. For long schedules or many cities, use an Apify Task and Schedule and read the dataset afterwards.

## Real output

The live Actor returned these values on December 20, 2026 for `{"mode":"search","city":"sfbay","category":"rea","listingType":"owner","minPrice":200000,"maxPrice":900000,"minBedrooms":2,"maxListings":2,"includeLeadScore":true,"includePhotos":false}`. The long `body` text and arrays are left out here; the full two-row response is in `examples/sample-output.json`.

```json
{
  "url": "https://www.craigslist.org/view/d/san-jose-2br-15ba-1150-sq-ftremod-in/9TRQK9ez7La3otrfQMUw5h",
  "post_id": "8005920528",
  "title": "2BR 1.5BA 1150 SQ FT.REMOD IN & OUT.CUPERTINO SCHOOLS",
  "price": 570000,
  "bedrooms": 2,
  "bathrooms": 1.5,
  "sqft": 1150,
  "neighborhood": "sfbay",
  "location": "",
  "latitude": 37.3066,
  "longitude": -122.0002,
  "posting_date": "2026-11-24T11:54:08-0800",
  "by_owner": true,
  "contactObfuscated": true,
  "lead_score": 77,
  "priceVsMedianPct": null,
  "possibleScam": false,
  "isDeleted": false,
  "scraped_at": "2026-12-20T15:15:48.377838"
}
```

When `onlyNew: true` is enabled, rows also carry `changeType` (`new` or `price_drop`), `previousPrice`, `priceDropAmount`, `priceDropPct`, `monitorId` and `firstSeenAt`. In `direct_urls` mode, a post Craigslist removed returns `isDeleted: true` with `removedReason` set to `deleted`, `expired`, `flagged` or `not_found`.

## n8n workflow

Import `n8n/craigslist-fsbo-monitor.json` in n8n (**Import from File**). The workflow contains five nodes:

1. **Hourly schedule** starts the chain.
2. **Run Craigslist Scraper** posts a Bay Area FSBO search with `onlyNew: true`, `trackPriceDrops: true`, `seedOnly: true`, `monitorId: "sfbay-fsbo-under-900k"` and a $0.75 cap.
3. **Build change digest** keeps only `new` and `price_drop` rows, sorts by `lead_score`, formats price differences and stops with an empty return when nothing changed.
4. **Email change digest** sends the digest through Apify's `apify~send-mail` Actor.
5. **Check email run** fails if the email run did not succeed.

Create one n8n **Header Auth** credential named `Authorization` with value `Bearer YOUR_APIFY_TOKEN` and attach it to both HTTP Request nodes. Change `you@example.com` and the search body to your city, category and budget. The first run with `seedOnly: true` records the baseline and emits 0 rows, so no email is sent. Later quiet runs emit 0 rows and cost $0 in item fees.

## Clay HTTP enrichment

Use `clay/craigslist-clay-enrichment.json` with a Clay **HTTP API (Headers)** connection (`Authorization: Bearer YOUR_APIFY_TOKEN`):

- `marketListingSearch` posts a `city`, `category` and `listing_type` row to `run-sync-get-dataset-items` and returns up to 10 listings with `lead_score`, `priceVsMedianPct`, `possibleScam` and `contactObfuscated`.
- `directUrlLookup` checks a tracked `craigslist_url` and returns `isDeleted` plus the current price and lead score.

Import `clay/sample-markets.csv` to start with five US markets. See `clay/CLAY-ENRICHMENT-GUIDE.md` for field paths and the December 20 sample values.

## Pricing and limits (checked December 20, 2026)

| Plan | Price per listing | Per 1,000 listings | Actor Start per GB |
|---|---|---|---|
| Free | $0.010 | $10.00 | $0.00005 |
| Bronze | $0.009 | $9.00 | $0.000045 |
| Silver | $0.0085 | $8.50 | $0.0000425 |
| Gold, Platinum, Diamond | $0.007 | $7.00 | $0.000035 |

- A 10-listing run at 512 MB costs about $0.10005 on the Free plan before account discounts.
- Quiet monitor runs with 0 new listings or price drops emit 0 rows and charge $0 in item fees. The monitor keeps state for up to 5,000 posts over 90 days.
- `priceVsMedianPct` is null until at least five comparable listings exist for the same neighborhood and bedroom count, with a city and bedroom fallback. `possibleScam` turns true at or below -50% versus that median.
- The `maxListings` range is 1 to 500. For wider city coverage, split searches by category or ZIP radius and combine the datasets.

## FAQ

### How do I monitor new Craigslist FSBO listings and price drops?

Run the Actor on a schedule with `onlyNew: true`, `trackPriceDrops: true`, a stable `monitorId` and `seedOnly: true` on the first run. The first run stores the baseline without emitting rows. Each later run returns only `new` and `price_drop` rows, and a quiet run returns 0 rows with $0 item fees.

### What does the 0 to 100 lead_score measure?

The score adds up to 30 points for `by_owner`, 25 points for photos and contact availability, 25 points for price and size, and 20 points for complete details. FSBO listings with photos and a reply route rank highest, so you can sort a city search by lead quality.

### Why is priceVsMedianPct null on some listings?

The benchmark needs at least five valid comparable listings in the same neighborhood and bedroom group. When that group is too small it falls back to city and bedroom count, and if that group is still under five comps the field stays null. Placeholder prices below $300 for rentals, $100 for rooms and $25,000 for sale are excluded from the median pool.

### Can I use this for apartments, rooms and sublets too?

Yes. Choose `apa`, `roo`, `sub` or `vac` in the `category` option. Those categories use a wording-based `by_owner` heuristic because Craigslist only publishes an exact by-owner filter for real estate for sale. The rental and room filters work the same way as the sale filters.

### How do I detect that a tracked Craigslist post was removed?

Use `mode: "direct_urls"` with `listingUrls` and `maxListings` equal to the number of URLs. A posting that disappeared comes back with `isDeleted: true` and `removedReason` set to `deleted`, `expired`, `flagged` or `not_found`.

### Does this Actor have a Standby HTTP endpoint?

No. The Actor runs through `run-sync-get-dataset-items` or an async Apify run and returns a JSON array. The starter CLI and both Clay presets use POST requests with a `maxTotalChargeUsd` cap. You can also expose the Actor as a tool through the Apify MCP server at `https://mcp.apify.com/?tools=benthepythondev/craigslist-real-estate-scraper`.

## Related links

- [Craigslist Real Estate Scraper on Apify Store](https://apify.com/benthepythondev/craigslist-real-estate-scraper)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/craigslist-real-estate-scraper/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2)
- [Starter repository](https://github.com/benthepythondev00/craigslist-real-estate-scraper-starter)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
