# PR Response Doc — CineLog Watchlist Feature

## AI Usage
Used AI tools for codebase orientation — specifically to understand the `add_to_collection()` deduplication pattern and test structure from `test_collection.py` before implementing the equivalent watchlist functionality. Also used AI to analyze design tradeoffs for Comments 4 and 5 (default visibility and sort order), which helped stress-test my reasoning.

## Comment 1 — Rename
**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` and updated both call sites in `routes/watchlist/watchlist.py` (the import statement and the function call).

**How I verified:**
Used grep to search for any remaining references to `save_to_watchlist` (found none) and confirmed the new name `add_to_watchlist` appears in exactly 3 places: the function definition and two call sites in the route. Ran `pytest tests/ -v` — all 7 tests passed.

## Comment 2 — Deduplication
**What I did:**
Added deduplication logic to `add_to_watchlist()` in `services/watchlist_service.py`, following the same pattern as `add_to_collection()`. This includes:
1. A new `AlreadyInWatchlistError` exception class
2. A query to check if an entry already exists for the user/film combination
3. Raising the exception before creating a duplicate entry
4. Also added a `__table_args__` unique constraint to `WatchlistEntry` in `models.py` (matching `CollectionEntry`'s pattern) as a database-level safeguard

**How I verified:**
Created `test_add_to_watchlist_duplicate_raises` in `tests/test_watchlist.py` that verifies: adding the same film twice raises `AlreadyInWatchlistError`, and only one entry exists in the database afterward. Test passes.

## Comment 3 — Missing test
**What I did:**
Created `tests/test_watchlist.py` with three tests following the same fixture and assertion structure as `tests/test_collection.py`:
- `test_add_to_watchlist_creates_entry` — verifies basic add works
- `test_add_to_watchlist_duplicate_raises` — verifies deduplication
- `test_add_to_watchlist_nonexistent_film_raises` — verifies `FilmNotFoundError` is raised for a fake film_id (following the same pattern as `test_add_to_collection_nonexistent_film_raises`)

**How I verified:**
Ran `pytest tests/test_watchlist.py -v` — all 3 tests passed. Ran full `pytest tests/ -v` — all 7 tests passed.

## Comment 4 — Default visibility
**My position:** Keep `public=True` as the default.

**Reasoning:** CineLog is a social film tracking platform at its core. A watchlist is inherently aspirational — films the user intends to watch, not private secrets. Defaulting to public encourages discovery: friends can see what you're planning to see, leave recommendations, or discover you share similar taste. This mirrors Letterboxd's default behavior, where lists are public unless explicitly marked otherwise. Privacy-by-default would create friction for the social, discovery-driven use case CineLog is built around.

**Tradeoff acknowledged:** The valid counterargument is that some users may be embarrassed about certain watchlist entries (guilty pleasures, spoilable films they haven't gotten to yet) and would prefer their watchlist hidden by default until they've curated it. A new user who doesn't understand the implications might accidentally expose their film interests. Private-by-default would be the safer, more conservative choice. I'm choosing social-by-default because I believe discovery and serendipity are core to the watchlist's value proposition, and a user who wants privacy can easily opt out — whereas discovering your watchlist was public all along feels like a betrayal of trust.

## Comment 5 — Sort order
**My position:** Keep alphabetical (`order_by(Film.title.asc())`) rather than date-added.

**Reasoning:** A watchlist is fundamentally a reference list, not a timeline. Users build watchlists incrementally — adding films as they hear about them from friends, reviews, or trailers — not in thematic batches. When a user opens their watchlist, they typically want to find a specific film, not see what they added most recently. Alphabetical ordering is more practical for lookups. The maintainer may prefer date-added for consistency with `get_collection()` and because "newest first" feels more dynamic, but I argue that this consistency is superficial — the two features serve different purposes: collection is chronological by nature (watched when?), watchlist is alphabetical by nature (findable where?).

**Engagement with maintainer's point:** The maintainer's preference for date-added is valid: it mirrors how the collection feature works, and recently-added films appearing first gives the watchlist a sense of recency and momentum. However, I believe the alphabetical approach better serves the primary use case (finding a film you've saved but haven't watched yet). A user who has 50+ watchlist entries and wants to re-sort by date can do so manually — but the default should optimize for the most common lookup, not the least common.

## Comment 6 — Rebase
**What conflicted:**
The watchlist branch was created before the UUID film ID refactor on main. After rebasing, the `WatchlistEntry.film_id` column still referenced `db.Integer` while `Film.id` on main is now `db.String(36)`. This type mismatch would cause database errors.

**How I resolved it:**
Updated `WatchlistEntry.film_id` in models.py from `db.Integer` to `db.String(36)` to match the refactored `Film.id` type. Also updated the `add_to_watchlist` service function and docstrings to reflect UUID film_ids.

**How I verified no conflict remains:**
Ran `pytest tests/ -v` — all tests pass. Verified models have consistent UUID types throughout.

## PR Description

### Feature Overview
The watchlist feature allows users to save films they want to watch later — a planning queue distinct from the collection (films already watched). New endpoints:
- `GET /watchlist/<user_id>` — Returns the user's watchlist
- `POST /watchlist/<user_id>/add` — Adds a film to the watchlist

### Design Decisions
1. **Default visibility = public**: Watchlist entries are public by default to encourage social discovery, matching CineLog's social DNA. Users who want privacy can set `public=False`.

2. **Sort order = alphabetical**: The watchlist is sorted A-Z by film title (not by date added), because users typically want to find a specific saved film rather than browse by when they added it.

### Manual Testing
```bash
# Run tests
pytest tests/ -v

# Start the app
python app.py

# Add a film to watchlist
curl -X POST http://localhost:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film-uuid>"}'

# View watchlist
curl http://localhost:5000/watchlist/<user_id>
```
