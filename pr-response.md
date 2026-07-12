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
1. Keep `public=True` as the default for new watchlist entries.

**Reasoning:**
1. CineLog is a community film tracking app, so a watchlist can help with discovery and sharing.
2. When a user adds a film to a watchlist, they are saying they want to watch it later, which can be useful for friends or other users looking at their profile.
3. Keeping it public by default avoids making users manually change visibility every time they want their watchlist to be shared.
4. I considered private by default because watchlists can reveal interests the user has not watched or rated yet.
5. The disadvantage I accept is that public watchlist items have privacy risk, so the app should make the visibility clear to the user.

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
1. `models.py` conflicted because `main` migrated film IDs from integers to UUIDs.
2. The watchlist branch added `WatchlistEntry` using the older film ID structure.
3. The rebase needed to keep the new UUID model structure while preserving the watchlist feature.

**How I resolved it:**
1. Kept the post-refactor UUID version of `Film.id`.
2. Updated `WatchlistEntry.film_id` to use `db.String(36)` and reference `film.id`.
3. Kept the watchlist relationships on `User` and `Film` so `entry.user` and `entry.film` still work.
4. Kept the watchlist service and route files, and updated the code comments to match UUID film IDs.

**How I verified no conflict remains:**
1. Searched for merge conflict markers and found none.
2. Ran the collection and watchlist tests.
3. Confirmed all 8 tests pass.

## PR Description

### Feature overview
1. Adds a watchlist feature so users can save films they want to watch later.
2. Adds a `WatchlistEntry` model connected to users and films.
3. Adds watchlist service logic for adding films, preventing duplicates, checking missing films, and returning a user's watchlist.
4. Adds watchlist routes for adding to and viewing a user's watchlist.

### Design decisions
1. Watchlist entries are public by default because CineLog is a community film tracking app.
2. Watchlist results are sorted newest-added first because recent additions better show what the user is currently interested in watching.
3. Duplicate watchlist entries are rejected so a user cannot add the same film more than once.
4. Watchlist film IDs use UUIDs to match the post-refactor `Film` model on `main`.

### Manual testing instructions
1. Run the app with `python app.py`.
2. Use an existing user ID and film UUID from the local database.
3. Send `POST /watchlist/<user_id>/add` with body `{ "film_id": "<film_uuid>" }`.
4. Send `GET /watchlist/<user_id>` and confirm the film appears with `date_added` and `public`.
5. Add another film and confirm the newest added film appears first.
6. Run `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3.11 -m pytest tests/ -v` and confirm all tests pass.

## Final Commit History

![Git log showing conventional commits](docs/git-log.png)
