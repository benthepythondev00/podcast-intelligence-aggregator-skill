---
name: podcast-intelligence
description: Search Apple Podcasts (iTunes) and parse podcast RSS feeds for show metadata, genres, artwork, feed URLs and full episode lists with titles, descriptions, publish dates, durations and audio enclosure URLs through the Podcast Intelligence Aggregator Apify Actor. Use for podcast research, ad placement, market analysis, content tracking and podcast datasets.
---

# Podcast Intelligence

## What this skill does

Podcast Intelligence runs the public [Podcast Intelligence Aggregator Apify Actor](https://apify.com/benthepythondev/podcast-intelligence-aggregator) and returns one structured JSON object per podcast. It combines the free iTunes Search API (Apple Podcasts catalog) with each show's public RSS feed, so a row carries `title`, `artist`, `description`, `artwork_url`, `feed_url`, `country`, `primary_genre`, `genres`, `track_count`, `itunes_url`, `content_advisory`, `rss_data` and an `episodes` array with titles, show notes, publish dates, durations, season and episode numbers and audio enclosure URLs. No API key, login or browser is needed for the upstream sources.

Use it when a task asks for podcasts by keyword, genre or country, a specific show by Apple Podcasts ID or RSS URL, episode lists with audio links, or a podcast dataset for ads, research or benchmarking. Do not use it for private or paid-subscriber feeds, transcripts, downloads of audio files, or listening analytics that RSS does not expose.

## Output fields

Top-level keys on a full row (search or lookup with episodes enabled):

| Field | Type | Meaning |
| --- | --- | --- |
| `itunes_id` | integer or null | Apple Podcasts collection ID (absent in `direct_urls` mode) |
| `title` | string | Show title |
| `artist` | string | Artist or publisher name |
| `description` | string | iTunes show description |
| `artwork_url` | string | Cover art URL (600 px or 100 px) |
| `feed_url` | string | RSS feed URL |
| `country` | string | iTunes store country of the listing |
| `primary_genre` | string | iTunes primary genre |
| `genres` | array | iTunes genre labels |
| `track_count` | integer | Episode count reported by iTunes |
| `release_date` | string or null | iTunes release date |
| `itunes_url` | string or null | Apple Podcasts page |
| `content_advisory` | string or null | iTunes content advisory |
| `rss_data` | object | Feed metadata: `title`, `description`, `link`, `language`, `author`, `image_url`, `categories`, `copyright`, `last_updated`, `episode_count`, `episodes` |
| `total_episodes` | integer | Entry count in the RSS feed (full row only) |
| `episodes` | array | Up to `maxEpisodesPerPodcast` episodes (full row only) |

Each episode has `title`, `description`, `link`, `published`, `published_parsed`, `guid`, `duration`, `enclosure` (`url`, `type`, `length`), `season`, `episode_number`, `episode_type` and `explicit`. Full types and mode differences are in [references/output-fields.md](references/output-fields.md).

A run that finds nothing returns one row `{"status": "no_results", "message": "The run finished and found no results for this input."}` instead of an empty dataset. Check for that before reading podcast keys.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/account/integrations) and export it as `APIFY_TOKEN`, or sign in with the Apify CLI (`apify login`).
2. Install this skill:

```bash
npx skills add benthepythondev00/podcast-intelligence-aggregator-skill --skill podcast-intelligence -y
```

3. Or connect to the Actor directly through the Apify MCP server:

`https://mcp.apify.com/?tools=benthepythondev/podcast-intelligence-aggregator`

## Cost rule

The Actor charges `$0.03` per returned result on the Apify Free plan (`$30.00` per 1,000 results) plus a `$0.00005` one-time Actor Start event. Paid Apify plans pay less per result: `$0.027` on Bronze, `$0.0255` on Silver and `$0.024` on Gold. Each podcast row is one result, including rows whose RSS feed failed and fell back to iTunes metadata. A run with no matches also returns one `no_results` item and is billed as one result. Before the first paid run, state the estimated cost (3 podcasts is about `$0.09005`) and cap the run with `maxTotalChargeUsd`. The bundled script sets the cap from the expected row count and accepts an explicit `--max-charge-usd`.

## Quick start with the bundled script

The script uses only the Python standard library.

```bash
export APIFY_TOKEN=...
python3 skills/podcast-intelligence/scripts/query_podcast.py \
  --query "technology" --country US --max-results 3 --max-episodes 5
```

Preview the request and cost cap without spending:

```bash
python3 skills/podcast-intelligence/scripts/query_podcast.py \
  --query "technology" --country US --max-results 3 --max-episodes 5 --dry-run
```

Other modes:

```bash
# Look up shows by Apple Podcasts ID (1 to 20 IDs)
python3 skills/podcast-intelligence/scripts/query_podcast.py \
  --mode lookup_ids --podcast-ids 1200361736,1535809341 --max-episodes 3

# Parse public RSS feeds directly (1 to 10 URLs)
python3 skills/podcast-intelligence/scripts/query_podcast.py \
  --mode direct_urls --feed-urls https://anchor.fm/s/da3296d4/podcast/rss --max-episodes 5
```

Useful flags: `--mode search|lookup_ids|direct_urls`, `--query`, `--country`, `--language`, `--genre-id`, `--genre` (local substring filter), `--no-episodes`, `--max-episodes` (1 to 50), `--max-results` (1 to 200), `--max-charge-usd`, `--timeout`, `--output rows.json`, `--token`. Run `--help` for the full list.

Two upstream behaviors the script works around:

- The Actor passes `genreId` to the iTunes Search API, but the podcast endpoint currently returns the same results with or without it (verified 2026-12-16). Use `--genre "True Crime"` to filter returned rows locally on `primary_genre`, `genres` and `rss_data.categories`.
- `language` is sent to iTunes as `lang`, which does not restrict results by episode language. Use `--language en` (or `es`, `fr`, `de`) to filter returned rows locally on `rss_data.language`.

## Actor inputs

The Actor reads these keys (see [references/actor-inputs.md](references/actor-inputs.md)):

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `mode` | string | `search` | `search` (iTunes), `lookup_ids` (Apple Podcasts IDs) or `direct_urls` (RSS feeds) |
| `searchQuery` | string | `technology` | Required in `search` mode |
| `country` | string | `US` | iTunes store country code |
| `language` | string | empty | Passed to iTunes as `lang`; not a strict filter |
| `genreId` | integer | empty | Passed to iTunes; currently ignored by the podcast endpoint, filter locally |
| `maxResults` | integer | `3` | 1 to 200 podcasts in search mode |
| `feedUrls` | array | `[]` | 1 to 10 RSS URLs in `direct_urls` mode |
| `podcastIds` | array | `[]` | 1 to 20 iTunes IDs in `lookup_ids` mode |
| `includeEpisodes` | boolean | `true` | Full RSS episode parsing in `search` and `lookup_ids` modes |
| `maxEpisodesPerPodcast` | integer | `10` | 1 to 50 episodes per podcast |

Direct synchronous API example:

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~podcast-intelligence-aggregator/run-sync-get-dataset-items?timeout=300&maxTotalChargeUsd=0.09005" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"mode":"search","searchQuery":"technology","country":"US","maxResults":3,"includeEpisodes":true,"maxEpisodesPerPodcast":5}'
```

`maxTotalChargeUsd` goes in the URL query string, never in the JSON body.

## Workflow

1. Pick the mode: `search` for discovery, `lookup_ids` for exact shows, `direct_urls` when you already hold feed URLs.
2. Keep `maxEpisodesPerPodcast` small while exploring; raising it does not raise the number of billed results (billing is per podcast row), but larger feeds take longer to parse.
3. Estimate cost from the expected row count (`rows * $0.03 + $0.00005` on Free) and run with `maxTotalChargeUsd` set.
4. Check for the `no_results` row before reading fields, and treat a row without `episodes` as metadata-only (RSS fetch failed or episodes were disabled).
5. Verify consequential facts (advertiser, cadence, episode links) on the linked `itunes_url` or `feed_url`. RSS content belongs to each publisher; check their terms before republishing show notes or audio URLs.

## References

- [references/actor-inputs.md](references/actor-inputs.md): input keys, per-mode behavior, request mapping, limits, cost cap and empty results.
- [references/output-fields.md](references/output-fields.md): every top-level, RSS and episode field, plus mode differences.
- [references/podcast-queries.md](references/podcast-queries.md): search terms, Apple Podcasts ID lookup, genre IDs, RSS feed notes, rights and upstream limits.
- [examples/input-search.json](examples/input-search.json): runnable Actor input.
- [examples/real-sample-output.json](examples/real-sample-output.json): two live rows from the iTunes Search API and their RSS feeds.

## Attribution

Built by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Live Actor, pricing and input schema: [Podcast Intelligence Aggregator on Apify](https://apify.com/benthepythondev/podcast-intelligence-aggregator). Related Apify Actors: [Spotify Podcast Scraper](https://apify.com/benthepythondev/spotify-podcast-scraper), [RSS Feed Scraper](https://apify.com/benthepythondev/rss-feed-scraper), [YouTube Transcript Scraper](https://apify.com/benthepythondev/youtube-transcript-scraper).
