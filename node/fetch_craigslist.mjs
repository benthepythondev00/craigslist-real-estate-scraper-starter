#!/usr/bin/env node
/**
 * Zero-dependency Node.js 18+ starter for Craigslist Real Estate Scraper (run-sync API).
 *
 * Usage:
 *   export APIFY_TOKEN="apify_api_..."
 *   node node/fetch_craigslist.mjs --city sfbay --category rea --listing-type owner --min-price 200000 --max-price 900000 --min-bedrooms 2 --max-listings 5
 *   node node/fetch_craigslist.mjs --mode monitor --city sfbay --category apa --max-price 4000 --monitor-id sfbay-2br-rentals
 *   node node/fetch_craigslist.mjs --mode direct --urls "https://sfbay.craigslist.org/sfc/apa/d/example/7831089144.html"
 */

export const RUN_SYNC_URL =
	'https://api.apify.com/v2/acts/benthepythondev~craigslist-real-estate-scraper/run-sync-get-dataset-items';
export const MAX_LISTINGS = 500;

export const CSV_COLUMNS = [
	'post_id',
	'url',
	'title',
	'price',
	'bedrooms',
	'bathrooms',
	'sqft',
	'neighborhood',
	'location',
	'by_owner',
	'lead_score',
	'priceVsMedianPct',
	'possibleScam',
	'contactObfuscated',
	'posting_date',
	'changeType',
	'previousPrice',
	'priceDropAmount',
	'priceDropPct',
	'status',
];

export function parseArgs(argv) {
	const out = {
		mode: 'search',
		city: 'sfbay',
		category: 'apa',
		listingType: 'all',
		minPrice: undefined,
		maxPrice: undefined,
		minBedrooms: undefined,
		searchQuery: '',
		postalCode: '',
		searchDistance: 0,
		urls: '',
		maxListings: 10,
		includePhotos: false,
		includeContactInfo: true,
		includeLeadScore: true,
		monitorId: '',
		trackPriceDrops: true,
		seedOnly: false,
		memory: 512,
		timeout: 240,
		maxCharge: 0.5,
		csvOut: '',
		dryRun: false,
	};
	for (let i = 0; i < argv.length; i++) {
		const flag = argv[i];
		if (flag === '--mode') out.mode = argv[++i];
		else if (flag === '--city') out.city = argv[++i];
		else if (flag === '--category') out.category = argv[++i];
		else if (flag === '--listing-type') out.listingType = argv[++i];
		else if (flag === '--min-price') out.minPrice = Number(argv[++i]);
		else if (flag === '--max-price') out.maxPrice = Number(argv[++i]);
		else if (flag === '--min-bedrooms') out.minBedrooms = Number(argv[++i]);
		else if (flag === '--search-query') out.searchQuery = argv[++i];
		else if (flag === '--postal-code') out.postalCode = argv[++i];
		else if (flag === '--search-distance') out.searchDistance = Number(argv[++i]);
		else if (flag === '--urls') out.urls = argv[++i];
		else if (flag === '--max-listings') out.maxListings = Number(argv[++i]);
		else if (flag === '--include-photos') out.includePhotos = true;
		else if (flag === '--no-contact-info') out.includeContactInfo = false;
		else if (flag === '--no-lead-score') out.includeLeadScore = false;
		else if (flag === '--monitor-id') out.monitorId = argv[++i];
		else if (flag === '--no-price-drops') out.trackPriceDrops = false;
		else if (flag === '--seed-only') out.seedOnly = true;
		else if (flag === '--memory') out.memory = Number(argv[++i]);
		else if (flag === '--timeout') out.timeout = Number(argv[++i]);
		else if (flag === '--max-charge') out.maxCharge = Number(argv[++i]);
		else if (flag === '--csv-out') out.csvOut = argv[++i];
		else if (flag === '--dry-run') out.dryRun = true;
	}
	return out;
}

export function buildRequest(opts) {
	const actorMode = opts.mode === 'direct' ? 'direct_urls' : 'search';
	const url = new URL(RUN_SYNC_URL);
	url.searchParams.set('memory', String(Math.trunc(opts.memory || 512)));
	url.searchParams.set('timeout', String(Math.trunc(opts.timeout || 240)));
	url.searchParams.set('maxTotalChargeUsd', Math.max(0.01, Number(opts.maxCharge || 0.5)).toFixed(4));

	if (actorMode === 'direct_urls') {
		const targets = String(opts.urls || '')
			.split(',')
			.map((s) => s.trim())
			.filter(Boolean);
		if (targets.length === 0) throw new Error('--urls is required in direct mode');
		return {
			method: 'POST',
			url: url.toString(),
			body: {
				mode: 'direct_urls',
				listingUrls: targets,
				maxListings: Math.max(1, Math.min(MAX_LISTINGS, targets.length)),
				includePhotos: Boolean(opts.includePhotos),
				includeContactInfo: Boolean(opts.includeContactInfo),
				includeLeadScore: Boolean(opts.includeLeadScore),
			},
		};
	}

	const body = {
		mode: 'search',
		city: opts.city || 'sfbay',
		category: opts.category || 'apa',
		listingType: opts.listingType || 'all',
		maxListings: Math.max(1, Math.min(MAX_LISTINGS, Math.trunc(opts.maxListings || 10))),
		includePhotos: Boolean(opts.includePhotos),
		includeContactInfo: opts.includeContactInfo !== false,
		includeLeadScore: opts.includeLeadScore !== false,
	};
	if (Number.isFinite(opts.minPrice)) body.minPrice = Math.max(0, Math.trunc(opts.minPrice));
	if (Number.isFinite(opts.maxPrice)) body.maxPrice = Math.max(0, Math.trunc(opts.maxPrice));
	if (Number.isFinite(opts.minBedrooms)) body.minBedrooms = Math.max(0, Math.min(10, Math.trunc(opts.minBedrooms)));
	if (opts.searchQuery) body.searchQuery = opts.searchQuery;
	if (opts.postalCode) body.postalCode = opts.postalCode;
	if (Number(opts.searchDistance) > 0) body.searchDistance = Math.max(0, Math.min(100, Math.trunc(opts.searchDistance)));
	if (opts.mode === 'monitor') {
		body.onlyNew = true;
		body.trackPriceDrops = opts.trackPriceDrops !== false;
		body.seedOnly = Boolean(opts.seedOnly);
		if (opts.monitorId) body.monitorId = opts.monitorId;
	}
	return { method: 'POST', url: url.toString(), body };
}

function csvCell(value) {
	if (value === null || value === undefined) return '';
	if (typeof value === 'object') value = JSON.stringify(value);
	const text = String(value);
	return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

export function toCsv(rows) {
	const lines = [CSV_COLUMNS.join(',')];
	for (const row of rows) {
		lines.push(CSV_COLUMNS.map((key) => csvCell(row?.[key])).join(','));
	}
	return `${lines.join('\n')}\n`;
}

async function main() {
	const opts = parseArgs(process.argv.slice(2));
	const req = buildRequest(opts);
	if (opts.dryRun) {
		console.log(
			JSON.stringify(
				{
					dryRun: true,
					method: req.method,
					url: req.url,
					headers: { Authorization: 'Bearer $APIFY_TOKEN', Accept: 'application/json' },
					body: req.body ?? null,
				},
				null,
				2,
			),
		);
		return;
	}
	const token = (process.env.APIFY_TOKEN || '').trim();
	if (!token) {
		console.error('Error: set APIFY_TOKEN in your environment first.');
		process.exit(2);
	}
	const headers = { Authorization: `Bearer ${token}`, Accept: 'application/json', 'Content-Type': 'application/json' };
	const t0 = performance.now();
	const res = await fetch(req.url, { method: req.method, headers, body: JSON.stringify(req.body) });
	const elapsed = ((performance.now() - t0) / 1000).toFixed(2);
	if (!res.ok) {
		console.error(`HTTP ${res.status}: ${(await res.text()).slice(0, 400)}`);
		process.exit(1);
	}
	const raw = await res.json();
	const rows = Array.isArray(raw) ? raw : [raw];
	console.error(`# HTTP ${res.status} | ${rows.length} rows | ${elapsed}s`);
	if (opts.csvOut) {
		const { writeFile } = await import('node:fs/promises');
		await writeFile(opts.csvOut, toCsv(rows), 'utf8');
		console.error(`# Wrote CSV to ${opts.csvOut}`);
	}
	console.log(JSON.stringify(rows, null, 2));
}

if (import.meta.url === `file://${process.argv[1]}`) {
	main().catch((err) => {
		console.error(err.message);
		process.exit(1);
	});
}
