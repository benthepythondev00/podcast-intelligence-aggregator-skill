#!/usr/bin/env python3
"""Run the Podcast Intelligence Aggregator Apify Actor from the command line.

Standard library only. Prints podcast rows as JSON. Use --dry-run to see the
exact request and cost cap without making a paid call. The optional local
filters (--genre, --language) filter the rows returned by the Actor and do not
increase the charge.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

ACTOR = "benthepythondev~podcast-intelligence-aggregator"
API_BASE = "https://api.apify.com/v2"
PRICE_PER_RESULT_USD = 0.03
START_PRICE_USD = 0.00005
MAX_RESULTS_LIMIT = 200
MAX_EPISODES_LIMIT = 50
MAX_FEEDS = 10
MAX_IDS = 20
MODES = ("search", "lookup_ids", "direct_urls")


def _split_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


def build_payload(args: argparse.Namespace) -> dict:
    mode = args.mode
    if mode not in MODES:
        raise ValueError(f"--mode must be one of {', '.join(MODES)}")
    if not 1 <= args.max_episodes <= MAX_EPISODES_LIMIT:
        raise ValueError(f"--max-episodes must be between 1 and {MAX_EPISODES_LIMIT}")

    country = (args.country or "US").strip() or "US"

    if mode == "search":
        query = (args.query or "").strip()
        if not query:
            raise ValueError("--query is required in search mode")
        if len(query) > 2000:
            raise ValueError("--query is too long (2000 characters max)")
        if not 1 <= args.max_results <= MAX_RESULTS_LIMIT:
            raise ValueError(f"--max-results must be between 1 and {MAX_RESULTS_LIMIT}")
        payload = {
            "mode": "search",
            "searchQuery": query,
            "country": country,
            "maxResults": args.max_results,
            "includeEpisodes": not args.no_episodes,
            "maxEpisodesPerPodcast": args.max_episodes,
        }
        language = (args.language or "").strip()
        if language:
            payload["language"] = language
        if args.genre_id is not None:
            if args.genre_id <= 0:
                raise ValueError("--genre-id must be a positive integer")
            payload["genreId"] = args.genre_id
        return payload

    if mode == "lookup_ids":
        raw_ids = _split_list(args.podcast_ids)
        if not raw_ids:
            raise ValueError("--podcast-ids is required in lookup_ids mode")
        if len(raw_ids) > MAX_IDS:
            raise ValueError(f"--podcast-ids accepts at most {MAX_IDS} IDs")
        ids = []
        for raw in raw_ids:
            try:
                parsed = int(raw)
            except ValueError as exc:
                raise ValueError(f"--podcast-ids contains a non-integer value: {raw!r}") from exc
            if parsed <= 0:
                raise ValueError(f"--podcast-ids must be positive integers: {raw!r}")
            ids.append(parsed)
        return {
            "mode": "lookup_ids",
            "podcastIds": ids,
            "country": country,
            "includeEpisodes": not args.no_episodes,
            "maxEpisodesPerPodcast": args.max_episodes,
        }

    feeds = _split_list(args.feed_urls)
    if not feeds:
        raise ValueError("--feed-urls is required in direct_urls mode")
    if len(feeds) > MAX_FEEDS:
        raise ValueError(f"--feed-urls accepts at most {MAX_FEEDS} URLs")
    for url in feeds:
        if not url.lower().startswith(("http://", "https://")):
            raise ValueError(f"--feed-urls must be http(s) URLs: {url!r}")
    return {
        "mode": "direct_urls",
        "feedUrls": feeds,
        "maxEpisodesPerPodcast": args.max_episodes,
    }


def expected_rows(payload: dict) -> int:
    if payload["mode"] == "search":
        return payload["maxResults"]
    if payload["mode"] == "lookup_ids":
        return len(payload["podcastIds"])
    return len(payload["feedUrls"])


def cost_cap(payload: dict, max_charge_usd: float | None) -> float:
    if max_charge_usd is not None:
        if max_charge_usd <= 0:
            raise ValueError("--max-charge-usd must be greater than 0")
        return round(max_charge_usd, 5)
    estimate = expected_rows(payload) * PRICE_PER_RESULT_USD + START_PRICE_USD
    return round(max(START_PRICE_USD, estimate), 5)


def local_filters(rows: list, genre: str = "", language: str = "") -> list:
    genre_q = (genre or "").strip().lower()
    lang_q = (language or "").strip().lower()
    kept = []
    for row in rows:
        if row.get("status") == "no_results":
            kept.append(row)
            continue
        rss = row.get("rss_data") if isinstance(row.get("rss_data"), dict) else {}
        if genre_q:
            labels = [str(row.get("primary_genre") or "")]
            labels += [str(g) for g in (row.get("genres") or [])]
            labels += [str(c) for c in (rss.get("categories") or [])]
            if not any(genre_q in label.lower() for label in labels if label):
                continue
        if lang_q:
            row_lang = str(rss.get("language") or "").lower()
            if not row_lang.startswith(lang_q):
                continue
        kept.append(row)
    return kept


def run_request(payload: dict, cap: float, timeout: int, token: str,
                base: str = API_BASE) -> list:
    query = urllib.parse.urlencode({"timeout": timeout, "maxTotalChargeUsd": cap})
    url = f"{base}/acts/{ACTOR}/run-sync-get-dataset-items?{query}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "podcast-intelligence-skill/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout + 30) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"Apify API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify API request failed: {exc.reason}") from exc
    data = json.loads(body) if body.strip() else []
    if not isinstance(data, list):
        raise RuntimeError(f"unexpected Apify response: {body[:400]}")
    return data


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Run the Podcast Intelligence Aggregator Apify Actor and print JSON rows.",
        epilog="Cost: $0.03 per podcast row plus a $0.00005 start event on the Apify Free plan.",
    )
    p.add_argument("--mode", default="search", choices=list(MODES),
                   help="search (iTunes), lookup_ids (Apple Podcasts IDs) or direct_urls (RSS feeds).")
    p.add_argument("--query", default=None,
                   help='iTunes search term in search mode, e.g. "technology" or "true crime".')
    p.add_argument("--country", default="US",
                   help="iTunes store country code (default US).")
    p.add_argument("--language", default="",
                   help="Language code sent to iTunes as lang and applied as a local filter on rss_data.language.")
    p.add_argument("--genre-id", type=int, default=None,
                   help="iTunes genre ID sent to the Actor (the podcast endpoint currently ignores it).")
    p.add_argument("--genre", default="",
                   help="Local genre substring filter applied to returned rows, e.g. 'True Crime'.")
    p.add_argument("--max-results", type=int, default=3,
                   help="Maximum podcasts to return in search mode (1-200, default 3).")
    p.add_argument("--feed-urls", default="",
                   help="Comma-separated RSS feed URLs for direct_urls mode (1-10).")
    p.add_argument("--podcast-ids", default="",
                   help="Comma-separated Apple Podcasts IDs for lookup_ids mode (1-20).")
    p.add_argument("--no-episodes", action="store_true",
                   help="Return iTunes metadata only (includeEpisodes=false) in search and lookup_ids modes.")
    p.add_argument("--max-episodes", type=int, default=10,
                   help="Maximum episodes parsed per podcast (1-50, default 10).")
    p.add_argument("--max-charge-usd", type=float,
                   help="Explicit maxTotalChargeUsd cap. Default is rows * $0.03 + $0.00005.")
    p.add_argument("--timeout", type=int, default=300,
                   help="Apify run timeout in seconds (default 300).")
    p.add_argument("--token", default=None,
                   help="Apify API token. Defaults to the APIFY_TOKEN environment variable.")
    p.add_argument("--dry-run", action="store_true",
                   help="Print the request body and cost cap without calling Apify.")
    p.add_argument("--output", default=None,
                   help="Write the returned JSON rows to this file.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        payload = build_payload(args)
        estimate = round(expected_rows(payload) * PRICE_PER_RESULT_USD + START_PRICE_USD, 5)
        cap = cost_cap(payload, args.max_charge_usd)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "actor": ACTOR,
            "body": payload,
            "max_total_charge_usd": cap,
            "estimated_cost_usd": estimate,
            "local_filters": {
                "genre": (args.genre or "").strip(),
                "language": (args.language or "").strip(),
            },
            "note": ("genreId is passed to iTunes, which currently ignores it for podcasts; "
                     "use --genre to filter returned rows locally."),
        }, indent=2))
        return 0

    token = args.token or os.environ.get("APIFY_TOKEN")
    if not token:
        print("error: set APIFY_TOKEN or pass --token", file=sys.stderr)
        return 2
    try:
        rows = run_request(payload, cap, args.timeout, token)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    rows = local_filters(rows, args.genre, args.language)
    text = json.dumps(rows, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"wrote {len(rows)} rows to {args.output}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
