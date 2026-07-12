# PR Response Doc — CineLog Watchlist Feature

## AI Usage
Used Codex to inspect the existing collection service/test pattern and compare it to the new watchlist code. I also used Codex to stress-test the design arguments for Comment 4 and Comment 5 by asking whether watchlist items should default to public or private and whether they should sort alphabetically or by date added. The final responses build on that by tying the decisions directly to CineLog: public-by-default fits a community film app, and newest-added-first better reflects recent watch intent.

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
This PR adds a watchlist feature to CineLog so users can save films they want to watch later. It adds a `WatchlistEntry` model, service logic for adding and retrieving watchlist items, and routes for viewing a user's watchlist and adding films to it.

The watchlist service checks that a film exists before saving it, prevents duplicate watchlist entries for the same user and film, and returns watchlist results with film details plus watchlist metadata.

### Design decisions
1. Visibility default: watchlist entries use `public=True` by default because CineLog is a community film tracking app, and public watchlists support discovery and sharing.
2. Sort order: watchlist results are sorted newest-added first because the most recent additions best represent what the user is currently interested in watching.
3. Duplicate handling: duplicate watchlist entries are rejected so a user cannot add the same film more than once.
4. ID compatibility: watchlist film IDs use UUIDs to match the post-refactor `Film` model on `main`.

### Manual testing instructions
1. Install dependencies with `pip install -r requirements.txt`.
2. Run the app with `python app.py`.
3. Use an existing user ID and film UUID from the local database.
4. Send `POST /watchlist/<user_id>/add` with body `{ "film_id": "<film_uuid>" }`.
5. Confirm the response includes the saved watchlist entry with `film_id`, `date_added`, and `public`.
6. Send the same `POST` request again and confirm the duplicate is rejected.
7. Send `GET /watchlist/<user_id>` and confirm the saved film appears in the user's watchlist.
8. Add a second film and confirm the newest added film appears first.
9. Run `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3.11 -m pytest tests/ -v` and confirm all tests pass.

## Final Commit History

![Git log showing conventional commits](docs/git-log.png)
