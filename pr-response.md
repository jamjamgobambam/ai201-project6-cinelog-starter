# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` naming convention already used by `add_to_collection()`. Updated the one call site in `routes/watchlist/watchlist.py` — both the import (`from services.watchlist_service import add_to_watchlist, get_watchlist`) and the function call inside `add_film()`.

**How I verified:** Ran a project-wide search for `save_to_watchlist` (not scoped to `.py` files, so it would also catch references in docs/config) and confirmed the only remaining occurrences are in the review-comment/instruction files (`pr-text.md`, `g6.md`, `p6.md`), not in any code. I also checked `tests/` specifically for any reference to `save_to_watchlist`, `add_to_watchlist`, or `watchlist_service` and found none — `tests/test_watchlist.py` doesn't exist yet (that's Comment 3). Ran `pytest tests/ -v` afterward; all 4 existing tests in `test_collection.py` still pass, confirming the rename introduced no regressions.

## Comment 2 — Deduplication

**What I did:** Added a dedup check to `add_to_watchlist()` in `services/watchlist_service.py`, following the exact pattern used by `add_to_collection()` in `services/collection_service.py`: existence check first (unchanged), then a dedup check via `WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()` — if a matching entry is found, raise a new `AlreadyInWatchlistError` before ever constructing the new row. This mirrors `add_to_collection()`'s `AlreadyInCollectionError` check, which uses the identical `.filter_by(...).first()` query shape against `CollectionEntry`. I defined `AlreadyInWatchlistError` locally in `watchlist_service.py`, matching how `collection_service.py` defines its own domain exceptions (`AlreadyInCollectionError`, `NotInCollectionError`) right where they're raised, rather than importing a collection-specific exception for a watchlist concern. Also updated the docstring's `Raises:` section to document the new exception.

Note: `WatchlistEntry` (unlike `CollectionEntry`) has no database-level `UniqueConstraint` on `(user_id, film_id)`, so this application-level check is the only thing preventing a duplicate row — there's no DB-level backstop to rely on.

**How I verified:** Since `tests/test_watchlist.py` doesn't exist yet (that's Comment 3), I wrote a throwaway verification script (not committed) that mirrors `test_add_to_collection_duplicate_raises`'s structure: create a user + film in an in-memory DB, call `add_to_watchlist()` once (succeeds), call it again with the same `user_id`/`film_id` (raises `AlreadyInWatchlistError`), then query `WatchlistEntry` directly and confirm exactly one row exists. All three checks passed. I then ran the full suite (`pytest tests/ -v`) and confirmed all 4 existing tests in `test_collection.py` still pass — no regressions from this change.

## Comment 3 — Missing test

**What I did:**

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