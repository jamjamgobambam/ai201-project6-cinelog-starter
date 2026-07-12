# PR Response Doc — CineLog Watchlist Feature

## AI Usage
Used Copilot to draft and tighten the PR response language, then checked the implementation and tests in the repo to keep the wording aligned with the actual behavior.

## Comment 1 — Rename

**What I did:**
Renamed the watchlist function `save_to_collection` to `add_to_collection`.
Files affected were services/watchlist_service.py, routes/watchlist/watchlist.py,

**How I verified:**
Used the command git grep "save_to_watchlist" to verfiy no dependency files are using the old function name.
Ran pytest tests/ -v to verify logic is unaffected

## Comment 2 — Deduplication

**What I did:**
1. Check whether the film exists.
2. Check whether this user-film watchlist entry already exists.
3. Handle the duplicate using the project’s existing convention from `collection_service.py`.
4. Create the entry only if it is not a duplicate.
5. Add and commit it.
6. Return the expected result.

**How I verified:**
1. Added tests that will detect dupliction `test_watchlist.py` 

## Comment 3 — Missing test

**What I did:**
1. Followed a similar structural model for testing inspired by `test_add_to_collection_nonexistent_film_raises` in test_collection.py
2. Added checks testing the function `add_to_watchlist(user_id, nonexistent_film_id)` in watchlist_service.py produces the same expected behavior as the collection service.

**How I verified:**
1. Ran the watchlist and collection test suites and confirmed the new nonexistent-film test passes.
2. Verified the failure path raises `FilmNotFoundError` instead of a database error.

## Comment 4 — Default visibility

**My position:**

**Reasoning:**

## Comment 5 — Sort order

**My position:**
1. Use newest-added first for watchlist results.

**Reasoning:**
1. I agree that date-added ordering better reflects recent intent.
2. When a user adds a film to a watchlist, the most recent additions are usually the films they are thinking about watching soon.
3. This also matches the existing collection behavior, which returns newer entries first.
4. The disadvantage is that alphabetical lookup is less convenient for users with long watchlists.
5. I accepted that tradeoff because the watchlist is more about current intent than title browsing.

**Engagement with reviewer's point:**
1. I agreed with the reviewer that sorting by when the user added the film is more useful than sorting by title for this feature.
2. Updated `get_watchlist()` to order by `WatchlistEntry.date_added.desc()`.
3. Added a test to confirm the newest watchlist entry appears first.

## Comment 6 — Rebase

**What conflicted:**

**How I resolved it:**

**How I verified no conflict remains:**

## PR Description

### Feature overview

### Design decisions

### Manual testing instructions