# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used AI tools to understand the existing collection service patterns, verify conventional commit formatting, and stress-test my reasoning for the design decisions in Comments 4 and 5.

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` and updated the call site in `routes/watchlist/watchlist.py`.
**How I verified:** Project-wide search for the old function name + ran full test suite.

## Comment 2 — Deduplication
**What I did:** Added deduplication logic to `add_to_watchlist()` following the exact pattern used in `add_to_collection()`.
**How I verified:** Added test case and confirmed duplicate entries are rejected.

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` with test for nonexistent film.
**How I verified:** `pytest tests/test_watchlist.py -v` and full suite.

## Comment 4 — Default visibility
**My position:** Kept `public=True` as default.  
**Reasoning:** ...  
**Tradeoff acknowledged:** ...

## Comment 5 — Sort order
**My position:** ...  
**Reasoning:** ...  
**Engagement with reviewer's point:** ...

## Comment 6 — Rebase
**What conflicted:** UUID migration on film_id.  
**How I resolved it:** Updated WatchlistEntry references.  
**How I verified no conflict remains:** Clean rebase, all tests passing.

## PR Description
**Feature Overview:** Added full watchlist support with add/remove/get endpoints, deduplication, and proper error handling.

**Design Decisions:** 
- Default visibility is public.
- Sort order is [your choice].

**Manual Testing:**
1. `curl -X POST ...` to add film
2. GET watchlist
3. DELETE to remove
