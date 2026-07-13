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

**What I did:** Created `tests/test_watchlist.py` with `test_add_to_watchlist_nonexistent_film_raises`, modeled directly on `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py` — same `app` fixture (isolated Flask app + in-memory SQLite, same setup/teardown) and same `sample_user` fixture, same overall shape: open `app.app_context()`, call the service function with a `film_id` that doesn't exist, assert it raises `FilmNotFoundError` via `pytest.raises`.

One deliberate adaptation from a literal copy: the collection test's fake id is a UUID-shaped string (`"00000000-0000-0000-0000-000000000000"`), which only works there because SQLite doesn't strictly enforce column types. Since `Film.id`/`WatchlistEntry.film_id` are still `Integer` at this point in the codebase (pre-Comment-6 rebase) and `add_to_watchlist()`'s own docstring says `film_id (int)`, I used a plain nonexistent integer (`999999`) instead — matching the test's *structure* while keeping the fake value type-correct for this function.

**How I verified:** Ran `pytest tests/test_watchlist.py -v` — passes. Then ran the full suite `pytest tests/ -v` — all 5 tests pass (4 existing collection tests + the new watchlist test), confirming no regressions.

## Comment 4 — Default visibility

**My position:** Keep the existing `public=True` default for `WatchlistEntry`.

**Reasoning:** CineLog is a community film-tracking app, and a watchlist ("films I want to watch next") is exactly the kind of signal a discovery/social feature would want to surface later — friends browsing each other's watchlists, or a "what's trending" view built from aggregate public entries. Critically, `public` doesn't gate anything today (verified by grep: it's only read in `to_dict()`/`get_watchlist()` serialization — no endpoint filters on it, no permission check exists). So defaulting to public isn't protecting or restricting anything right now; it's making sure that when a discovery feature does get built, the existing watchlist data is already in the state that feature needs, instead of most watchlists being stuck private and needing a backfill or a mass "please make your list public" prompt to get any social feature off the ground.

**Tradeoff acknowledged:** The cost is that this optimizes for a feature that doesn't exist yet, at the expense of user consent today — a private-by-default watchlist would mean users explicitly opt in to sharing aspirational, sometimes-unfinished taste ("I still haven't seen this") rather than it being exposed by default before they've considered whether they want that shared. A careful reviewer could reasonably call this premature optimization — taking on a privacy tradeoff now for a feature with no committed timeline. I think it's acceptable here specifically because (a) the data is low-stakes — film titles someone wants to watch, not private notes or ratings — and (b) flipping the default later is far cheaper than retroactively deciding whether to make already-public entries private after the fact, so defaulting public now keeps the door open for discovery features without meaningfully harming users if that feature never ships.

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