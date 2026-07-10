# PR Response Doc — CineLog Watchlist Feature

## AI Usage

<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` and updated the one call site in `routes/watchlist/watchlist.py` (both the `from services.watchlist_service import ...` line and the call inside the `add_film` handler). This aligns the watchlist service with the project's `verb_to_noun` naming convention and mirrors the existing `add_to_collection()` in the collection service, so the two "add an item for this user" operations now read consistently.

**How I verified:** Ran a project-wide search (`grep -rn "save_to_watchlist"`, excluding `.venv`) and confirmed zero remaining references to the old name; the only occurrences are now the definition and the two call sites under the new name `add_to_watchlist`. Also imported both `routes.watchlist.watchlist` and `services.watchlist_service` in the interpreter to confirm the rename didn't break the import chain (no `ImportError`).

## Comment 2 — Deduplication

**What I did:** Added deduplication to `add_to_watchlist()` following the exact pattern used by `add_to_collection()` in `services/collection_service.py`. Concretely: (1) introduced an `AlreadyInWatchlistError` exception mirroring `AlreadyInCollectionError`; (2) before inserting, the service now checks for an existing `WatchlistEntry` with the same `(user_id, film_id)` and raises `AlreadyInWatchlistError` instead of silently creating a second row; (3) updated the `add_film` handler in `routes/watchlist/watchlist.py` to catch that error and return **409 Conflict**, matching how the collection route responds. While wiring the handler I also caught the already-imported `FilmNotFoundError` and returned **404** — the handler previously imported it but never caught it, so an invalid `film_id` would have surfaced as a 500. The endpoint's error contract now matches the collection endpoint's.

Note: unlike `CollectionEntry`, the `WatchlistEntry` model has no DB-level `UniqueConstraint`. I deliberately kept the fix at the service layer to mirror `add_to_collection` (which also relies on the service-level check) and to avoid touching `models.py`, which is the file affected by the incoming UUID rebase (Comment 6). Adding a DB constraint would be a reasonable follow-up but is out of scope for a behavior-matching dedup fix.

**How I verified:** Drove the endpoint end-to-end with the Flask test client against an in-memory DB: seeded a user and a film, then POSTed to `/watchlist/<user_id>/add` three times — first add returned **201**, an identical second add returned **409** with the "already on this user's watchlist" message, and a POST with a nonexistent `film_id` returned **404**. This confirms both the dedup guard and the corrected error responses.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py` and added `test_add_to_watchlist_nonexistent_film_raises`, the watchlist equivalent of `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py`. It reuses the same fixture structure — an `app` fixture backed by an in-memory SQLite DB and a `sample_user` fixture — and the same assertion structure: call `add_to_watchlist` with a `film_id` that isn't in the DB and assert it raises `FilmNotFoundError` (rather than surfacing a raw database error). I used the same fake UUID sentinel (`00000000-0000-0000-0000-000000000000`) the collection test uses, so the test already matches the post-rebase UUID world (Comment 6).

**How I verified:** Ran `pytest tests/test_watchlist.py -v` — the new test passes. Also ran the full suite (`pytest tests/`) to confirm nothing else regressed: 5 passed.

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
