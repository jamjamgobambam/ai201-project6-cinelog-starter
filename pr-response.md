# PR Response Doc — CineLog Watchlist Feature

## AI Usage

<!-- Fill in at the end -->

## Comment 1 — Rename

**What I did:** The `save_to_watchlist()` function was already renamed to `add_to_watchlist()` in `services/watchlist_service.py` when I checked out the branch. I verified no other call sites referenced the old name.
**How I verified:** Ran `grep -rn "save_to_watchlist" .` across the whole repo and confirmed zero matches remained — including in `routes/watchlist/watchlist.py`, where the endpoint calls this function.

## Comment 2 — Deduplication

**What I did:** Added a duplicate check in `add_to_watchlist()`, mirroring the pattern in `add_to_collection()` from `services/collection_service.py`. I query for an existing `WatchlistEntry` matching both `user_id` and `film_id`; if one exists, I raise a new `AlreadyInWatchlistError` instead of creating a duplicate row. This check happens after the film-existence check but before creating the new entry.
**How I verified:** Wrote `test_add_to_watchlist_duplicate_raises` (see Comment 3) which adds the same film twice and confirms the second call raises `AlreadyInWatchlistError`, and that only one entry exists in the database afterward.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py`, following the fixture and structure pattern from `tests/test_collection.py`. Added three tests: happy-path creation, duplicate detection, and the specifically-requested nonexistent-film case (`test_add_to_watchlist_nonexistent_film_raises`), which mirrors `test_add_to_collection_nonexistent_film_raises`.
**How I verified:** Ran `pytest tests/test_watchlist.py -v` — all three tests pass. Also ran the full suite (`pytest tests/ -v`) to confirm nothing else broke.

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

<!-- Written at the end -->
