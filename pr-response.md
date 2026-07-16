# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`
to follow the project's `verb_to_noun` service-naming convention (CONTRIBUTING.md), matching
the existing `add_to_collection()`. `save_` was the odd one out.

**How I found all call sites:**
Ran a project-wide search for `save_to_watchlist` before renaming. It appeared in three
places: the definition (`services/watchlist_service.py`), the import, and the call
(both in `routes/watchlist/watchlist.py`). Updated all three, then re-ran the search and
confirmed zero remaining occurrences.

**How I verified:**
`pytest tests/ -v` — 4/4 passing after the rename (imports still resolve). Committed as a
`refactor:` commit since behavior is unchanged.

## Comment 2 — Deduplication
**What I did:**
Added a duplicate guard to `add_to_watchlist()`. Before inserting, it queries for an existing
`WatchlistEntry` with the same `(user_id, film_id)` and raises a new `AlreadyInWatchlistError`
if one exists. Also added a `UniqueConstraint("user_id", "film_id")` to `WatchlistEntry` in
`models.py` as a DB-level backstop.

**Where I looked:**
`add_to_collection()` in `services/collection_service.py`. Its dedup is a
`CollectionEntry.query.filter_by(user_id=..., film_id=...).first()` check that raises
`AlreadyInCollectionError` when a row is found (it does not overwrite or silently return —
it stops the second insert). `CollectionEntry` also carries a matching `UniqueConstraint`
(`unique_user_film_collection`). I mirrored both layers rather than only the service check.

**How I verified:**
`test_add_to_watchlist_duplicate_raises` (Comment 3) exercises it: a second add of the same
film raises `AlreadyInWatchlistError` and the row count stays at 1. Full suite green.

## Comment 3 — Missing test
**What I did:**
Created `tests/test_watchlist.py` with three tests — happy path
(`test_add_to_watchlist_creates_entry`), duplicate handling
(`test_add_to_watchlist_duplicate_raises`), and nonexistent film
(`test_add_to_watchlist_nonexistent_film_raises`).

**Which test I modeled on:**
`test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py` — I reused the
same `app` / `sample_user` / `sample_film` fixtures and the `pytest.raises(...)` assertion
structure. CONTRIBUTING.md asks for all three cases for a new service function, so I added the
happy-path and duplicate tests alongside the required nonexistent-id test.
One deliberate deviation: the collection test uses a UUID string as the fake id, but this
branch predates the int→UUID refactor, so `film_id` is an integer — I used `999999`
(a nonexistent integer) to keep the test type-correct for the current model.

**How I verified:**
`pytest tests/test_watchlist.py -v` — 3/3 pass; `pytest tests/ -v` — 7/7 pass.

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
