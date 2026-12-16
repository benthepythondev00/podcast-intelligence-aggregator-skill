# Podcast Intelligence: Agent Skill (SKILL.md) for coding agents

Podcast Intelligence Aggregator is an Apify Actor that searches Apple Podcasts (iTunes) and parses public podcast RSS feeds. It returns one structured row per podcast with show metadata, genres, artwork, feed URL and an episode list carrying titles, show notes, publish dates, durations and audio enclosure URLs. This repository packages it as a portable agent skill (`skills/podcast-intelligence/SKILL.md`) so Claude Code, Cursor, Codex, Gemini CLI and other agents that load Agent Skills can find podcasts, pull episode lists and build podcast datasets without writing iTunes or RSS parsing code.

The skill teaches an agent when to use the Actor, which input keys it reads, what each paid run costs and how to cap it. The bundled Python script uses only the standard library, prints JSON rows, supports search, ID lookup and direct RSS modes, can filter results by genre or language locally, and can write rows to a file.

## Install

```bash
npx skills add benthepythondev00/podcast-intelligence-aggregator-skill --skill podcast-intelligence -y
```

Requires an Apify API token in `APIFY_TOKEN` (or the Apify CLI sign-in) for live runs. A dry run needs no token.

## Quick start

```bash
export APIFY_TOKEN=...
python3 skills/podcast-intelligence/scripts/query_podcast.py \
  --query "technology" --country US --max-results 3 --max-episodes 5
```

Preview the exact request and cost cap without spending:

```bash
python3 skills/podcast-intelligence/scripts/query_podcast.py \
  --query "technology" --country US --max-results 3 --max-episodes 5 --dry-run
```

Filter returned rows by genre or episode language without extra Actor cost:

```bash
python3 skills/podcast-intelligence/scripts/query_podcast.py \
  --query "true crime" --genre "True Crime" --language en --max-results 10
```

Look up exact shows by Apple Podcasts ID or parse RSS feeds directly:

```bash
python3 skills/podcast-intelligence/scripts/query_podcast.py \
  --mode lookup_ids --podcast-ids 1200361736,1535809341 --max-episodes 3

python3 skills/podcast-intelligence/scripts/query_podcast.py \
  --mode direct_urls --feed-urls https://anchor.fm/s/da3296d4/podcast/rss --max-episodes 5
```

The Actor is billed at `$0.03` per returned podcast row plus a `$0.00005` start event on the Apify Free plan (`$30.00` per 1,000 rows; paid plans pay `$0.027` Bronze, `$0.0255` Silver, `$0.024` Gold). State the estimated cost before the first paid run and keep the `maxTotalChargeUsd` cap.

## What is inside

| File | Contents |
| --- | --- |
| [skills/podcast-intelligence/SKILL.md](skills/podcast-intelligence/SKILL.md) | Skill instructions with YAML frontmatter (`name`, `description`) and progressive disclosure to references. |
| [skills/podcast-intelligence/scripts/query_podcast.py](skills/podcast-intelligence/scripts/query_podcast.py) | Standard-library CLI: validates inputs, estimates cost, enforces a charge cap, calls the Apify REST API, applies local filters and prints or saves JSON rows. |
| [skills/podcast-intelligence/references/actor-inputs.md](skills/podcast-intelligence/references/actor-inputs.md) | Actor input keys, per-mode behavior, request mapping, limits, errors and cost. |
| [skills/podcast-intelligence/references/output-fields.md](skills/podcast-intelligence/references/output-fields.md) | Every top-level, RSS and episode field, mode differences and the empty result row. |
| [skills/podcast-intelligence/references/podcast-queries.md](skills/podcast-intelligence/references/podcast-queries.md) | Query patterns, Apple Podcasts IDs, verified genre IDs, RSS feed notes and rights. |
| [skills/podcast-intelligence/examples/real-sample-output.json](skills/podcast-intelligence/examples/real-sample-output.json) | Two live rows from the iTunes Search API and the publishers' RSS feeds. |
| [scripts/generate_snapshot.py](scripts/generate_snapshot.py) | Refreshes `data/actor.json` from the public Apify Store API and fails on drift with `--check`. |
| [tests/test_skill.py](tests/test_skill.py) | Offline checks for frontmatter, links, script mapping, cost caps, local filters, snapshot consistency and sample rows. |

## Data source and limits

The Actor calls the iTunes Search API (`itunes.apple.com`) and fetches public RSS feeds. Neither needs an API key. Two upstream behaviors are worth knowing before you rely on a filter:

- The Actor passes `genreId` to the iTunes Search API, but on 2026-12-16 the podcast endpoint returned identical results with and without it. Filter returned rows on `primary_genre`, `genres` or `rss_data.categories` with the bundled `--genre` flag.
- `language` is sent to iTunes as `lang`, which does not restrict results by episode language. The bundled `--language` flag filters returned rows on `rss_data.language` instead.

A run with no matches returns one row with `status: "no_results"` rather than an empty dataset, and that row counts as a dataset item. A row without `episodes` means episodes were disabled or the feed could not be parsed; the iTunes metadata is still present in `search` and `lookup_ids` mode.

## Verify locally

```bash
python3 -m unittest discover -s tests -v
python3 scripts/generate_snapshot.py --check
```

The test suite is offline. `generate_snapshot.py --check` calls the public Apify Store API and confirms the committed metadata still matches the live Actor.

## Attribution and live product

Built and maintained by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Run the Actor, read pricing, or connect it through MCP:

- Actor page: https://apify.com/benthepythondev/podcast-intelligence-aggregator
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/podcast-intelligence-aggregator
- Markdown twin: https://apify.com/benthepythondev/podcast-intelligence-aggregator.md

Related Apify Actors: [Spotify Podcast Scraper](https://apify.com/benthepythondev/spotify-podcast-scraper), [RSS Feed Scraper](https://apify.com/benthepythondev/rss-feed-scraper), [YouTube Transcript Scraper](https://apify.com/benthepythondev/youtube-transcript-scraper).

## License

MIT for the skill package and scripts. Podcast metadata and episode content come from Apple Podcasts and each publisher's RSS feed; review Apple's terms and each publisher's rights before redistributing records, show notes or audio URLs.
