#!/usr/bin/env python3
"""Zero-dependency Python starter for Craigslist Real Estate Scraper (run-sync API).

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/fetch_craigslist.py --city sfbay --category rea --listing-type owner --min-price 200000 --max-price 900000 --min-bedrooms 2 --max-listings 5
    python3 python/fetch_craigslist.py --mode monitor --city sfbay --category apa --max-price 4000 --monitor-id sfbay-2br-rentals
    python3 python/fetch_craigslist.py --mode direct --urls "https://sfbay.craigslist.org/sfc/apa/d/example/7831089144.html"
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

RUN_SYNC_URL = (
    "https://api.apify.com/v2/acts/benthepythondev~craigslist-real-estate-scraper/run-sync-get-dataset-items"
)
MAX_LISTINGS = 500

CSV_COLUMNS = [
    "post_id",
    "url",
    "title",
    "price",
    "bedrooms",
    "bathrooms",
    "sqft",
    "neighborhood",
    "location",
    "by_owner",
    "lead_score",
    "priceVsMedianPct",
    "possibleScam",
    "contactObfuscated",
    "posting_date",
    "changeType",
    "previousPrice",
    "priceDropAmount",
    "priceDropPct",
    "status",
]


def parse_csv_arg(value: str) -> List[str]:
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def build_request(
    actor_mode: str = "search",
    city: str = "sfbay",
    category: str = "apa",
    listing_type: str = "all",
    min_price: Optional[int] = None,
    max_price: Optional[int] = None,
    min_bedrooms: Optional[int] = None,
    search_query: Optional[str] = None,
    postal_code: Optional[str] = None,
    search_distance: int = 0,
    urls: Optional[List[str]] = None,
    max_listings: int = 10,
    include_photos: bool = False,
    include_contact_info: bool = True,
    include_lead_score: bool = True,
    only_new: bool = False,
    track_price_drops: bool = True,
    monitor_id: Optional[str] = None,
    seed_only: bool = False,
    memory: int = 512,
    timeout: int = 240,
    max_charge: float = 0.5,
) -> Tuple[str, str, Dict[str, Any]]:
    if actor_mode not in ("search", "direct_urls"):
        raise ValueError(f"Unsupported actor mode: {actor_mode}")
    qs = urlencode(
        {
            "memory": int(memory),
            "timeout": int(timeout),
            "maxTotalChargeUsd": f"{max(0.01, float(max_charge)):.4f}",
        }
    )
    if actor_mode == "direct_urls":
        targets = urls or []
        if not targets:
            raise ValueError("--urls is required in direct mode")
        payload: Dict[str, Any] = {
            "mode": "direct_urls",
            "listingUrls": targets,
            "maxListings": max(1, min(MAX_LISTINGS, len(targets))),
            "includePhotos": bool(include_photos),
            "includeContactInfo": bool(include_contact_info),
            "includeLeadScore": bool(include_lead_score),
        }
        return "POST", f"{RUN_SYNC_URL}?{qs}", payload

    payload = {
        "mode": "search",
        "city": city,
        "category": category,
        "listingType": listing_type,
        "maxListings": max(1, min(MAX_LISTINGS, int(max_listings))),
        "includePhotos": bool(include_photos),
        "includeContactInfo": bool(include_contact_info),
        "includeLeadScore": bool(include_lead_score),
    }
    if min_price is not None:
        payload["minPrice"] = max(0, int(min_price))
    if max_price is not None:
        payload["maxPrice"] = max(0, int(max_price))
    if min_bedrooms is not None:
        payload["minBedrooms"] = max(0, min(10, int(min_bedrooms)))
    if search_query:
        payload["searchQuery"] = search_query
    if postal_code:
        payload["postalCode"] = postal_code
    if search_distance:
        payload["searchDistance"] = max(0, min(100, int(search_distance)))
    if only_new:
        payload["onlyNew"] = True
        payload["trackPriceDrops"] = bool(track_price_drops)
        payload["seedOnly"] = bool(seed_only)
        if monitor_id:
            payload["monitorId"] = monitor_id
    return "POST", f"{RUN_SYNC_URL}?{qs}", payload


def execute_request(
    token: str,
    method: str,
    url: str,
    body: Optional[Dict[str, Any]] = None,
    timeout: int = 240,
) -> Tuple[int, float, List[Dict[str, Any]]]:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = Request(url, data=data, headers=headers, method=method)
    started = time.monotonic()
    try:
        with urlopen(req, timeout=timeout) as resp:
            status = resp.status
            raw = resp.read().decode("utf-8")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"HTTP {exc.code} from Craigslist Real Estate Scraper: {detail}") from None
    except URLError as exc:
        raise RuntimeError(f"Network error contacting Craigslist Real Estate Scraper: {exc}") from None
    elapsed = round(time.monotonic() - started, 2)
    parsed = json.loads(raw)
    rows = parsed if isinstance(parsed, list) else [parsed]
    return status, elapsed, rows


def write_csv(rows: List[Dict[str, Any]], output_path: str) -> None:
    with open(output_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch Craigslist real estate listings through the Apify Actor.")
    parser.add_argument("--mode", choices=["search", "monitor", "direct"], default="search")
    parser.add_argument("--city", default="sfbay")
    parser.add_argument("--category", choices=["apa", "roo", "rea", "sub", "vac"], default="apa")
    parser.add_argument("--listing-type", choices=["all", "owner", "dealer"], default="all")
    parser.add_argument("--min-price", type=int, default=None)
    parser.add_argument("--max-price", type=int, default=None)
    parser.add_argument("--min-bedrooms", type=int, default=None)
    parser.add_argument("--search-query", default=None)
    parser.add_argument("--postal-code", default=None)
    parser.add_argument("--search-distance", type=int, default=0)
    parser.add_argument("--urls", default="")
    parser.add_argument("--max-listings", type=int, default=10)
    parser.add_argument("--include-photos", action="store_true")
    parser.add_argument("--no-contact-info", dest="include_contact_info", action="store_false", default=True)
    parser.add_argument("--no-lead-score", dest="include_lead_score", action="store_false", default=True)
    parser.add_argument("--monitor-id", default="")
    parser.add_argument("--no-price-drops", dest="track_price_drops", action="store_false", default=True)
    parser.add_argument("--seed-only", action="store_true")
    parser.add_argument("--memory", type=int, default=512)
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--max-charge", type=float, default=0.5)
    parser.add_argument("--csv-out", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    actor_mode = "direct_urls" if args.mode == "direct" else "search"
    only_new = args.mode == "monitor"
    method, url, body = build_request(
        actor_mode=actor_mode,
        city=args.city,
        category=args.category,
        listing_type=args.listing_type,
        min_price=args.min_price,
        max_price=args.max_price,
        min_bedrooms=args.min_bedrooms,
        search_query=args.search_query,
        postal_code=args.postal_code,
        search_distance=args.search_distance,
        urls=parse_csv_arg(args.urls),
        max_listings=args.max_listings,
        include_photos=args.include_photos,
        include_contact_info=args.include_contact_info,
        include_lead_score=args.include_lead_score,
        only_new=only_new,
        track_price_drops=args.track_price_drops,
        monitor_id=args.monitor_id or None,
        seed_only=args.seed_only,
        memory=args.memory,
        timeout=args.timeout,
        max_charge=args.max_charge,
    )

    if args.dry_run:
        print(
            json.dumps(
                {
                    "dryRun": True,
                    "method": method,
                    "url": url,
                    "headers": {"Authorization": "Bearer $APIFY_TOKEN", "Accept": "application/json"},
                    "body": body,
                },
                indent=2,
            )
        )
        return 0

    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        print("Error: set APIFY_TOKEN in your environment first.", file=sys.stderr)
        return 2
    status, elapsed, rows = execute_request(token, method, url, body, timeout=max(60, args.timeout))
    print(f"# HTTP {status} | {len(rows)} rows | {elapsed}s", file=sys.stderr)
    if args.csv_out:
        write_csv(rows, args.csv_out)
        print(f"# Wrote CSV to {args.csv_out}", file=sys.stderr)
    print(json.dumps(rows, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
