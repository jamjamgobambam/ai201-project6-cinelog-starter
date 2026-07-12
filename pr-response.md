# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` naming convention (consistent with `add_to_collection()` in the collection service). Updated the one call site in `routes/watchlist/watchlist.py` — both the import on line 8 and the call on line 32 — and updated the function docstring ("Save a film" → "Add a film").
**How I verified:** Ran `pytest tests/test_watchlist.py` to verify the watchlist service is still working as expected.

## Comment 2 — Deduplication
**What I did:** Added deduplication to `add_to_watchlist()` in `services/watchlist_service.py`, following the same pattern as `add_to_collection()`. Defined an `AlreadyInWatchlistError` exception and, before inserting, query for an existing `WatchlistEntry` matching the same `(user_id, film_id)` — if one exists, raise `AlreadyInWatchlistError` instead of silently creating a duplicate. Also documented the new exception in the function docstring.
**How I verified:** Added `tests/test_watchlist.py` and ran `pytest tests/test_watchlist.py` — 3 tests pass, including `test_add_to_watchlist_duplicate_raises`, which asserts the second add raises `AlreadyInWatchlistError` and that exactly one entry remains in the database.

## Comment 3 — Missing test
**What I did:** The missing-film test for the watchlist already exists in `tests/test_watchlist.py` as `test_add_to_watchlist_nonexistent_film_raises`, the equivalent of `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py`. It follows the same structure — the shared `app`/`sample_user` fixtures with an in-memory SQLite DB — and asserts that calling `add_to_watchlist()` with a film_id that doesn't exist raises `FilmNotFoundError` (via `pytest.raises`) rather than a database integrity error.
**How I verified:** Ran `pytest tests/test_watchlist.py::test_add_to_watchlist_nonexistent_film_raises` `pytest tests/test_watchlist.py -v` — all passes.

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