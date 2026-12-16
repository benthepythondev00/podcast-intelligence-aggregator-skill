"""Offline tests for the Podcast Intelligence Aggregator agent skill package."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "podcast-intelligence"
SKILL_MD = SKILL_DIR / "SKILL.md"
SCRIPT = SKILL_DIR / "scripts" / "query_podcast.py"
ACTOR_URL = "https://apify.com/benthepythondev/podcast-intelligence-aggregator"

sys.path.insert(0, str(SKILL_DIR / "scripts"))
import query_podcast as q  # noqa: E402


class FrontmatterTests(unittest.TestCase):
    def setUp(self):
        self.text = SKILL_MD.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", self.text, re.S)
        self.assertIsNotNone(m, "SKILL.md must start with YAML frontmatter")
        self.meta = {}
        for line in m.group(1).splitlines():
            key, _, value = line.partition(":")
            self.meta[key.strip()] = value.strip()
        self.body = m.group(2)

    def test_name_format(self):
        self.assertEqual(self.meta.get("name"), "podcast-intelligence")
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.meta["name"]), 64)

    def test_description(self):
        desc = self.meta.get("description", "")
        self.assertTrue(20 <= len(desc) <= 1024, len(desc))
        for word in ("Apple Podcasts", "RSS", "Apify"):
            self.assertIn(word, desc)

    def test_progressive_disclosure(self):
        self.assertLess(len(self.text.splitlines()), 220)
        self.assertIn("references/actor-inputs.md", self.body)
        self.assertIn("references/output-fields.md", self.body)
        self.assertIn("examples/real-sample-output.json", self.body)

    def test_public_prose_hygiene(self):
        for path in [
            SKILL_MD, ROOT / "README.md", ROOT / "llms.txt",
            SKILL_DIR / "references" / "actor-inputs.md",
            SKILL_DIR / "references" / "output-fields.md",
            SKILL_DIR / "references" / "podcast-queries.md",
        ]:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash in {path.name}")
            self.assertNotIn("\u2013", text, f"en dash in {path.name}")
            self.assertNotIn("github.io", text)
            self.assertNotIn("stripe.com", text)
            self.assertNotIn("gumroad", text)
            self.assertNotIn("rapidapi", text.lower())
            self.assertNotIn("paypal.com", text.lower())

    def test_attribution_and_cost(self):
        self.assertIn(ACTOR_URL, self.text)
        self.assertIn("0.03", self.text)
        self.assertIn("maxTotalChargeUsd", self.text)
        self.assertIn("genreId", self.text)
        self.assertIn("maxEpisodesPerPodcast", self.text)


class ScriptTests(unittest.TestCase):
    def args(self, **over):
        base = dict(
            mode="search", query="technology", country="US", language="", genre_id=None,
            genre="", max_results=3, feed_urls="", podcast_ids="", no_episodes=False,
            max_episodes=10, max_charge_usd=None, timeout=300, token=None,
            dry_run=True, output=None,
        )
        base.update(over)
        return argparse.Namespace(**base)

    def test_search_payload_and_validation(self):
        payload = q.build_payload(self.args(query="  technology  "))
        self.assertEqual(payload, {
            "mode": "search",
            "searchQuery": "technology",
            "country": "US",
            "maxResults": 3,
            "includeEpisodes": True,
            "maxEpisodesPerPodcast": 10,
        })
        self.assertEqual(q.build_payload(self.args(country="GB"))["country"], "GB")
        self.assertEqual(q.build_payload(self.args(language=" en "))["language"], "en")
        self.assertEqual(q.build_payload(self.args(genre_id=1488))["genreId"], 1488)
        self.assertFalse(q.build_payload(self.args(no_episodes=True))["includeEpisodes"])
        with self.assertRaises(ValueError):
            q.build_payload(self.args(query="   "))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(mode="louvre"))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(max_results=0))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(max_results=201))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(max_episodes=0))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(max_episodes=51))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(query="x" * 2001))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(genre_id=0))

    def test_lookup_payload_and_validation(self):
        payload = q.build_payload(self.args(mode="lookup_ids", podcast_ids="1200361736, 1535809341"))
        self.assertEqual(payload, {
            "mode": "lookup_ids",
            "podcastIds": [1200361736, 1535809341],
            "country": "US",
            "includeEpisodes": True,
            "maxEpisodesPerPodcast": 10,
        })
        self.assertFalse(q.build_payload(
            self.args(mode="lookup_ids", podcast_ids="1200361736", no_episodes=True)
        )["includeEpisodes"])
        with self.assertRaises(ValueError):
            q.build_payload(self.args(mode="lookup_ids", podcast_ids=""))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(mode="lookup_ids", podcast_ids="abc"))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(mode="lookup_ids", podcast_ids="0"))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(mode="lookup_ids", podcast_ids=",".join(str(i) for i in range(1, 22))))

    def test_direct_urls_payload_and_validation(self):
        payload = q.build_payload(self.args(
            mode="direct_urls",
            feed_urls="https://anchor.fm/s/da3296d4/podcast/rss, https://feeds.megaphone.fm/CNE9949763468",
        ))
        self.assertEqual(payload, {
            "mode": "direct_urls",
            "feedUrls": [
                "https://anchor.fm/s/da3296d4/podcast/rss",
                "https://feeds.megaphone.fm/CNE9949763468",
            ],
            "maxEpisodesPerPodcast": 10,
        })
        with self.assertRaises(ValueError):
            q.build_payload(self.args(mode="direct_urls", feed_urls=""))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(mode="direct_urls", feed_urls="ftp://example.com/feed.xml"))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(
                mode="direct_urls",
                feed_urls=",".join(f"https://example.com/{i}.xml" for i in range(11)),
            ))

    def test_cost_cap(self):
        self.assertEqual(q.cost_cap({"mode": "search", "maxResults": 10}, None), 0.30005)
        self.assertEqual(q.cost_cap({"mode": "search", "maxResults": 1}, None), 0.03005)
        self.assertEqual(q.cost_cap({"mode": "lookup_ids", "podcastIds": [1, 2]}, None), 0.06005)
        self.assertEqual(q.cost_cap({"mode": "direct_urls", "feedUrls": ["https://example.com/f.xml"]}, None), 0.03005)
        self.assertEqual(q.cost_cap({"mode": "search", "maxResults": 10}, 0.25), 0.25)
        with self.assertRaises(ValueError):
            q.cost_cap({"mode": "search", "maxResults": 10}, 0)
        with self.assertRaises(ValueError):
            q.cost_cap({"mode": "search", "maxResults": 10}, -1)

    def test_dry_run_cli(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--query", "technology", "--max-results", "5", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["body"], {
            "mode": "search", "searchQuery": "technology", "country": "US",
            "maxResults": 5, "includeEpisodes": True, "maxEpisodesPerPodcast": 10,
        })
        self.assertEqual(out["max_total_charge_usd"], 0.15005)
        self.assertEqual(out["estimated_cost_usd"], 0.15005)
        self.assertNotIn("APIFY_TOKEN=", proc.stdout)
        self.assertNotIn("Bearer ey", proc.stdout)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--mode", "lookup_ids", "--podcast-ids", "1200361736",
             "--max-episodes", "3", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out["body"]["podcastIds"], [1200361736])
        self.assertEqual(out["body"]["maxEpisodesPerPodcast"], 3)
        self.assertEqual(out["max_total_charge_usd"], 0.03005)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--mode", "direct_urls",
             "--feed-urls", "https://anchor.fm/s/da3296d4/podcast/rss", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out["body"]["mode"], "direct_urls")
        self.assertEqual(out["max_total_charge_usd"], 0.03005)

    def test_missing_query_exits_2(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--max-results", "5", "--dry-run"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("required", proc.stderr)

    def test_missing_token_exits_2(self):
        env = {k: v for k, v in os.environ.items() if k != "APIFY_TOKEN"}
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--query", "technology", "--max-results", "1"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("APIFY_TOKEN", proc.stderr)

    def test_local_filters(self):
        rows = [
            {"title": "A", "primary_genre": "Technology", "genres": ["Technology"],
             "rss_data": {"language": "en-us", "categories": ["Tech News"]}},
            {"title": "B", "primary_genre": "Comedy", "genres": ["Comedy"],
             "rss_data": {"language": "de", "categories": ["Stand-Up"]}},
            {"title": "C", "primary_genre": "True Crime", "genres": ["True Crime"]},
            {"status": "no_results", "message": "none"},
        ]
        self.assertEqual([r.get("title") for r in q.local_filters(rows, genre="true crime")], ["C", None])
        self.assertEqual([r.get("title") for r in q.local_filters(rows, genre="comedy")], ["B", None])
        self.assertEqual([r.get("title") for r in q.local_filters(rows, language="en")], ["A", None])
        self.assertEqual([r.get("title") for r in q.local_filters(rows, language="de")], ["B", None])
        self.assertEqual(len(q.local_filters(rows, genre="Technology", language="en")), 2)
        self.assertEqual(len(q.local_filters(rows)), 4)


class BundleTests(unittest.TestCase):
    def test_snapshot_contract(self):
        snap = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snap["actor"], "benthepythondev/podcast-intelligence-aggregator")
        self.assertEqual(snap["store_url"], ACTOR_URL)
        self.assertTrue(snap["actor_id"])
        prices = {e["event"]: e["price_usd"] for e in snap["pricing_events"]}
        self.assertEqual(prices.get("apify-default-dataset-item"), 0.03)
        self.assertEqual(prices.get("apify-actor-start"), 0.00005)

    def test_sample_output(self):
        rows = json.loads(
            (SKILL_DIR / "examples" / "real-sample-output.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual({r["itunes_id"] for r in rows}, {1480583664, 1143630029})
        required = {
            "itunes_id", "title", "artist", "description", "artwork_url", "feed_url",
            "country", "primary_genre", "genres", "track_count", "release_date",
            "itunes_url", "content_advisory", "rss_data", "total_episodes", "episodes",
        }
        episode_fields = {
            "title", "description", "link", "published", "published_parsed", "guid",
            "duration", "enclosure", "season", "episode_number", "episode_type", "explicit",
        }
        rss_fields = {
            "title", "description", "link", "language", "author", "image_url",
            "categories", "copyright", "last_updated", "episode_count", "episodes",
        }
        for row in rows:
            self.assertTrue(required.issubset(row), sorted(required - set(row)))
            self.assertTrue(row["artwork_url"].startswith("https://"))
            self.assertTrue(row["feed_url"].startswith("https://"))
            self.assertEqual(len(row["episodes"]), 2)
            self.assertTrue(rss_fields.issubset(row["rss_data"]))
            for episode in row["episodes"]:
                self.assertTrue(episode_fields.issubset(episode))
                self.assertTrue(episode["enclosure"]["url"].startswith("https://"))

    def test_input_example(self):
        inp = json.loads(
            (SKILL_DIR / "examples" / "input-search.json").read_text(encoding="utf-8")
        )
        self.assertEqual(inp["mode"], "search")
        self.assertEqual(inp["maxResults"], 3)
        self.assertEqual(inp["maxEpisodesPerPodcast"], 5)

    def test_docs_install_and_links(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        for text in (readme, llms):
            self.assertIn("npx skills add benthepythondev00/podcast-intelligence-aggregator-skill", text)
            self.assertIn(ACTOR_URL, text)

    def test_no_prohibited_links_in_bundle(self):
        bad = ("github.io", "stripe.com", "gumroad.com", "rapidapi.com", "paypal.com",
               "api.market", "whop.com")
        for path in ROOT.rglob("*"):
            if not path.is_file() or "tests" in path.parts or path.suffix == ".pyc":
                continue
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            for needle in bad:
                self.assertNotIn(needle, text, f"{needle} in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main()
