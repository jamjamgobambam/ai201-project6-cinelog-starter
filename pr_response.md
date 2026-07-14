# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist` to `add_to_watchlist` in the watchlist service and route so the watchlist API follows the same verb-to-noun naming style as `add_to_collection`.
**How I verified:** Searched for stale `save_to_watchlist` references and ran the test suite.

## Comment 2 — Deduplication
**What I did:** Updated `add_to_watchlist` to check for an existing `WatchlistEntry` with the same `user_id` and `film_id` before creating a new row. If one already exists, it raises the same duplicate-entry error pattern used by `add_to_collection`.
**How I verified:** Added a watchlist deduplication test that calls `add_to_watchlist` twice for the same user and film, verifies the second call raises, and confirms only one watchlist entry exists.

## Comment 3 — Missing test
**What I did:** Added a watchlist test for the case where `film_id` does not exist in the database, following the existing collection-service test pattern.
**How I verified:** The test confirms `add_to_watchlist` raises `FilmNotFoundError` and does not create a `WatchlistEntry` for the missing film.

## Comment 4 — Default visibility
**My position:** We should default watchlist visibility to private (`public=False`).
**Reasoning:** A watchlist reflects personal taste and intent, so users should make an explicit choice before that information is shared publicly. Privacy-by-default gives users more control and builds trust, especially while visibility settings are still being established.
**Tradeoff acknowledged:** The tradeoff is that fewer watchlists will be publicly visible by default, which may reduce social proof and slow discovery early on. I think that is acceptable because public sharing should come from intentional opt-in behavior rather than an inherited default. We can still encourage sharing later through clear UI prompts or profile settings.

## Comment 5 — Sort order
**My position:** I agree that watchlists should default to date-added order, with the most recently added films first.

**Reasoning:** A watchlist is usually an active planning tool, so recent additions are likely to be the most relevant things a user wants to revisit. For now, I think `date_added desc` is the better default because it matches the most common watchlist workflow: "what did I recently save to watch later?"

**Engagement with reviewer's point:** I agree with the reviewer's point and think this should be the default behavior. The tradeoff is discoverability: if a user is looking for a specific film, alphabetical order can be easier because they may not remember when they added it. Long term, the best solution would be a `sort by` option so users can switch between recently added, alphabetical, and possibly other views.

## Comment 6 — Rebase
**What conflicted:** a refactor changed film ID from integers to UUIDs
**How I resolved it:**
**How I verified no conflict remains:**

## PR Description
This PR adds watchlist support so users can save films they want to watch later and retrieve their saved watchlist. The watchlist service validates that the film exists before saving it, prevents duplicate watchlist entries for the same user and film, and returns saved films with watchlist metadata like `date_added` and `public`.

Design decisions:
Watchlist entries default to private (`public=False`) so users explicitly choose when to share personal watch intent. The default watchlist ordering is newest-first by `date_added`, because recent saves are usually the most relevant in a planning-oriented list. Alphabetical sorting may be useful for finding a specific film later, so a future `sort by` option would be a good follow-up.

Manual testing:
1. Start the Flask app.
2. Send `POST /watchlist/<user_id>/add` with a valid `film_id` and confirm the film is added with `public` set to `false`.
3. Send the same request again and confirm the duplicate is rejected instead of creating another entry.
4. Send `POST /watchlist/<user_id>/add` with a missing `film_id` and confirm the request fails with a film-not-found error.
5. Send `GET /watchlist/<user_id>` and confirm the watchlist returns films in newest-first `date_added` order.
6. Run the automated test suite with `python -m pytest`.
