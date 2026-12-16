# Output fields

Every podcast is one JSON object in the default dataset. `search` and `lookup_ids` rows with episodes enabled carry both iTunes and RSS keys. A `search` or `lookup_ids` row without episodes carries only the iTunes keys listed first. A `direct_urls` row carries `feed_url` plus the RSS keys and no iTunes keys.

## iTunes keys

| Field | Type | Source |
| --- | --- | --- |
| `itunes_id` | integer or null | `collectionId` |
| `title` | string | `collectionName` |
| `artist` | string | `artistName` |
| `description` | string | `description` |
| `artwork_url` | string | `artworkUrl600` or `artworkUrl100` |
| `feed_url` | string | `feedUrl` |
| `country` | string | `country` (for example `USA`) |
| `primary_genre` | string | `primaryGenreName` |
| `genres` | array of strings | `genres` |
| `track_count` | integer | `trackCount` |
| `release_date` | string or null | `releaseDate` |
| `itunes_url` | string or null | `collectionViewUrl` |
| `content_advisory` | string or null | `contentAdvisoryRating` |

## RSS keys

These are added when the RSS feed is parsed. `rss_data` repeats the feed metadata, including its own `episodes` list; the top-level `episodes` list is the one to read.

| Field | Type | Source |
| --- | --- | --- |
| `rss_data` | object | Feed metadata and episodes parsed from the RSS XML |
| `total_episodes` | integer | `len(feed.entries)` before the episode cap |
| `episodes` | array | First `maxEpisodesPerPodcast` feed entries |

`rss_data` keys:

| Field | Type | Source |
| --- | --- | --- |
| `title` | string | Feed title |
| `description` | string | Feed description or subtitle |
| `link` | string | Feed website link |
| `language` | string | Feed language (for example `en-us`) |
| `author` | string | Feed author or iTunes author |
| `image_url` | string | Feed image or iTunes image URL |
| `categories` | array of strings | Feed tags and iTunes categories, deduplicated |
| `copyright` | string | Feed copyright line |
| `last_updated` | string | Feed updated value |
| `episode_count` | integer | Number of entries in the feed |
| `episodes` | array | Same episode rows as the top-level `episodes` list |

## Episode keys

| Field | Type | Source |
| --- | --- | --- |
| `title` | string | Episode title |
| `description` | string | Episode description or summary (often HTML from the publisher) |
| `link` | string | Episode page URL |
| `published` | string | Raw published date string |
| `published_parsed` | string or null | ISO 8601 datetime when the feed date parses |
| `guid` | string | Episode GUID or ID |
| `duration` | string | iTunes duration value, often `H:MM:SS` or seconds as text |
| `enclosure` | object or null | First enclosure with `url`, `type` and `length` |
| `season` | string, integer or null | iTunes season |
| `episode_number` | string, integer or null | iTunes episode number |
| `episode_type` | string or null | `full`, `trailer` or `bonus` when the feed declares it |
| `explicit` | string or boolean | iTunes explicit flag, `"no"` when absent |

## Mode differences

| Mode | iTunes keys | `rss_data`, `total_episodes`, `episodes` |
| --- | --- | --- |
| `search`, `includeEpisodes: true` | yes | yes, when the show has a `feed_url` and the feed parses |
| `search`, `includeEpisodes: false` | yes | no |
| `lookup_ids`, `includeEpisodes: true` | yes | yes, when the show has a `feed_url` and the feed parses |
| `lookup_ids`, `includeEpisodes: false` | yes | no |
| `direct_urls` | no | yes (feed parsing is always on) |

When a feed fetch fails in `search` or `lookup_ids` mode, the row is still pushed with the iTunes keys only. Check for `episodes` before assuming it exists.

## Empty result row

A run that finds nothing returns a single object without podcast keys:

```json
{
  "status": "no_results",
  "message": "The run finished and found no results for this input."
}
```

Check for `status == "no_results"` before reading podcast fields. A failed run returns no row and the API call reports the failure.

## Sample rows

[../examples/real-sample-output.json](../examples/real-sample-output.json) contains two rows from a live `search` run (`technology`, US, 2 results, 2 episodes each) built by the Actor's own scraper against the live iTunes Search API and the publishers' RSS feeds: `Elon Musk Podcast` (iTunes ID `1480583664`) and `What's New` (iTunes ID `1143630029`).
