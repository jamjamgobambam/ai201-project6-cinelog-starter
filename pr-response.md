# PR Response Doc — CineLog Watchlist Feature

## AI Usage
## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's established `verb_to_noun` naming convention (mirroring `add_to_collection()`). Updated all call sites that referenced the old function name.
**How I verified:** Ran the test suite to ensure no import errors or broken function calls existed after the rename.

## Comment 2 — Deduplication
**What I did:** Added a check in `add_to_watchlist()` to query `WatchlistEntry` for an existing combination of `user_id` and `film_id`. If a match is found, the function now raises an exception (similar to `AlreadyInCollectionError`) rather than silently adding a duplicate row to the database.
**How I verified:** Wrote and ran a pytest verifying that calling `add_to_watchlist()` twice with the same user and film raises the expected exception, and checked the database count to confirm only one entry was persisted.

## Comment 3 — Missing test
**What I did:** Added a new test function in `tests/test_watchlist.py` to handle the edge case where a user tries to add a `film_id` that does not exist in the `Film` table.
**How I verified:** Ran the test to confirm that calling the function with a nonexistent ID raises a `FilmNotFoundError`, successfully mirroring the pattern established in `test_collection_nonexistent_film_raises`.

## Comment 4 — Default visibility
**My position:** I decided to change the default visibility to `public=False` (private by default), while ensuring the endpoint still accepts a `public=True` parameter so users can explicitly opt-in to sharing.
**Reasoning:** Privacy should be the default state for user-generated data. A watchlist can reveal personal interests or viewing habits that a user might not want broadcasted immediately. Requiring an explicit opt-in for public sharing builds user trust and aligns with modern data privacy best practices. 
**Tradeoff acknowledged:** The main tradeoff is a potential decrease in organic social engagement. Because users have to take an extra, deliberate step to make their lists public, it might reduce the overall visibility of trending films and peer discovery within the CineLog community.

## Comment 5 — Sort order
**My position:** I changed the default sort order to "date added" (descending/newest first) instead of alphabetical.
**Reasoning:** Functionally, a watchlist acts as a dynamic queue or backlog rather than a static library. When users open their watchlist, they are usually looking for the film they just heard about and added recently. Sorting alphabetically scatters these recent, high-intent additions throughout the list, creating unnecessary friction when deciding what to watch tonight.
**Engagement with reviewer's point:** I completely agree with your assessment. While an alphabetical sort might look cleaner on paper, it doesn't match the actual user journey for a watchlist. I have updated the `get_watchlist` query to use `.order_by(WatchlistEntry.date_added.desc())` to prioritize recent additions.

## Comment 6 — Rebase
**What conflicted:** The `film_id` fields in my watchlist code originally expected integer types. This conflicted with the refactor merged to `main`, which migrated all film IDs to UUID strings.
**How I resolved it:** Performed an interactive rebase onto the updated `main` branch. I updated the type hints and logic in `services/watchlist_service.py` (and any related test fixtures) to handle UUID strings instead of integers, resolving the merge conflict.
**How I verified no conflict remains:** Ran `git status` to confirm a clean working tree after the rebase, and ran the full test suite to ensure the watchlist functions handle UUIDs correctly without type or database integrity errors.

## PR Description