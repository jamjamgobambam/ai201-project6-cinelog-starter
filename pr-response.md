# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used AI tools to quickly understand the structure of the `add_to_collection()` function in `services/collection_service.py` to correctly implement the deduplication logic for `add_to_watchlist()`. I also used AI as a devil's advocate to stress-test my reasoning for the default visibility and sort order decisions, which helped me refine my arguments regarding privacy tradeoffs and the purpose of a watchlist.

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist` to `add_to_watchlist` in `services/watchlist_service.py` and updated its usage in `routes/watchlist/watchlist.py`.
**How I verified:** I searched for all instances of `save_to_watchlist` across the codebase using `grep` and ensured they were all updated. I also ran `pytest` on the test suite to ensure no imports were broken.

## Comment 2 — Deduplication
**What I did:** Added a deduplication check in `add_to_watchlist()` that queries `WatchlistEntry` for an existing combination of `user_id` and `film_id`. If one exists, it raises a custom `AlreadyInWatchlistError`.
**How I verified:** I reviewed the `add_to_collection()` function in `collection_service.py` to match its exact deduplication pattern. I then wrote a test in `test_watchlist.py` to ensure duplicates are rejected properly.

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` and added a test `test_add_to_watchlist_nonexistent_film_raises` that attempts to add a fake film UUID and asserts that a `FilmNotFoundError` is raised.
**How I verified:** I ran `.venv/bin/pytest tests/test_watchlist.py -v` and confirmed the test passes successfully, matching the behavior of the equivalent collection test.

## Comment 4 — Default visibility
**My position:** Keep `public=True` as the default.
**Reasoning:** CineLog is fundamentally a social platform where discovering films through other users is a core feature. Setting watchlists to public by default encourages social sharing and engagement, allowing users to see what their friends plan to watch and spark conversations.
**Tradeoff acknowledged:** This prioritizes social engagement over strict privacy. Users who want their watchlists to remain private have to manually opt-out by changing the visibility, which some might overlook if they assume their future watch plans are private by default.

## Comment 5 — Sort order
**My position:** Change the sort order to date-added (newest first) instead of alphabetical.
**Reasoning:** A watchlist functions primarily as a queue or an inbox of intent. When users add a film, it is usually because it recently caught their interest, so they want to see it at the top of their list. Alphabetical sorting scatters newly added films, making it harder for users to quickly find what they just saved.
**Engagement with reviewer's point:** The reviewer correctly notes that users expect to see what they just added at the top. While alphabetical sorting might make sense for a massive, permanent library (like a collection), a watchlist is often ephemeral and dynamic, making chronological sorting much more practical.

## Comment 6 — Rebase
**What conflicted:**
**How I resolved it:**
**How I verified no conflict remains:**

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->
