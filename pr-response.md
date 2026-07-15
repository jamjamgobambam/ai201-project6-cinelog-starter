# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` (function definition and docstring). Updated the only call site in `routes/watchlist/watchlist.py` — both the import line and the call inside `add_film()`. Also corrected the `film_id` type in the docstring from `int` to `str` since it was still labelled as the pre-refactor integer type.

**How I verified:** Used a project-wide search for `save_to_watchlist` to confirm zero remaining references after the rename. Ran `pytest tests/ -v` — all 4 existing tests passed.

## Comment 2 — Deduplication
**What I did:** Added an `AlreadyInWatchlistError` exception class to `services/watchlist_service.py`, following the same pattern as `AlreadyInCollectionError` in `collection_service.py`. Inside `add_to_watchlist()`, added a `WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()` check before creating the entry — identical in structure to the check in `add_to_collection()`. If an entry already exists, `AlreadyInWatchlistError` is raised. Updated `routes/watchlist/watchlist.py` to import `AlreadyInWatchlistError` and return HTTP 409 when it is raised, matching the 409 pattern used in `routes/collection.py`.

**How I verified:** Ran `pytest tests/ -v` — all 5 tests passed (4 collection + 1 new watchlist test). The deduplication logic mirrors `add_to_collection()` exactly, which already has a passing duplicate test proving the pattern works.

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` with `test_add_to_watchlist_nonexistent_film_raises`. The test follows the exact same structure as `test_add_to_collection_nonexistent_film_raises` in `test_collection.py`: uses the same `app`, `sample_user`, and `sample_film` fixtures (replicated locally), passes a UUID-shaped fake film id `"00000000-0000-0000-0000-000000000000"`, and asserts that `FilmNotFoundError` is raised via `pytest.raises`.

**How I verified:** Ran `pytest tests/test_watchlist.py -v` — 1 passed. Then ran `pytest tests/ -v` — all 5 passed.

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
