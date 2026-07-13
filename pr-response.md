# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used AI tools (Gemini/Antigravity) during this project in the following ways:

1. **Codebase orientation**: I asked the AI to summarize `collection_service.py`, `test_collection.py`, and `models.py` to understand the existing patterns — naming conventions (`verb_to_noun`), deduplication approach (query + raise), and test fixture structure (in-memory SQLite, `app`/`sample_user`/`sample_film` fixtures).

2. **Stress-testing design arguments**: For Comments 4 and 5, I drafted my positions first, then asked the AI: "What counterargument would a careful code reviewer raise against this position?" For Comment 4, the AI pointed out that privacy regulations in some jurisdictions default to private — I acknowledged this tradeoff in my response. For Comment 5, the AI noted that alphabetical could be useful for large watchlists where users search by title — I addressed this by noting CineLog doesn't currently have a search/filter on watchlists.

3. **Verifying conventional commit format**: After writing my commit messages, I used the AI to check they followed the `type: imperative description` pattern per `CONTRIBUTING.md`.

4. **Rebase conflict resolution**: I used the AI to understand the integer-to-UUID refactor on main and identify all locations where `film_id` types needed updating.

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
I support keeping `public=True` as the default visibility for watchlist entries.

**Reasoning:**
CineLog is a **community film tracking app** — its core value proposition is social discovery. Users come to CineLog to share what they've watched and what they want to watch. Making watchlists public by default serves this social purpose: friends can see what films someone is planning to watch and coordinate movie nights, and the community can discover films through other users' watchlists.

The collection feature (films already watched) is inherently public — there's no `public` flag on `CollectionEntry` at all. A watchlist is conceptually similar: it's a list of films, just ones you haven't watched yet. Defaulting to public keeps behavior consistent across both features. Users who encounter a public collection and then create a watchlist would reasonably expect the same visibility.

Additionally, from a UX perspective, opt-out is simpler than opt-in for social features. If watchlists default to private, most users will never discover the visibility setting and miss the social benefits entirely. A public default with an explicit `public=False` option gives privacy-conscious users a clear escape hatch.

**Tradeoff acknowledged:**
The strongest argument for `public=False` is privacy-by-default. A user's watchlist can reveal preferences they'd rather keep private — adding a niche or controversial film to your watchlist shouldn't require you to know about a visibility toggle to keep it hidden. Privacy-by-default also aligns with data minimization principles common in modern platforms. However, CineLog's existing precedent (collections are fully public) and its identity as a community app make public-by-default the more consistent and useful choice here.

## Comment 5 — Sort order

**My position:**
I agree with @dev-lead — I've changed `get_watchlist()` to sort by `date_added` descending (newest first), matching the behavior of `get_collection()`.

**Reasoning:**
Watchlists are inherently temporal. When a user adds a film to their watchlist, it's usually because something prompted them — a trailer dropped, a friend recommended it, or it's about to leave a streaming platform. The most recently added film is the one the user is most likely to act on next. Date-added ordering puts the most actionable items at the top.

This also creates consistency across CineLog's two list features: `get_collection()` already sorts by `date_added desc` (newest first). If a user switches between their collection and their watchlist, having both sorted the same way reduces cognitive load. Different sort orders for structurally similar features would feel inconsistent.

**Engagement with reviewer's point:**
@dev-lead's argument that "most users want to see what they added recently" is well-supported by how people actually use watchlists — they tend to grow over time, and older entries become stale. Alphabetical ordering treats all entries as equally relevant regardless of when they were added, which doesn't match real usage patterns. The counter-argument for alphabetical is that it helps when a user is looking for a specific film by name — but CineLog doesn't currently have a filter or search endpoint for watchlists, so alphabetical sorting is a weak proxy for search functionality. If users need to find a specific film, the right solution is a filter parameter, not a different default sort.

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
