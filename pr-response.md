# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`, including the docstring. Updated the import and call site in `routes/watchlist/watchlist.py`.
**How I verified:** Project-wide search for `save_to_watchlist` returned no remaining matches. Confirmed the only call sites were the definition, the route import, and the route POST handler .

## Comment 2 — Deduplication
**What I did:** Added `AlreadyInWatchlistError` and a pre-insert lookup in `add_to_watchlist()`, matching `add_to_collection()`: query by `user_id` + `film_id`, raise if an entry already exists. Updated the watchlist route to return 409 on duplicates (and 404 on missing films), same as the collection route.
**How I verified:** Compared the new check and exception handling against `add_to_collection()` / `routes/collection.py`. Confirmed a duplicate add raises `AlreadyInWatchlistError` before a second row is created.

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` with the same `app` / `sample_user` fixtures as `tests/test_collection.py`, and added `test_add_to_watchlist_nonexistent_film_raises` mirroring `test_add_to_collection_nonexistent_film_raises` (assert `FilmNotFoundError` for a nonexistent film id). Used integer `99999` as the fake id because watchlist film ids are still integers on this branch.
**How I verified:**

## Comment 4 — Default visibility
**My position:**
**Reasoning:**
**Tradeoff acknowledged:**

## Comment 5 — Sort order
**My position:**
**Reasoning:**
**Engagement with reviewer's point:**

## Comment 6 — Rebase
**What conflicted:**
**How I resolved it:**
**How I verified no conflict remains:**

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->
