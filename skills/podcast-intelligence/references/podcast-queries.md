# Podcast query notes

## Modes and when to use each

- `search` runs an iTunes keyword search (`term`) and returns up to `maxResults` shows. Use it for discovery by topic, format or audience, for example `technology`, `true crime`, `personal finance` or `startup interviews`.
- `lookup_ids` resolves Apple Podcasts collection IDs with the iTunes lookup endpoint. Use it when you already know the show. Every Apple Podcasts URL contains the ID: `https://podcasts.apple.com/us/podcast/the-daily/id1200361736` uses `1200361736`. The show `The Joe Budden Podcast` uses `1535809341`. IDs are store-scoped; pass the matching `country`.
- `direct_urls` parses RSS feeds without iTunes. Use it for shows missing from Apple Podcasts, feeds from other directories, or feeds you already collected. The feed URL is often visible on the show's website or in the page source of its Apple Podcasts page.

## Query terms that work

iTunes matches free-text terms across show titles, artists and descriptions. Short, specific terms return cleaner sets:

- Topic: `technology`, `true crime`, `personal finance`, `history`, `health`
- Audience or format: `startup interviews`, `daily news`, `comedy`, `sleep stories`
- Show or publisher: `The Daily`, `NPR`, `Wired`
- Use `country` (`US`, `GB`, `CA`, `AU`, `DE`, `FR`, `ES`, `IT`, `JP`) to change the storefront. The same query returns different rankings per store.

## Apple Podcasts genre IDs

Apple publishes the podcast genre tree at `https://itunes.apple.com/WebObjects/MZStoreServices.woa/ws/genres?id=26`. Verified IDs on 2026-12-16:

| Genre | ID | Genre | ID |
| --- | --- | --- | --- |
| Arts | 1301 | News | 1489 |
| Business | 1321 | Science | 1533 |
| Comedy | 1303 | Society & Culture | 1324 |
| Education | 1304 | Sports | 1545 |
| Fiction | 1483 | Technology | 1318 |
| Health & Fitness | 1512 | True Crime | 1488 |
| History | 1487 | TV & Film | 1309 |
| Kids & Family | 1305 | Music | 1310 |

The Actor input schema lists `News (1311)`, which is not the current Apple News genre ID (`1489`). The ID matters less than the upstream behavior below: on 2026-12-16 the iTunes podcast search endpoint returned identical results with `genreId=1303` and without any `genreId`, even when the query was `technology`. Treat `genreId` as a hint that may be enforced later and filter returned rows on `primary_genre`, `genres` and `rss_data.categories` (the bundled CLI `--genre` flag).

## RSS feed notes

- Public RSS feeds are XML (RSS 2.0 or Atom) with channel metadata and one item per episode. The Actor reads `title`, `description`/`subtitle`, `link`, `language`, `author`, `image`, `categories`, `copyright`, `updated` and the item fields documented in [output-fields.md](output-fields.md).
- Feed item counts include trailers, bonuses and archived episodes, so `total_episodes` can exceed `track_count` from iTunes (for example a feed with 2557 entries and an iTunes `trackCount` of 2000).
- Episode `description` usually contains HTML from the publisher. Strip tags before displaying it if you render show notes.
- Feeds behind a login, paywall, tokenized URL or bot challenge cannot be parsed. Feeds that redirect more than a few hops or return non-XML error pages also fail; in `search` and `lookup_ids` mode the Actor keeps the iTunes metadata row, and in `direct_urls` mode the URL produces no row.
- `maxEpisodesPerPodcast` caps parsed episodes at 50. It does not cap `total_episodes` or the feed's `episode_count`.
- The iTunes Search API documentation is at `https://performance-partners.apple.com/search-api`. Apple's podcast RSS requirements are at `https://podcasters.apple.com/support/823-podcast-requirements`.

## Limits to expect

- `maxResults` is clamped to 1 through 200 per search run. Use `lookup_ids` (20 IDs per run) or `direct_urls` (10 feeds per run) for longer lists.
- Each podcast row is one billed result at `$0.03` on the Free plan (`$0.027` Bronze, `$0.0255` Silver, `$0.024` Gold), plus one `$0.00005` Actor Start event. If a feed fails and the iTunes row is kept, that row is still billed. A `no_results` row is billed as one result.
- `includeEpisodes: false` is faster and returns iTunes metadata only; it does not avoid the per-row price.
- Search results come from Apple's public iTunes Search API and RSS feeds come from each publisher. Do not assume a feed permits commercial reuse: check the publisher's terms and the `copyright` field before republishing descriptions, artwork or audio URLs.
