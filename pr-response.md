# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` and updated the import + call site in `routes/watchlist/watchlist.py`.
**How I verified:**
Used a project-wide search to confirm there are no remaining references to `save_to_watchlist(`, and ran `python -m py_compile services/watchlist_service.py routes/watchlist/watchlist.py`.

## Comment 2 — Deduplication
**What I did:**
Added a duplicate-check to `add_to_watchlist()` in `services/watchlist_service.py` to match the `add_to_collection()` pattern: query for an existing `WatchlistEntry` for the same `user_id` + `film_id` and raise `AlreadyInWatchlistError` instead of creating a second row.
**How I verified:**
Confirmed the deduplication logic mirrors `services/collection_service.py:add_to_collection()` and ran `python -m py_compile services/watchlist_service.py`.

## Comment 3 — Missing test
**What I did:**
Added `tests/test_watchlist.py` with `test_add_to_watchlist_nonexistent_film_raises`, mirroring the fixture + assertion structure of `tests/test_collection.py::test_add_to_collection_nonexistent_film_raises`.
**How I verified:**
Ran `pytest tests/test_watchlist.py -v`.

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
