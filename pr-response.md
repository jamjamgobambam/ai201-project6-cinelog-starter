# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how AI tools were used and what was verified manually. -->

## Comment 1 — Rename

**What I did:**  
I renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` so the function follows CineLog's existing `verb_to_noun` naming convention, consistent with functions such as `add_to_collection()`. I also updated the import and function call in `routes/watchlist/watchlist.py`.

**How I verified:**  
I used a project-wide search for `save_to_watchlist` across the `services`, `routes`, and `tests` directories. Before the change, the search identified the function definition, one route import, and one route call. After the rename, the old name returned no results, while `add_to_watchlist` appeared in all three expected locations. I then ran `pytest tests/ -v` and confirmed the existing test suite still passed.

## Comment 2 — Deduplication

**What I did:**  
I added an `AlreadyInWatchlistError` exception and updated `add_to_watchlist()` to query for an existing `WatchlistEntry` with the same `user_id` and `film_id` before creating a new row. If a matching entry already exists, the service now raises the exception instead of inserting a duplicate. I also updated the watchlist route to return HTTP 409 Conflict for duplicate requests and HTTP 404 when the film does not exist.

I followed the existing pattern in `add_to_collection()` from `services/collection_service.py`, which first validates that the film exists, then checks for an existing user-film entry before creating a new record.

**How I verified:**  
I compared the watchlist implementation directly with `add_to_collection()` to confirm the validation and deduplication order matched the existing project pattern. I ran `python -m py_compile` on both modified files to verify syntax and then ran `pytest tests/ -v` to confirm the existing test suite still passed. The new logic ensures that the same user and film combination cannot be added to the watchlist twice.

## Comment 3 — Missing test

**What I did:**  
I created `tests/test_watchlist.py` and added `test_add_to_watchlist_nonexistent_film_raises()`. The test creates an isolated in-memory database and a valid test user, then calls `add_to_watchlist()` with a film ID that does not exist. It verifies that the service raises `FilmNotFoundError` rather than creating an invalid watchlist entry or exposing a database error.

I modeled the fixture setup and assertion structure after `test_add_to_collection_nonexistent_film_raises()` in `tests/test_collection.py`. Both tests use `pytest.raises(FilmNotFoundError)` to verify that the service validates the film before attempting to create an entry.

**How I verified:**  
I first ran `pytest tests/test_watchlist.py -v` and confirmed that the new test passed independently. I then ran `pytest tests/ -v` and confirmed that the complete collection and watchlist test suite passed.

## Comment 4 — Default Visibility

**My position:**

**Reasoning:**

**Tradeoff acknowledged:**

## Comment 5 — Sort Order

**My position:**

**Reasoning:**

**Engagement with the reviewer's point:**

## Comment 6 — Rebase

**What conflicted:**

**How I resolved it:**

**How I verified no conflict remains:**

## PR Description

<!-- Add the final feature overview, design decisions, and manual testing steps here. -->
