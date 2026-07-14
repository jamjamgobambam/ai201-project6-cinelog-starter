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
Default to date added
**Reasoning:**
The watchlist represents intent to watch, and that intent is time-sensitive: a film added yesterday is more likely to reflect what a user is currently interested in than one added six months ago. Sorting by date added surfaces that recency signal automatically. Alphabetical order has no relationship to relevance, it just means the same films (e.g., anything starting with "A") permanently occupy the top of the list regardless of how long ago they were added or whether the user still cares about them, which actively buries newer, more relevant entries.
**Engagement with reviewer's point:**
This directly matches the maintainer's stated reasoning that "most users want to see what they added recently," so I'm implementing date-added (newest first) as the default rather than proposing a third option. Alphabetical sorting still has value as a way to browse or search a long list, so rather than dropping it entirely, it could be added later as an optional sort parameter, but that's a separate enhancement, not a reason to make it the default. I updated `get_watchlist()` in `services/watchlist_service.py` to order by `WatchlistEntry.date_added.desc()` instead of `Film.title.asc()`, consistent with how `get_collection()` already sorts by newest first. While testing this change, I also found that `get_watchlist()` was broken independent of sort order — it relied on a `WatchlistEntry.film` relationship that didn't exist in `models.py`, so any call to it raised an `AttributeError`. I added that relationship (`film = db.relationship("Film", backref="watchlist_entries", lazy=True)`) so the endpoint works at all, and added `test_get_watchlist_returns_newest_first` in `tests/test_watchlist.py`, mirroring `test_get_collection_returns_newest_first`, to verify the new sort order.

## Comment 6 — Rebase
**What conflicted:**
**How I resolved it:**
**How I verified no conflict remains:**

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->