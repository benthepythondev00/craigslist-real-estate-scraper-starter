import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import fetch_craigslist  # noqa: E402

SAMPLE_ROWS = json.loads((ROOT / "examples" / "sample-output.json").read_text(encoding="utf-8"))
SAMPLE_ROW = SAMPLE_ROWS[0]
MONITOR_ROW = dict(SAMPLE_ROW, changeType="price_drop", previousPrice=595000, priceDropAmount=25000, priceDropPct=4.2)


def resolve_dot_path(payload, path: str):
    cur = payload
    for part in path.split("."):
        if part.isdigit():
            cur = cur[int(part)]
        else:
            cur = cur[part]
    return cur


class StarterRepoTests(unittest.TestCase):
    def test_python_search_request_clamps_and_sets_filters(self) -> None:
        method, url, body = fetch_craigslist.build_request(
            actor_mode="search",
            city="sfbay",
            category="rea",
            listing_type="owner",
            min_price=200000,
            max_price=900000,
            min_bedrooms=2,
            max_listings=999,
            include_photos=False,
            include_lead_score=True,
            max_charge=0.75,
        )
        self.assertEqual(method, "POST")
        self.assertIn("maxTotalChargeUsd=0.7500", url)
        self.assertEqual(body["mode"], "search")
        self.assertEqual(body["listingType"], "owner")
        self.assertEqual(body["maxListings"], 500)
        self.assertEqual(body["minBedrooms"], 2)
        self.assertFalse(body["includePhotos"])
        self.assertNotIn("onlyNew", body)

    def test_python_monitor_request_sets_state_flags(self) -> None:
        method, url, body = fetch_craigslist.build_request(
            actor_mode="search",
            city="sfbay",
            category="apa",
            max_price=4000,
            only_new=True,
            track_price_drops=True,
            monitor_id="sfbay-2br-rentals",
            seed_only=True,
        )
        self.assertEqual(method, "POST")
        self.assertTrue(body["onlyNew"])
        self.assertTrue(body["trackPriceDrops"])
        self.assertEqual(body["monitorId"], "sfbay-2br-rentals")
        self.assertTrue(body["seedOnly"])
        self.assertEqual(body["maxPrice"], 4000)

    def test_python_monitor_request_can_disable_price_drops(self) -> None:
        _, _, body = fetch_craigslist.build_request(
            actor_mode="search", city="newyork", category="rea", only_new=True, track_price_drops=False
        )
        self.assertTrue(body["onlyNew"])
        self.assertFalse(body["trackPriceDrops"])
        self.assertFalse(body["seedOnly"])

    def test_python_direct_request_requires_and_uses_urls(self) -> None:
        method, url, body = fetch_craigslist.build_request(
            actor_mode="direct_urls",
            urls=["https://sfbay.craigslist.org/sfc/apa/d/example/7831089144.html"],
            include_lead_score=True,
        )
        self.assertEqual(method, "POST")
        self.assertEqual(body["mode"], "direct_urls")
        self.assertEqual(len(body["listingUrls"]), 1)
        self.assertEqual(body["maxListings"], 1)
        with self.assertRaises(ValueError):
            fetch_craigslist.build_request(actor_mode="direct_urls", urls=[])

    def test_csv_writer_handles_real_and_monitor_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rows.csv"
            fetch_craigslist.write_csv([SAMPLE_ROW, MONITOR_ROW], str(path))
            with path.open(encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["post_id"], "8005920528")
        self.assertEqual(rows[0]["lead_score"], "77")
        self.assertEqual(rows[1]["changeType"], "price_drop")
        self.assertEqual(rows[1]["priceDropAmount"], "25000")

    def test_clay_enrichment_template_paths_resolve_against_real_row(self) -> None:
        raw = (ROOT / "clay" / "craigslist-clay-enrichment.json").read_text(encoding="utf-8")
        self.assertNotIn("apify_api_", raw.casefold())
        self.assertNotIn("listingrail", raw.casefold())
        tpl = json.loads(raw)
        self.assertEqual(tpl["actor"], "benthepythondev/craigslist-real-estate-scraper")
        for key, preset in tpl["templates"].items():
            for fp in preset["fieldPaths"]:
                _ = resolve_dot_path([SAMPLE_ROW], fp)
        self.assertIn("run-sync-get-dataset-items", tpl["templates"]["marketListingSearch"]["endpoint"])

    def test_n8n_workflow_payload_and_digest_code(self) -> None:
        wf = json.loads((ROOT / "n8n" / "craigslist-fsbo-monitor.json").read_text(encoding="utf-8"))
        node_names = {node["name"] for node in wf["nodes"]}
        for source, targets in wf["connections"].items():
            self.assertIn(source, node_names)
            for group in targets.values():
                for links in group:
                    for link in links:
                        self.assertIn(link["node"], node_names)
        http = next(n for n in wf["nodes"] if n["name"] == "Run Craigslist Scraper")
        self.assertIn("benthepythondev~craigslist-real-estate-scraper/run-sync-get-dataset-items", http["parameters"]["url"])
        body = json.loads(http["parameters"]["body"])
        self.assertTrue(body["onlyNew"])
        self.assertTrue(body["trackPriceDrops"])
        self.assertTrue(body["seedOnly"])
        self.assertEqual(body["monitorId"], "sfbay-fsbo-under-900k")

        code = next(n for n in wf["nodes"] if n["name"] == "Build change digest")["parameters"]["jsCode"]
        script = (
            "import fs from 'node:fs';"
            "const code = process.argv[1];"
            "const row = JSON.parse(fs.readFileSync('examples/sample-output.json','utf8'))[0];"
            "const monitor = { ...row, changeType: 'price_drop', previousPrice: 595000, priceDropAmount: 25000, priceDropPct: 4.2 };"
            "const fn = new Function('$input', code);"
            "const ok = fn({ all: () => [{ json: [monitor] }] });"
            "if (ok.length !== 1 || ok[0].json.dropCount !== 1) throw new Error('bad digest');"
            "if (!ok[0].json.digest.includes('price drop')) throw new Error('missing price drop label');"
            "const empty = fn({ all: () => [{ json: [] }] });"
            "if (empty.length !== 0) throw new Error('empty run should stop');"
        )
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", script, code], cwd=ROOT, capture_output=True, text=True
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

    def test_node_starter_builder_and_dry_run(self) -> None:
        node_script = (
            "import assert from 'node:assert/strict';"
            "import { buildRequest, parseArgs } from './node/fetch_craigslist.mjs';"
            "const r = buildRequest(parseArgs(['--city','sfbay','--category','rea','--listing-type','owner','--max-listings','999']));"
            "assert.equal(r.method, 'POST');"
            "assert.equal(r.body.maxListings, 500);"
            "assert.equal(r.body.listingType, 'owner');"
            "const m = buildRequest(parseArgs(['--mode','monitor','--city','newyork','--category','apa','--monitor-id','nyc-rentals','--seed-only']));"
            "assert.equal(m.body.onlyNew, true);"
            "assert.equal(m.body.monitorId, 'nyc-rentals');"
            "assert.equal(m.body.seedOnly, true);"
            "const d = buildRequest(parseArgs(['--mode','direct','--urls','https://sfbay.craigslist.org/sfc/apa/d/example/7831089144.html']));"
            "assert.equal(d.body.mode, 'direct_urls');"
            "assert.equal(d.body.listingUrls.length, 1);"
        )
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", node_script], cwd=ROOT, capture_output=True, text=True
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)

        py_dry = subprocess.run(
            [sys.executable, "python/fetch_craigslist.py", "--dry-run", "--city", "sfbay", "--max-listings", "3"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(py_dry.returncode, 0, py_dry.stderr)
        payload = json.loads(py_dry.stdout)
        self.assertTrue(payload["dryRun"])
        self.assertEqual(payload["body"]["city"], "sfbay")

        node_dry = subprocess.run(
            ["node", "node/fetch_craigslist.mjs", "--dry-run", "--city", "sfbay", "--max-listings", "3"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(node_dry.returncode, 0, node_dry.stderr)
        self.assertTrue(json.loads(node_dry.stdout)["dryRun"])

    def test_readme_links_back_to_actor_and_has_no_off_platform_promos(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://apify.com/benthepythondev/craigslist-real-estate-scraper", text)
        self.assertIn("https://github.com/benthepythondev00/craigslist-real-estate-scraper-starter", text)
        self.assertIn("n8n/craigslist-fsbo-monitor.json", text)
        self.assertIn("clay/craigslist-clay-enrichment.json", text)
        self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", text)
        for bad in ("listingrail", "rapidapi.com", "stripe.com", "gumroad.com", "paypal.com", "api.market"):
            self.assertNotIn(bad, text.casefold())

    def test_bundle_has_no_committed_api_keys(self) -> None:
        for rel in ("clay/craigslist-clay-enrichment.json", "n8n/craigslist-fsbo-monitor.json"):
            raw = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("apify_api_", raw.casefold())


if __name__ == "__main__":
    unittest.main()
