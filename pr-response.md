# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used Claude Code (Claude Sonnet 4.6) throughout this project for codebase orientation and implementation assistance.

**Codebase orientation:** I had Claude read and summarize `models.py`, `services/collection_service.py`, and `tests/test_collection.py` before touching any code. This let me understand the naming conventions (`verb_to_noun`), the deduplication pattern (query-first, raise a typed error on duplicate), and the test fixture structure (isolated in-memory SQLite DB per test session) before reading the review comments.

**Comment 4 stress-test:** After drafting my position on the `public=True` default, I asked Claude: "What counterargument would a careful code reviewer raise against keeping public=True as the default?" The AI surfaced the point that users on a film tracking app may be embarrassed by queued-but-never-watched films and might expect a private-by-default model similar to bookmarks. I revised my response to directly acknowledge this tradeoff.

**Comment 5 stress-test:** After writing my sort-order argument, I asked Claude to challenge it. The AI pointed out that alphabetical sort is familiar to users who treat their watchlist like a reference list. I engaged with this directly in my response rather than ignoring it.

**Commit format check:** Before the final push, I gave Claude my `git log --oneline` output and asked whether each message followed conventional commit format. It confirmed all messages were correctly formatted.

**Final submission pass:** I used Claude Code (Claude Fable 5) to audit the branch against the project rubric before submitting. It caught that my two stretch-feature commits bundled their tests into the `feat:` commits, violating the "one logical change per commit" rule in `CONTRIBUTING.md`. Since those commits were not yet pushed, I split each one into a separate `feat:` and `test:` commit, and updated this doc to cover the stretch features.

All code changes (rename, deduplication, tests, UUID fix) were written by me with Claude as a reference tool, not a code generator. The design arguments in Comments 4 and 5 are my own reasoning; AI was used only to surface counterarguments I then addressed.

---

## Comment 1 — Rename

**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`. Updated the import and call site in `routes/watchlist/watchlist.py`. Used a project-wide search to confirm no other references remained.

The name `save_to_watchlist` breaks the project's `verb_to_noun` convention (documented in `CONTRIBUTING.md` and demonstrated by `add_to_collection`, `remove_from_collection`, `get_collection`). "Save" implies persistence mechanics; "add" describes the user intent, which is consistent with how the collection feature is named.

**How I verified:**
Searched for `save_to_watchlist` across the entire project after the rename — zero results. Ran `pytest tests/ -v` and all tests passed.

---

## Comment 2 — Deduplication

**What I did:**
Added `AlreadyInWatchlistError` to `watchlist_service.py` (parallel to `AlreadyInCollectionError` in `collection_service.py`). Added a query-before-insert check inside `add_to_watchlist()` that raises `AlreadyInWatchlistError` if a `WatchlistEntry` with the same `user_id` + `film_id` already exists.

I followed the exact pattern from `add_to_collection()`:
```python
existing = WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()
if existing:
    raise AlreadyInWatchlistError(f"Film '{film_id}' is already in this user's watchlist")
```

The route handler was updated to catch `AlreadyInWatchlistError` and return HTTP 409.

**How I verified:**
Ran `pytest tests/test_watchlist.py -v`. The duplicate test (`test_add_to_watchlist_duplicate_raises`) passes, confirming the guard works. Also ran the full suite to confirm nothing regressed.

---

## Comment 3 — Missing test

**What I did:**
Created `tests/test_watchlist.py` with four tests:

1. `test_add_to_watchlist_nonexistent_film_raises` — mirrors `test_add_to_collection_nonexistent_film_raises`; confirms `FilmNotFoundError` is raised when a UUID that doesn't exist in the database is passed
2. `test_add_to_watchlist_creates_entry` — basic happy-path test; confirms a `WatchlistEntry` is persisted
3. `test_add_to_watchlist_duplicate_raises` — confirms `AlreadyInWatchlistError` is raised and only one entry exists after two attempts
4. `test_get_watchlist_returns_newest_first` — edge case: confirms `get_watchlist()` returns entries in date-added descending order (most recent first), matching the sort behavior of `get_collection()`

I used `tests/test_collection.py` as my template: same fixture structure (`app`, `sample_user`, `sample_film`), same `app.app_context()` wrapping, same assertion style.

(The suite later grew to seven tests as the stretch features were added — see the Stretch Features section below.)

**How I verified:**
```
pytest tests/test_watchlist.py -v
```
All four tests pass. Full suite (`pytest tests/ -v`) also passes.

---

## Comment 4 — Default visibility

**My position:**
Keep `public=True` as the default for `WatchlistEntry`.

**Reasoning:**
CineLog is explicitly a *community* film tracking app. Users who create accounts on a social film platform have a different expectation than users of a personal notes app — they are there, at least in part, to share taste and discover what others are watching. The watchlist's primary social value is visibility: "what are people planning to watch?"

Platforms in this space (Letterboxd, Trakt) default watchlists to public precisely because the opt-in friction of making things public suppresses sharing below what users actually want. If a user must explicitly flip a toggle to be seen, many won't — and the community loses signal. Defaulting to public means the common case (share my watchlist) requires no friction, and the uncommon case (hide my queue) requires one deliberate action.

**Tradeoff acknowledged:**
A reviewer argued users might feel embarrassed by films they queued and never watched, or may add sensitive titles they don't want public. This is a real concern — a private-by-default model does lower the social risk of adding something. My counter: the appropriate mitigation is a clear per-entry visibility toggle in the UI (which the `public` field supports), not a default that works against the platform's social purpose. Users who want privacy have an explicit path; the default should serve the majority case.

---

## Comment 5 — Sort order

**My position:**
I implemented date-added descending (most recently added first), matching the reviewer's request and the existing `get_collection()` sort.

**Reasoning:**
The core argument is **consistency and recency**. When a user opens their watchlist, they most likely want to act on what they added recently — the film they saw a trailer for last night, the recommendation from a friend this week. Alphabetical sort optimizes for lookup (finding a specific title you already know is there); date-added sort optimizes for action (deciding what to watch next). For a watchlist that is meant to be consumed, recency is the more useful default.

**Engagement with reviewer's point:**
The reviewer noted that the original alphabetical sort has merit: users familiar with reference lists (bookshelves, queues) find alpha order intuitive. I take this seriously. But CineLog's collection feature — which is more "permanent" and reference-like — already uses date-added sort. Making the watchlist *also* date-added creates a consistent mental model across the app: both lists sort newest-first. If we used alpha for watchlist and date-added for collection, users would have to remember which list uses which sort. Consistency wins here even if alphabetical isn't wrong in the abstract.

---

## Comment 6 — Rebase

**What conflicted:**
`models.py` had a merge conflict in the `Film` and `WatchlistEntry` (and `CollectionEntry`) model definitions. The `main` branch refactor (`refactor: migrate film IDs from integer to UUID`) changed:
- `Film.id` from `db.Column(db.Integer, primary_key=True, autoincrement=True)` to `db.Column(db.String(36), primary_key=True, default=generate_uuid)`
- `CollectionEntry.film_id` from `db.Column(db.Integer, ...)` to `db.Column(db.String(36), ...)`

The `feature/watchlist` branch had added `WatchlistEntry` with `film_id = db.Column(db.Integer, db.ForeignKey("film.id"), nullable=False)`, which conflicted with the refactored `models.py` on main.

**How I resolved it:**
During `git rebase origin/main`, Git stopped at the conflict in `models.py`. I:
1. Kept the UUID-based `Film.id` definition from main
2. Updated `WatchlistEntry.film_id` to `db.Column(db.String(36), db.ForeignKey("film.id"), nullable=False)` (matching `CollectionEntry.film_id` on main)
3. Updated the docstring in `watchlist_service.py` to remove the stale `film_id (int): ID of the film. (Note: integer — pre-refactor)` annotation, replacing it with `film_id (str): UUID of the film.`
4. Ran `git add models.py services/watchlist_service.py` and `git rebase --continue`

**How I verified no conflict remains:**
- `git log --oneline` shows no merge commits — all commits are linear
- `git status` shows clean working tree
- `pytest tests/ -v` passes with the rebased code

---

## Stretch Features

### 1. `remove_from_watchlist()`

**What I did:**
Added `remove_from_watchlist(user_id, film_id)` to `watchlist_service.py`, following the `remove_from_collection()` pattern in `collection_service.py` exactly: query for the entry by `user_id` + `film_id`, raise a typed error if it doesn't exist, otherwise delete and commit. I added `NotInWatchlistError` (parallel to `NotInCollectionError`) for the missing-entry case — the service raises a domain error rather than letting the caller hit a `None` or a database error.

The route layer exposes `DELETE /watchlist/<user_id>/remove` with `{ "film_id": "<uuid>" }` in the body. It returns 200 with a confirmation message on success, 404 with an error message when the film isn't on the watchlist, and 400 if `film_id` is missing from the request body. This mirrors the collection's remove endpoint shape.

**Tests:** Two tests in `tests/test_watchlist.py`, committed separately as a `test:` commit: `test_remove_from_watchlist_removes_entry` (happy path — the entry is gone from the database after removal) and `test_remove_from_watchlist_not_in_watchlist_raises` (removing a film that was never added raises `NotInWatchlistError`).

### 2. Additional tests beyond Comment 3

Beyond the required nonexistent-`film_id` test, I added three more tests in separate `test:` commits as the stretch features landed:

- The two `remove_from_watchlist` tests described above. I chose the never-added case specifically because it's the edge most likely to surface as a raw database error or silent no-op if unhandled — the test pins down that the caller gets a typed, catchable error instead.
- `test_add_to_watchlist_respects_public_false` — verifies that `public=False` is actually **persisted**, not just echoed back on the returned object. I chose this case because the default is applied in two places (the route's `data.get("public", True)` and the model column default), so a bug that dropped the parameter between route and service would be invisible to a happy-path test: everything would still return 201 and the entry would silently be public.

### 3. Visibility toggle (`public` parameter)

**How it works:** `add_to_watchlist()` takes a `public=True` keyword argument and stores it on the `WatchlistEntry.public` column. The route reads it from the request body with `data.get("public", True)`, so the field is optional.

**Default:** `True` (public) — see Comment 4 for the full reasoning.

**How a caller uses it:** Include `"public": false` in the POST body to create a private entry:

```bash
curl -X POST http://127.0.0.1:5000/watchlist/<user_uuid>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>", "public": false}'
```

Omitting the field creates a public entry. The `GET /watchlist/<user_id>` response includes the `public` field on each film so callers can display visibility state.

---

## PR Description

### Watchlist Feature — Add films to a personal queue

This PR adds a watchlist feature to CineLog, allowing users to save films they intend to watch. It is distinct from the collection (films already watched): the watchlist is forward-looking, the collection is a log.

#### What this feature does

- `POST /watchlist/<user_id>/add` — Add a film to a user's watchlist. Accepts `{ "film_id": "<uuid>", "public": true }` (`public` is optional, defaults to `true`). Returns 409 if the film is already on the watchlist, 404 if the film doesn't exist.
- `GET /watchlist/<user_id>` — Return all films on a user's watchlist, sorted by date added descending (most recently added first).
- `DELETE /watchlist/<user_id>/remove` — Remove a film from the watchlist. Accepts `{ "film_id": "<uuid>" }`. Returns 200 on success, 404 if the film isn't on the watchlist.

#### Design decisions

1. **Default visibility: `public=True`** — Because CineLog is a community platform, watchlist entries default to public. Users who want a private queue can set `"public": false` explicitly per entry. This matches the platform's social purpose while giving privacy-conscious users an explicit opt-out.

2. **Sort order: date-added descending** — `get_watchlist()` returns entries newest-first, consistent with `get_collection()`. This optimizes for the "what should I watch next?" use case and creates a uniform mental model across both lists.

#### Manual testing steps

```bash
# Start the app
python app.py

# Seed a user and film via sqlite3 or a seed script (no admin endpoint exists)
# Then test the endpoints:

# Add a film to watchlist
curl -X POST http://127.0.0.1:5000/watchlist/<user_uuid>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'
# Expected: 201 with the WatchlistEntry as JSON

# Add the same film again (dedup check)
curl -X POST http://127.0.0.1:5000/watchlist/<user_uuid>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'
# Expected: 409 with error message

# Add a fake film_id
curl -X POST http://127.0.0.1:5000/watchlist/<user_uuid>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "00000000-0000-0000-0000-000000000000"}'
# Expected: 404 with error message

# Get the watchlist
curl http://127.0.0.1:5000/watchlist/<user_uuid>
# Expected: 200 with array of film dicts including date_added and public fields

# Remove the film from the watchlist
curl -X DELETE http://127.0.0.1:5000/watchlist/<user_uuid>/remove \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'
# Expected: 200 with confirmation message

# Remove it again (not on watchlist anymore)
curl -X DELETE http://127.0.0.1:5000/watchlist/<user_uuid>/remove \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'
# Expected: 404 with error message
```

Run the test suite:
```bash
pytest tests/ -v
```

---

## git log --oneline

![git log --oneline on feature/watchlist showing conventional commits with no merge commits](cinelog.png)

Branch commits at submission time (linear history, no merge commits — verified with `git log --merges main..HEAD`, which returns nothing):

```
62f6c47 test: add test for public visibility parameter
4695772 feat: add public visibility parameter to add_to_watchlist
5c29d4b test: add tests for remove_from_watchlist
3a15324 feat: add remove_from_watchlist endpoint and service function
5c7cab8 docs: add pr-response.md with review responses and design decisions
53859e2 fix: update WatchlistEntry film_id to UUID after main branch refactor
1e3ad22 test: add test suite for watchlist service
26913ff fix: add deduplication check to prevent duplicate watchlist entries
2feb44a fix: rename save_to_watchlist to add_to_watchlist per naming convention
f543836 fix: update film retrieval method to use db.session.get in collection and watchlist services
561c818 feat: add WatchlistEntry model and watchlist endpoints
```

One final `docs:` commit (updating this document with the stretch-feature sections and this log) follows as the branch tip.
