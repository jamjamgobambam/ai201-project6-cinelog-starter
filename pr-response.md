## Comment 1 — Rename

**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` to match the project's existing verb_to_noun naming convention used by `add_to_collection()`. I updated the function definition and all call sites in the watchlist routes.

**How I verified:**
Used a project-wide search to confirm there were no remaining references to `save_to_watchlist()` and ran the full test suite (`pytest tests/ -v`) to verify that all tests still passed after the rename.

## Comment 2 — Deduplication

**What I did:**
Added deduplication logic to `add_to_watchlist()` to prevent the same film from being added multiple times for the same user. Before creating a new `WatchlistEntry`, the service now queries for an existing `(user_id, film_id)` pair. If a matching entry already exists, it raises an `AlreadyInWatchlistError` instead of creating a duplicate record. I followed the same implementation pattern used by `add_to_collection()` to keep the behavior consistent across the codebase.

**How I verified:**
Compared the implementation directly with `add_to_collection()` to ensure the duplicate check followed the existing project pattern. After making the change, I ran the full test suite (`pytest tests/ -v`) to verify that no existing functionality was affected.

## Comment 3 — Missing test

**What I did:**
Created a new file, `tests/test_watchlist.py`, and added a test named `test_add_to_watchlist_nonexistent_film_raises`. The test verifies that attempting to add a film that does not exist in the database raises `FilmNotFoundError`. I followed the same fixture setup and testing pattern used in `tests/test_collection.py` to keep the test style consistent with the rest of the project.

**How I verified:**
Ran `pytest tests/test_watchlist.py -v` to verify the new test passed. Then ran the full test suite using `pytest tests/ -v` to confirm that all existing and new tests passed successfully.