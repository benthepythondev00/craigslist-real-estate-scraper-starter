# Clay HTTP API Enrichment Guide: Craigslist Real Estate Scraper

Enrich Clay tables of city markets or tracked Craigslist listing URLs with live FSBO and rental rows, lead scores, price-vs-median benchmarks and removed-listing checks from the [Craigslist Real Estate Scraper](https://apify.com/benthepythondev/craigslist-real-estate-scraper) Apify Actor.

## Step 1: Add your Apify token as a Clay HTTP API (Headers) connection

1. Copy an Apify API token from [console.apify.com/settings/integrations](https://console.apify.com/settings/integrations).
2. In Clay, open **Settings > Connections > Add Connection** and choose **HTTP API (Headers)**.
3. Add the header `Authorization` with the value `Bearer YOUR_APIFY_TOKEN`.

## Step 2: Enrich a city market table

1. Import [sample-markets.csv](sample-markets.csv) or add columns `city`, `category` and `listing_type`.
2. Add **HTTP API > HTTP API enrichment** and copy the `marketListingSearch` preset from [craigslist-clay-enrichment.json](craigslist-clay-enrichment.json).
3. Set the method to `POST` and the endpoint to `https://api.apify.com/v2/acts/benthepythondev~craigslist-real-estate-scraper/run-sync-get-dataset-items?memory=512&timeout=120&maxTotalChargeUsd=0.30`.
4. Map each body placeholder to the matching `@column`, enable **Remove Empty Fields** and run on 5 rows.

The Actor is billed per saved listing, $0.010 per row on the Free plan ($0.007 on Gold and above) plus a $0.00005 run-start event per GB, so 10 listings cost about $0.10005 on Free. A quiet monitor run with 0 changes emits 0 rows and charges $0 in item fees.

## Step 3: Map response fields

| Column | Field path | Example from the 2026-12-20 run |
|---|---|---|
| Post ID | `0.post_id` | `8005920528` |
| URL | `0.url` | `https://www.craigslist.org/view/d/san-jose-2br-15ba-1150-sq-ftremod-in/9TRQK9ez7La3otrfQMUw5h` |
| Title | `0.title` | `2BR 1.5BA 1150 SQ FT.REMOD IN & OUT.CUPERTINO SCHOOLS` |
| Price | `0.price` | `570000` |
| Bedrooms | `0.bedrooms` | `2` |
| Bathrooms | `0.bathrooms` | `1.5` |
| Square feet | `0.sqft` | `1150` |
| Neighborhood | `0.neighborhood` | `sfbay` |
| By owner | `0.by_owner` | `true` |
| Lead score | `0.lead_score` | `77` |
| Contact hidden | `0.contactObfuscated` | `true` |
| Posted at | `0.posting_date` | `2026-11-24T11:54:08-0800` |

`priceVsMedianPct` and `medianGroupPrice` stay null until a market has at least five comparable listings for the same neighborhood and bedroom count.

## Enriching tracked listing URLs

Use `directUrlLookup` for a table with a `craigslist_url` column. It returns `isDeleted` and `removedReason` (`deleted`, `expired`, `flagged` or `not_found`) so a Clay table can flag posts that disappeared. Sort the expanded child table by `lead_score` to review the best FSBO leads first.
