# PR Response Doc — CineLog Watchlist Feature

## AI Usage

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

### Feature overview

### Design decisions

### Manual testing instructions