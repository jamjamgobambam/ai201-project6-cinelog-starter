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

**My position:** Private
**Reasoning:** Sometimes a watcchlist reveals intent and not taste. Maybe a person is in a certain mood because of different events in their life that they don't want other to know. Having this default as private will protect the users from the beginning and if they want to change it they can do so later.
**Tradeoff acknowledged:** I'm intentionally giving up some of the discovery/recommendation value that public-by-default would provide. I think this is an acceptable tradeoff because privacy-by-default is safer for users who never explicitly chose to be visible, and it doesn't foreclose the discovery feature — CineLog could still prompt users to make their watchlist public (e.g., "Make your watchlist public to get better recommendations"), which preserves the upside while keeping consent explicit rather than assumed.
(Note: I'm documenting this as the recommended default per the review discussion; the actual public field in models.py remains True for this PR, as Comment 4 asked specifically for a documented decision rather than a required code change.)

## Comment 5 — Sort order

**My position:** I agree with having the defaul to 'date added'
**Reasoning:** In a watchlist a user doesn't really choose the order based on alphabetical, the more recent movies are the ones that they have been more interested in recently. Therefore, it is better to have it with date added.
**Engagement with reviewer's point:** I agree with the reviewer's core reasoning that most users want to see what they added recently, and I'd add one more reason supporting it: get_collection() already sorts by date_added.desc() (confirmed in test_get_collection_returns_newest_first), so sorting the watchlist the same way keeps the two features consistent — a user won't have to learn two different mental models for how their lists are ordered depending on which feature they're using. The one case where alphabetical could still matter is a user with a very large watchlist trying to locate one specific title, but that's better solved with a search/filter feature later, not by changing the default sort order.

## Comment 6 — Rebase

**What conflicted:**
**How I resolved it:**
**How I verified no conflict remains:**

## PR Description

<!-- Written at the end -->
