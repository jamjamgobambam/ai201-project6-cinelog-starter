# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:** 
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`, and updated the import and call site in `routes/watchlist/watchlist.py`, to follow the project's `verb_to_noun` naming convention (matching `add_to_collection()`).
**How I verified:**
I searched the codebase to confirm no references to `save_to_watchlist` remained anywhere (imports, call sites, or tests). I ran the existing test suite (`pytest tests/`) to confirm the rename didn't break anything else. I also exercised the real REST endpoint, `POST /watchlist/<user_id>/add`, through the Flask test client to confirm `add_to_watchlist()` is correctly wired up end to end and returns a 201 with the expected entry.

## Comment 2 — Deduplication
**What I did:** 
Added deduplication logic to `add_to_watchlist()` in `services/watchlist_service.py`: it now checks for an existing `WatchlistEntry` with the same `(user_id, film_id)` before inserting, and raises a new `AlreadyInWatchlistError` if one is found — mirroring the pattern already used in `add_to_collection()`. Updated the `POST /watchlist/<user_id>/add` route in `routes/watchlist/watchlist.py` to catch `AlreadyInWatchlistError` and return a 409, consistent with how the collection endpoint handles `AlreadyInCollectionError`.
**How I verified:**
I ran the existing test suite (`pytest tests/`) to confirm nothing else broke. I also exercised the real REST endpoint through the Flask test client: the first `POST /watchlist/<user_id>/add` for a given film returns 201, and a second POST for the same film returns 409 with an "already in this user's watchlist" error, confirming no duplicate entry is created.

## Comment 3 — Missing test
**What I did:** 
Created `tests/test_watchlist.py`, mirroring the fixture and test structure already used in `test_collection.py`. Added `test_add_to_watchlist_creates_entry`, `test_add_to_watchlist_duplicate_raises`, and `test_add_to_watchlist_nonexistent_film_raises`, matching `test_add_to_collection_creates_entry`, `test_add_to_collection_duplicate_raises`, and `test_add_to_collection_nonexistent_film_raises` in `test_collection.py`.
**How I verified:**
I ran the new tests and confirmed all three passed. To rule out a false positive on `test_add_to_watchlist_nonexistent_film_raises`, I temporarily removed the `FilmNotFoundError` guard in `add_to_watchlist()` and reran that test, confirming it failed as expected (`DID NOT RAISE FilmNotFoundError`), then restored the guard and confirmed the full suite passed again.

## Comment 4 — Default visibility
**My position:**
Keep `public=True` as the default.
**Reasoning:**
The watchlist is a social-oriented feature, similar to archive or like. Most users adding a film to their watchlist are not thinking about privacy and just expressing intent to watch something. Defaulting to public lets the feature support sharing without requiring an extra step.
**Tradeoff acknowledged:**
This is an opt-out model, so it favors convenience over privacy. Users who do care about privacy have no protection until they notice the setting and manually switch it, and new users may not realize their watchlist is public by default. If privacy complaints become common, we should consider surfacing this default explicitly at signup or when a user first adds a film.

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