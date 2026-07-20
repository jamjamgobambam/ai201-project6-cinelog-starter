\# PR Response Doc — CineLog Watchlist Feature



\## AI Usage

<!-- Fill in at the end — how you used AI tools during this project -->



## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` (function definition and docstring), and updated the one call site in `routes/watchlist/watchlist.py` (both the import statement and the function call in `add_film()`), following the project's `verb_to_noun` naming convention already used by `add_to_collection()`.

**How I verified:** Ran `git grep -n "save_to_watchlist"` before making changes to find every reference (3 matches: definition + import + call site, both in `watchlist_service.py` and `watchlist.py`). After editing, reran the same grep and got zero matches, confirming no call sites were missed. Also ran `pytest tests/ -v` to confirm the existing test suite (4 tests in `test_collection.py`) still passed after the change.



## Comment 2 — Deduplication
**What I did:** Added an `AlreadyInWatchlistError` exception to `services/watchlist_service.py`, mirroring `AlreadyInCollectionError` in `collection_service.py`. Inside `add_to_watchlist()`, added a check that queries for an existing `WatchlistEntry` with the same `user_id` and `film_id` before creating a new one — if found, raises `AlreadyInWatchlistError` instead of silently creating a duplicate. Also updated `routes/watchlist/watchlist.py` to catch `FilmNotFoundError` (404) and `AlreadyInWatchlistError` (409) in a try/except block, since the route previously had no error handling at all.

**How I verified:** Modeled the check directly on `add_to_collection()`'s existing dedup logic (`CollectionEntry.query.filter_by(user_id=..., film_id=...).first()`), which already handles this exact case for the collection feature. Wrote `test_add_to_watchlist_duplicate_raises` in `tests/test_watchlist.py`, which adds a film once, then asserts a second identical call raises `AlreadyInWatchlistError`, and confirms only one entry exists in the database afterward. Test passes.


## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` and added `test_add_to_watchlist_nonexistent_film_raises`, modeled directly on `test_add_to_collection_nonexistent_film_raises` in `test_collection.py`. It calls `add_to_watchlist()` with a film_id that doesn't exist and asserts `FilmNotFoundError` is raised.

**How I verified:** Ran `pytest tests/test_watchlist.py -v` and confirmed the test passes, along with two other tests I added in the same file (`test_add_to_watchlist_creates_entry` for the happy path, and `test_add_to_watchlist_duplicate_raises` for Comment 2). Also ran the full suite (`pytest tests/ -v`) to confirm all 7 tests across both test files pass with no regressions.



\## Comment 4 — Default visibility

\*\*My position:\*\*

\*\*Reasoning:\*\*

\*\*Tradeoff acknowledged:\*\*



\## Comment 5 — Sort order

\*\*My position:\*\*

\*\*Reasoning:\*\*

\*\*Engagement with reviewer's point:\*\*



\## Comment 6 — Rebase

\*\*What conflicted:\*\*

\*\*How I resolved it:\*\*

\*\*How I verified no conflict remains:\*\*



\## PR Description

<!-- Written at the end — feature overview, design decisions, manual testing steps -->

