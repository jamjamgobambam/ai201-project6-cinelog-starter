# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used an AI coding assistant to help search the repository for occurrences of functions, draft the unit tests for the watchlist service, and automate the renaming of helper functions and endpoints to match conventions.

## Comment 1 — Rename
**What I did:**
Renamed the `save_to_watchlist` function to `add_to_watchlist` inside `services/watchlist_service.py`, `routes/watchlist/watchlist.py`, and `tests/test_watchlist.py` to align with the project's `verb_to_noun` naming convention (similar to `add_to_collection`).

**How I verified:**
Ran the test suite after updating all import and call sites, ensuring there were no broken imports or references.

## Comment 2 — Deduplication
**What I did:**
Introduced an `AlreadyOnWatchlistError` exception in `services/watchlist_service.py` and added a check in `add_to_watchlist` to ensure duplicate watchlist entries are not created. The endpoint in `routes/watchlist/watchlist.py` was updated to catch this error and return a `409 Conflict` response. Additionally, a unit test was added to verify this behavior.

**How I verified:**
Ran the new test case `test_add_to_watchlist_duplicate_raises` using `pytest`.

## Comment 3 — Missing test
**What I did:**
Created a new test file `tests/test_watchlist.py` and implemented `test_add_to_watchlist_nonexistent_film_raises` to assert that trying to add a non-existent film ID correctly raises a `FilmNotFoundError` instead of failing with a database constraint error.

**How I verified:**
Ran the test suite to confirm the error handling test passes.

## Comment 4 — Default visibility
**My position:**
Watchlists should default to `public=True`.

**Reasoning:**
CineLog is fundamentally a community-focused film tracking and sharing platform. Defaulting watchlists to public encourages social discovery (allowing friends to see what others want to watch) and aligns with the public default of film collections.

**Tradeoff acknowledged:**
While public by default encourages social engagement, some users will want private lists. We acknowledged this tradeoff by ensuring the `WatchlistEntry` schema includes a `public` boolean column, making it simple to support toggling privacy (`public=False`) via the API or frontend in the future without requiring schema migrations.

## Comment 5 — Sort order
**My position:**
Watchlist entries should default to "date added" order (newest first) rather than alphabetical sorting.

**Reasoning:**
When users add movies to their watchlist, they typically expect to see their most recently added items at the top of the list. This makes it easier to locate newly discovered films they intend to watch soon.

**Engagement with reviewer's point:**
I agree with the reviewer's feedback. Chronological sorting (`date_added.desc()`) is more intuitive for a dynamic watchlist and aligns perfectly with how collections are returned, providing a cohesive sorting pattern across all user lists in the app.

## Comment 6 — Rebase
**What conflicted:**
When rebasing the `feature/watchlist` branch onto `main`, a type mismatch conflict occurs in `models.py` because `main` migrated film IDs from `Integer` to `UUID` (`db.String(36)`), while `feature/watchlist` was implemented using `Integer` film IDs.

**How I resolved it:**
Updated `WatchlistEntry.film_id` to be a `db.String(36)` foreign key in `models.py`. Adjusted docstrings in the services, updated the test fixtures in `tests/test_watchlist.py` to use UUID strings, and modified the fake ID test to use a UUID string.

**How I verified no conflict remains:**
Successfully completed the rebase and verified that both watchlist and collection tests pass on the rebased branch using the new UUID formats.

## PR Description
This PR introduces the watchlist feature to CineLog. Users can now save films they intend to watch for later, customize list visibility, and manage items on their watchlist.

### Design Decisions
- **Default & Configurable Visibility**: Defaulted to `public=True` to foster community sharing, but added a `public` toggle parameter to `add_to_watchlist()` so users can explicitly set their watchlist entries to private (`public=False`).
- **Chronological Sorting**: Watchlists are returned sorted by date added descending (newest first) so users can easily see their most recently saved films.
- **Watchlist Removal**: Implemented `remove_from_watchlist(user_id, film_id)` following the project's existing deduplication patterns to allow users to cleanly delete saved films from their watchlist.

![alt text](<Screenshot 2026-07-14 at 7.45.02 PM.png>)