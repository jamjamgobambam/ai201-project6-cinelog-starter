# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used AI tools (Gemini/Antigravity) during this project in the following ways:

1. **Codebase orientation**: I used the AI to help me quickly understand the existing patterns in `collection_service.py` and `test_collection.py`. For example, it pointed out the `verb_to_noun` naming convention and how the tests use the `app`, `sample_user`, and `sample_film` fixtures with an in-memory SQLite database.

2. **Stress-testing design arguments**: For Comments 4 and 5, I had an initial idea of what I wanted to do, but I asked the AI to play devil's advocate. For the visibility default, the AI reminded me about privacy-by-default principles, which helped me write a more balanced tradeoff section.

3. **Verifying conventional commit format**: I used the AI as a final check to make sure my rewritten commit messages properly followed the conventional commit format before finalizing my rebase.

4. **Rebase conflict resolution**: The UUID refactor on main caused some conflicts. I used the AI to help me trace all the places where `film_id` was still an integer on my branch so I didn't miss any during the rebase.

## Comment 1 — Rename

**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` and updated all call sites. There was one call site in `routes/watchlist/watchlist.py` — both the import statement (line 8) and the function call (line 32).

**How I verified:**
Ran a project-wide search for `save_to_watchlist` to confirm zero remaining references. Ran `pytest tests/ -v` — all tests passed. The rename follows the project's `verb_to_noun` naming convention established by `add_to_collection()`, `remove_from_collection()`, and `get_collection()`.

## Comment 2 — Deduplication

**What I did:**
Added deduplication logic to `add_to_watchlist()` following the exact pattern used in `add_to_collection()`:
1. Query for an existing `WatchlistEntry` with the same `user_id` and `film_id`
2. If found, raise `AlreadyOnWatchlistError` (a new exception class modeled after `AlreadyInCollectionError`)
3. Updated the route handler to catch this exception and return HTTP 409 Conflict

I chose to use an application-level check rather than relying solely on a database unique constraint because:
- The collection service uses the same pattern, and consistency matters more than micro-optimization
- It produces a clear, descriptive error message rather than a raw database integrity error

**How I verified:**
Wrote `test_add_to_watchlist_duplicate_raises` which adds a film, then tries to add it again and asserts `AlreadyOnWatchlistError` is raised. Also confirms only one entry exists in the database afterward. `pytest tests/ -v` passes.

## Comment 3 — Missing test

**What I did:**
Created `tests/test_watchlist.py` with `test_add_to_watchlist_nonexistent_film_raises`. The test follows the exact structure of `test_add_to_collection_nonexistent_film_raises` in `test_collection.py`:
- Same fixture pattern (`app`, `sample_user`, `sample_film`)
- Uses a fake UUID (`"00000000-0000-0000-0000-000000000000"`)
- Asserts `FilmNotFoundError` is raised via `pytest.raises`

I modeled my fixtures on `test_collection.py` — same `create_app()` config with `TESTING: True` and in-memory SQLite, same `sample_user` and `sample_film` setup.

**How I verified:**
`pytest tests/test_watchlist.py -v` — all tests pass. Also ran the full suite `pytest tests/ -v` to confirm no regressions.

## Comment 4 — Default visibility

**My position:**
I decided to stick with `public=True` as the default visibility for watchlist entries.

**Reasoning:**
When looking at CineLog as a whole, it's really built around being a community app. The main reason people use it is to share what they're watching with friends. If we make watchlists public by default, it naturally encourages that social interaction. People can see what their friends are planning to watch and maybe decide to watch it together.

Also, looking at the existing code, the collection feature (films already watched) is totally public — there isn't even a `public` flag on `CollectionEntry`. Since watchlists are just a different type of film list, I felt it made sense to keep the behavior consistent. If a user is used to their collections being public, they'll probably expect their watchlist to work the same way.

From a UX standpoint, I think having an opt-out approach for social features works better here. If it was private by default, a lot of users might never dig into the settings to make it public, and they'd miss out on the community aspect. Giving them a clear `public=False` option when they add a movie gives them control without killing the social vibe.

**Tradeoff acknowledged:**
I do realize the main downside here is privacy. Sometimes you might want to watch a movie without broadcasting it to everyone, and a privacy-by-default approach is generally considered best practice nowadays. It's a valid concern, but given CineLog's current public-first design with collections, I think keeping it public-by-default is the right move for consistency.

## Comment 5 — Sort order

**My position:**
I agree with the feedback here — I've updated `get_watchlist()` so it sorts by `date_added` descending (newest first).

**Reasoning:**
When you think about how people actually use watchlists, it's very temporal. You see a trailer or get a recommendation, and you add it to your list. The movies you added most recently are usually the ones you're most excited to watch next, so putting them at the top just makes sense.

It's also about consistency. The `get_collection()` function already sorts by `date_added` descending. If a user flips between their watched movies and their watchlist, having them sorted differently by default would feel jarring.

**Engagement with reviewer's point:**
The argument that "most users want to see what they added recently" definitely holds up. Watchlists tend to get really long over time, and the older stuff at the bottom often gets forgotten. Alphabetical sorting treats everything equally, which isn't how we actually prioritize movies. The only real argument for alphabetical is if you're trying to find a specific movie by name, but since we don't have a search bar for watchlists right now, changing the default sort order isn't the best way to solve that problem anyway.

## Comment 6 — Rebase

**What conflicted:**
The `models.py` file conflicted because main had a refactor that changed `Film.id` from `db.Integer` (auto-increment) to `db.String(36)` (UUID with `generate_uuid` default). This also changed `CollectionEntry.film_id` from `db.Integer` to `db.String(36)`. My feature branch's `WatchlistEntry` model still used `db.Integer` for `film_id`, and the `.gitignore` file had an add/add conflict between main's version (which included `.pytest_cache/`) and my branch's version (which included `instructions.txt`).

**How I resolved it:**
1. Ran `git fetch origin && git rebase origin/main`
2. Resolved the `.gitignore` conflict by keeping both `.pytest_cache/` from main and `instructions.txt` from my branch
3. After the rebase completed, the `WatchlistEntry` model was missing from `models.py` (the rebase took main's version of the file which didn't have it). I re-added `WatchlistEntry` with `film_id = db.Column(db.String(36), ...)` to match the UUID convention
4. Updated the `add_to_watchlist()` docstring from `film_id (int)` to `film_id (str): UUID of the film`

**How I verified no conflict remains:**
- `git log --merges origin/main..HEAD` returns nothing (no merge commits)
- `grep -n "db.Integer" models.py` only shows `year` and `rating` columns (which are genuinely integers)
- All `film_id` columns in `models.py` are `db.String(36)` with `db.ForeignKey("film.id")`
- `pytest tests/ -v` — all 9 tests pass

## Stretch Features

### `remove_from_watchlist()`
Added `remove_from_watchlist(user_id, film_id)` in `services/watchlist_service.py` following the `remove_from_collection()` pattern. Added `NotOnWatchlistError` exception (parallel to `NotInCollectionError`). Added DELETE endpoint at `/watchlist/<user_id>/remove`. Included two tests: `test_remove_from_watchlist_removes_entry` and `test_remove_from_watchlist_nonexistent_raises`.

### Additional test
Added `test_add_to_watchlist_duplicate_raises` — tests the deduplication logic by adding a film, attempting to add it again, and confirming the error is raised and only one entry exists. Chose this edge case because silent duplicates would corrupt the user's watchlist and violate data integrity.

### Visibility toggle
Added a `public` parameter to `add_to_watchlist(user_id, film_id, public=True)` so callers can explicitly set visibility. The POST endpoint now accepts `"public": true/false` in the request body. Defaults to `True` per the design decision in Comment 4.

## PR Description

### What this feature does
Adds a watchlist feature to CineLog, allowing users to save films they want to watch. Users can add films to their watchlist, view their watchlist (sorted by most recently added), and remove films from it. Each watchlist entry includes a visibility flag (`public`) that controls whether other users can see it.

### Design decisions
1. **Default visibility: `public=True`** — CineLog is a community app; public-by-default encourages social discovery and is consistent with how collections work. Users can opt out per-entry with `public=False`.
2. **Sort order: date-added descending** — Most recently added films appear first, matching `get_collection()` behavior and reflecting how users typically interact with watchlists (recent additions are most actionable).

### Commit History
![Commit History Screenshot](/home/sujjal-chapagain/Documents/Codepath_courseworks/AI202/ai201-project6-cinelog-starter/git_log_screenshot.png)

### How to manually test

```bash
# Start the app
python app.py

# Create a test user (in a Python shell with app context, or seed the DB)
# Then use curl:

# Add a film to the watchlist
curl -X POST http://localhost:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'

# Add a film with explicit visibility
curl -X POST http://localhost:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>", "public": false}'

# View the watchlist
curl http://localhost:5000/watchlist/<user_id>

# Try adding the same film again (should return 409)
curl -X POST http://localhost:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'

# Remove a film from the watchlist
curl -X DELETE http://localhost:5000/watchlist/<user_id>/remove \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'

# Run the automated test suite
pytest tests/ -v
```
