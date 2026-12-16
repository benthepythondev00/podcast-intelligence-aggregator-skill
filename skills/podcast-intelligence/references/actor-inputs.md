# Actor inputs

The [Podcast Intelligence Aggregator Actor](https://apify.com/benthepythondev/podcast-intelligence-aggregator) reads these input keys. Values outside the limits are clamped or rejected by the Actor.

| Key | Type | Default | Limit or behavior |
| --- | --- | --- | --- |
| `mode` | string | `search` | `search`, `lookup_ids` or `direct_urls`. Other values are rejected by the Standby server and fall through to no results in normal runs. |
| `searchQuery` | string | `technology` | iTunes search term, required in `search` mode. Empty queries fail the run. |
| `country` | string | `US` | iTunes store country code (`US`, `GB`, `CA`, `AU`, `FR`, `DE`, `ES`, `IT`, `JP`, and so on). |
| `language` | string | empty | Passed to the iTunes Search API as `lang`. It does not restrict results by episode language, so filter returned rows on `rss_data.language` (the bundled CLI `--language` flag does this locally). |
| `genreId` | integer | empty | Passed to the iTunes Search API as `genreId`. On 2026-12-16 the podcast endpoint returned identical results with and without it, so filter locally on genre labels (the bundled CLI `--genre` flag does this). |
| `maxResults` | integer | `3` | Search mode only, clamped to 1 through 200. |
| `feedUrls` | array of strings | `[]` | `direct_urls` mode only, trimmed to the first 10 URLs. At least one is required. |
| `podcastIds` | array of integers | `[]` | `lookup_ids` mode only, trimmed to the first 20 IDs. At least one is required. |
| `includeEpisodes` | boolean | `true` | In `search` and `lookup_ids` modes, parse each show's RSS feed and include `rss_data`, `total_episodes` and `episodes`. Set `false` for iTunes metadata only. `direct_urls` mode always parses the feed. |
| `maxEpisodesPerPodcast` | integer | `10` | Clamped to 1 through 50. Applies to every mode. |
| `debugMode` | boolean | `false` | Adds debug logging in the Actor log. |

## Request mapping

- `search`: `GET https://itunes.apple.com/search?term=<searchQuery>&media=podcast&entity=podcast&country=<country>&limit=<maxResults>` with `lang=<language>` and `genreId=<genreId>` added when set. Results are normalized to the iTunes fields and, when `includeEpisodes` is true and a `feedUrl` exists, each show's RSS feed is parsed.
- `lookup_ids`: `GET https://itunes.apple.com/lookup?id=<id>&media=podcast&entity=podcast&country=<country>` for each ID. Missing IDs produce no row.
- `direct_urls`: each feed URL is fetched and parsed directly; no iTunes call is made, so rows have no `itunes_id`, `itunes_url`, `primary_genre` or iTunes `country`.
- If an individual RSS feed fails in `search` or `lookup_ids` mode, the Actor pushes the iTunes row without episodes instead of dropping the result. `direct_urls` failures produce no row and are written to the run log.

## Direct API call

The synchronous endpoint returns dataset rows directly:

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~podcast-intelligence-aggregator/run-sync-get-dataset-items?timeout=300&maxTotalChargeUsd=0.09005" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"mode":"search","searchQuery":"technology","country":"US","maxResults":3,"includeEpisodes":true,"maxEpisodesPerPodcast":5}'
```

`maxTotalChargeUsd` is a query parameter, not a body field. The default cap from the bundled script is `rows * 0.03 + 0.00005` rounded to five decimals, which covers the Free plan price plus the start event. On paid Apify plans the per-result price is lower (`$0.027` Bronze, `$0.0255` Silver, `$0.024` Gold).

## Errors and empty runs

- A run that pushes no rows ends as SUCCEEDED with one row: `{"status": "no_results", "message": "The run finished and found no results for this input."}`. Treat that row as an empty result, not podcast data, and budget one dataset item for it.
- A failed run returns no row. The synchronous endpoint reports the failure with a non-2xx status.
- In `search` mode, a query with no iTunes matches produces the `no_results` row. In `lookup_ids` mode, every unknown ID produces the same single row. In `direct_urls` mode, unparseable feeds produce the same single row once all URLs fail.

## Standby HTTP API

The Actor also runs in Apify Standby mode with GET and POST on the container root. Query or JSON body keys match the input keys, and an optional `?limit=N` caps `maxResults` to at most 200 (default 20 when the query has no `maxResults`). Standby returns HTTP 400 with an `error` string for invalid input and HTTP 404 when no podcasts are found; normal runs return a `no_results` dataset row instead. Charging is the same per returned row.
