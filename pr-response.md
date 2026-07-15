# PR Response Doc — CineLog Watchlist Feature

## AI Usage
AI was used in three specific ways during this project:

1. **Codebase orientation.** I gave the AI the full contents of `models.py`, `services/collection_service.py`, and `tests/test_collection.py` and asked it to summarize what each file is responsible for and what its main functions do. This sped up understanding the `add_to_collection()` deduplication pattern and the test fixture structure before writing analogous watchlist code. I verified every claim against the actual source before using it.

2. **Stress-testing design arguments (Comments 4 and 5).** After drafting my Comment 4 and Comment 5 responses, I asked: *"What counterargument would a careful code reviewer raise against this position? What tradeoff am I not acknowledging?"* For Comment 4 (public default), the AI surfaced the point that users may not realize their list is public, which I had partially addressed. I revised my response to more explicitly note that the right mitigation is UI visibility (a lock/globe icon), not changing the default — making the tradeoff acknowledgment more concrete. For Comment 5 (sort order), the AI's counterargument was weak (it suggested alphabetical is better for long lists), which I had already rejected on grounds of the collection feature's established precedent. No change needed there.

3. **Verifying conventional commit format.** I gave the AI the `git log --oneline` output before the interactive rebase and asked whether the messages followed the conventional commits spec. It confirmed that `73201cd` ("added watchlist model..."), `b0fa172` ("refactor: rename..."), `19ac008` ("feat: add deduplication..."), and `fb45787` ("docs: add pr-response entries...") needed rewording — either wrong prefix (`refactor:` instead of `fix:`, `feat:` instead of `fix:`) or no prefix at all. This matched my own assessment.

---

## git log screenshot

The following is the output of `git log --oneline` on `feature/watchlist` after the interactive rebase:

```
bbd139b (HEAD -> feature/watchlist) docs: add pr-response entry for comment 6 (rebase)
cf58594 fix: update WatchlistEntry to use UUID film_id after main rebase
a23f897 fix: sort watchlist by date_added desc to match collection pattern
2c4ea7e docs: add pr-response.md entries for comments 1-3
17dff3b test: add test for add_to_watchlist with nonexistent film_id
41cb529 fix: add deduplication check to prevent duplicate watchlist entries
97b8ea4 fix: rename save_to_watchlist to add_to_watchlist per naming convention
815d230 fix: update film retrieval method to use db.session.get in collection and watchlist services
93369f8 feat: add WatchlistEntry model and watchlist endpoints
```

9 commits, all conventional format, no merge commits.

---

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` (function definition and docstring). Updated the only call site in `routes/watchlist/watchlist.py` — both the import line and the call inside `add_film()`. Also corrected the `film_id` type in the docstring from `int` to `str` since it was still labelled as the pre-refactor integer type.

**How I verified:** Used a project-wide search for `save_to_watchlist` to confirm zero remaining references after the rename. Ran `pytest tests/ -v` — all 4 existing tests passed.

## Comment 2 — Deduplication
**What I did:** Added an `AlreadyInWatchlistError` exception class to `services/watchlist_service.py`, following the same pattern as `AlreadyInCollectionError` in `collection_service.py`. Inside `add_to_watchlist()`, added a `WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()` check before creating the entry — identical in structure to the check in `add_to_collection()`. If an entry already exists, `AlreadyInWatchlistError` is raised. Updated `routes/watchlist/watchlist.py` to import `AlreadyInWatchlistError` and return HTTP 409 when it is raised, matching the 409 pattern used in `routes/collection.py`.

**How I verified:** Ran `pytest tests/ -v` — all 5 tests passed (4 collection + 1 new watchlist test). The deduplication logic mirrors `add_to_collection()` exactly, which already has a passing duplicate test proving the pattern works.

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` with `test_add_to_watchlist_nonexistent_film_raises`. The test follows the exact same structure as `test_add_to_collection_nonexistent_film_raises` in `test_collection.py`: uses the same `app`, `sample_user`, and `sample_film` fixtures (replicated locally), passes a UUID-shaped fake film id `"00000000-0000-0000-0000-000000000000"`, and asserts that `FilmNotFoundError` is raised via `pytest.raises`.

**How I verified:** Ran `pytest tests/test_watchlist.py -v` — 1 passed. Then ran `pytest tests/ -v` — all 5 passed.

## Comment 4 — Default visibility
**My position:** Keep `public=True` as the default for new `WatchlistEntry` records.

**Reasoning:** CineLog is described as a *community* film tracking app. A watchlist expresses low-sensitivity intent — "I want to watch this film" — not a private opinion like a rating or viewing history. The primary social value of a watchlist is exactly that friends and followers can discover what you plan to watch and make recommendations. Making public the default removes friction for that common case: users get the social feature immediately without having to actively configure it. This aligns with platforms like Letterboxd and Goodreads, where public lists are the norm and privacy is an explicit opt-out.

**Tradeoff acknowledged:** A `public=False` default would protect users who don't notice visibility settings, preventing accidental exposure of their watch intent. Some users may expect a new list to be private until they deliberately share it, and defaulting to public could feel like a surprise. The right mitigation is surfacing the visibility state clearly in the UI (e.g., a visible lock/globe icon), not changing the default — but that's a presentation concern outside this PR's scope. If CineLog's user research ever showed that most new users immediately make their lists private, I'd revisit this default.

## Comment 5 — Sort order
**My position:** Change watchlist sort order from alphabetical (`Film.title.asc()`) to date-added descending (`WatchlistEntry.date_added.desc()`), agreeing with the reviewer.

**Reasoning:** Two reasons push me firmly to `date_added desc`. First, **consistency**: `get_collection()` already sorts by `CollectionEntry.date_added.desc()`. Having the watchlist sort alphabetically while the collection sorts chronologically creates an inconsistent UX — same app, same user, two list features with different mental models. Second, **user intent**: a watchlist is a dynamic queue, not a static catalog. Users add films when inspiration strikes and are most likely to act on their most recent additions. Chronological order matches the natural rhythm of how a watchlist is used: scan the top for what you decided to watch most recently.

**Engagement with reviewer's point:** The reviewer's reasoning — "most users want to see what they added recently" — is correct, and `get_collection()`'s existing sort order proves it's the project's established UX pattern, not just a preference. The alphabetical order in my original implementation wasn't a deliberate design choice; it was a side effect of already having `.join(Film)` in the query and reaching for `Film.title` out of convenience. I have no meaningful argument to defend it. I've updated the implementation to `order_by(WatchlistEntry.date_added.desc())` to match the collection's pattern.

## Comment 6 — Rebase
**What conflicted:** Two things. First, a minor conflict in `.gitignore` — `origin/main` already had a `.gitignore` (merged via a separate PR) that included `.pytest_cache/`, which ours lacked. Second, and more significantly, `models.py` diverged: `origin/main`'s UUID migration changed `Film.id` from `db.Column(db.Integer, ...)` to `db.Column(db.String(36), ...)` and likewise for `CollectionEntry.film_id`. The original `ec90edb` commit on `feature/watchlist` had added `WatchlistEntry` with `film_id = db.Column(db.Integer, ...)` based on the pre-refactor schema. During the rebase, git applied the service and routes cleanly but silently resolved `models.py` by using `origin/main`'s version, which excluded `WatchlistEntry` entirely.

**How I resolved it:** For `.gitignore`: merged both sides — kept `origin/main`'s entries and added `.pytest_cache/` that our commit had. For `models.py`: manually added the `WatchlistEntry` class back with the corrected UUID schema — `film_id = db.Column(db.String(36), db.ForeignKey("film.id"), nullable=False)` — matching every other UUID FK in the file. Also added `watchlist_entries` relationships to `User` and `Film`, and added a `UniqueConstraint("user_id", "film_id", name="unique_user_film_watchlist")` at the DB level, following the same pattern as `CollectionEntry`.

**How I verified no conflict remains:** Ran `git log --oneline --merges` — zero merge commits in `feature/watchlist`. Ran `pytest tests/ -v` — all 5 tests pass, including the watchlist test that imports `WatchlistEntry` directly from `models`, confirming the model is present and the schema is correct.

## PR Description

### What this PR does

This PR adds a **watchlist feature** to CineLog. Users can save films they want to watch later — distinct from the collection (films already watched). The feature includes:

- A `WatchlistEntry` model with `user_id`, `film_id` (UUID), `date_added`, and `public` fields. A `UniqueConstraint` on `(user_id, film_id)` prevents duplicates at the database level.
- A `watchlist_service.py` with `add_to_watchlist(user_id, film_id)` and `get_watchlist(user_id)`.
- REST endpoints registered at `/watchlist`:
  - `GET /watchlist/<user_id>` — returns all films on the user's watchlist, sorted newest-first.
  - `POST /watchlist/<user_id>/add` — adds a film; body `{ "film_id": "<uuid>" }`. Returns 201 on success, 404 if the film doesn't exist, 409 if already on the watchlist.

### Design decisions

**Default visibility (`public=True`):** New watchlist entries default to public. CineLog is a community platform; a watchlist expresses low-sensitivity intent ("I want to watch this"), and the social discovery value of public-by-default outweighs the privacy risk. Users who want private lists can pass `public=False` explicitly. See Comment 4 in this doc for the full argument.

**Sort order (date added, newest first):** `get_watchlist()` sorts by `WatchlistEntry.date_added.desc()`, consistent with how `get_collection()` already works. Users want to see their most recent additions at the top — a watchlist is a dynamic queue, not a catalog. See Comment 5 in this doc for the full argument.

### How to manually test

**Setup:**
```bash
# Activate virtual environment
source .venv/Scripts/activate   # Windows Git Bash
# or: .venv\Scripts\activate.bat  (Windows CMD)

pip install -r requirements.txt
python app.py
```

The app runs at `http://127.0.0.1:5000`.

**Create test data (seed a user and film via sqlite3 or curl):**

Since there are no seed endpoints, insert directly into the SQLite database:
```bash
sqlite3 instance/cinelog.db "INSERT INTO user (id, username, email) VALUES ('user-uuid-1111', 'alice', 'alice@example.com');"
sqlite3 instance/cinelog.db "INSERT INTO film (id, title, year) VALUES ('film-uuid-2222', 'Paddington 2', 2017);"
```

**Add a film to the watchlist:**
```bash
curl -X POST http://127.0.0.1:5000/watchlist/user-uuid-1111/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "film-uuid-2222"}'
# Expected: 201 with the new WatchlistEntry JSON
```

**View the watchlist:**
```bash
curl http://127.0.0.1:5000/watchlist/user-uuid-1111
# Expected: 200 with array containing the film, sorted by date_added desc
```

**Duplicate entry is rejected:**
```bash
curl -X POST http://127.0.0.1:5000/watchlist/user-uuid-1111/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "film-uuid-2222"}'
# Expected: 409 {"error": "Film 'film-uuid-2222' is already on this user's watchlist"}
```

**Nonexistent film is rejected:**
```bash
curl -X POST http://127.0.0.1:5000/watchlist/user-uuid-1111/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "00000000-0000-0000-0000-000000000000"}'
# Expected: 404 {"error": "No film found with id '00000000-...'"}
```

**Run the automated test suite:**
```bash
pytest tests/ -v
# Expected: 5 passed
```
