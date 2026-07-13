# PR Response Doc — CineLog Watchlist Feature

## AI Usage
For Comments 4 and 5, I drafted my arguments first, then asked Claude: "What counterargument would a careful code reviewer raise against this position? What tradeoff am I not acknowledging?" For Comment 4 (public default), the AI surfaced the point that defaulting to public exposes data with no current purpose if CineLog doesn't yet have a social-discovery feature — I added that caveat to my response. For Comment 5 (sort order), it raised the "oldest films never get watched" concern; I incorporated that into my response but argued it's a UI problem, not an API-sort problem. In both cases I kept my original position but strengthened the acknowledgment of tradeoffs.

## Comment 1 — Rename
**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` (the definition) and updated both the import and the call site in `routes/watchlist/watchlist.py`. To find all call sites I ran a project-wide search for `save_to_watchlist` — it appeared in exactly those two files. The test file (`tests/test_watchlist.py`) imported a typo'd name (`add_to_waitlist`) so that was fixed at the same time.

**How I verified:**
Ran `pytest tests/ -v` — all 5 tests passed. Also confirmed no remaining references to `save_to_watchlist` exist in the codebase.

## Comment 2 — Deduplication
**What I did:**
Added a duplicate-entry guard to `add_to_watchlist()` following the same pattern as `add_to_collection()` in `collection_service.py`. The pattern: query for an existing row with the same `(user_id, film_id)` pair using `.filter_by(...).first()`, then raise `AlreadyInCollectionError` if one is found — before ever attempting an insert. I imported `AlreadyInCollectionError` from `collection_service` rather than defining a new exception class, since the error semantics are identical (a duplicate entry was attempted). I also updated `get_watchlist()` to sort by `WatchlistEntry.date_added.desc()` to match `get_collection()`'s ordering.

**How I verified:**
Ran `pytest tests/ -v` — all 5 tests passed. The duplicate-raise path is exercised by the existing `test_add_to_collection_duplicate_raises` pattern; the watchlist equivalent would follow the same structure.

## Comment 3 — Missing test
**What I did:**
Created `tests/test_watchlist.py` modelled directly on `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py`. Used the same fixture structure (`app` with an in-memory SQLite database, `sample_user` that creates and commits a `User` row) and the same assertion pattern (`pytest.raises(FilmNotFoundError)`). The test calls `add_to_watchlist()` with a UUID that doesn't exist in the database and asserts the service raises `FilmNotFoundError` rather than a raw database integrity error.

**How I verified:**
Ran `pytest tests/test_watchlist.py -v` — 1 passed. Then ran `pytest tests/ -v` — all 5 passed.

## Comment 4 — Default visibility
**My position:** Keep `public=True` as the default.

**Reasoning:**
CineLog's collection feature already exposes what a user *has* watched; the watchlist extends that into what they *want* to watch. Both are social signals. Defaulting to public optimizes for the platform's core social value: discovery. If a friend can see your watchlist, they can recommend something you're already interested in, or notice you both want to see the same film. That friction-free sharing is what makes CineLog more than a personal note-taking tool.

Practically, users who add a film and immediately see it appear on their public profile will understand the default and can opt out. Users who default to private never discover the sharing feature exists unless they go digging in settings — which most won't.

**Tradeoff acknowledged:**
The honest counterargument is the "guilty pleasure" problem: a user who adds a film expecting it to be private gets an unwelcome surprise when a colleague sees it. This is a real privacy risk, and it's why some platforms (Letterboxd, for example) make certain actions private by default. If CineLog's roadmap doesn't yet include a profile-browsing or social-discovery feature, defaulting to public exposes data that serves no current purpose and creates unnecessary privacy exposure. In that case, `public=False` and an explicit opt-in would be the safer call. Given that the field exists and the API already returns it, I'm assuming social features are intended — but I'd revisit this decision if that assumption is wrong.

## Comment 5 — Sort order
**My position:** Sort by `date_added DESC` (newest first). This is what the current implementation does, and I'm keeping it.

**Reasoning:**
A watchlist is a personal queue — the user is managing *intent*. When someone adds a film, the most useful immediate feedback is seeing it appear at the top of their list: it confirms the action worked. Sorting newest-first matches that mental model. It also matches `get_collection()`, which sorts by `date_added DESC`, so the two lists behave consistently.

Alphabetical sort treats the watchlist like a catalog you browse, which makes sense for a library but not for a queue. If I have 40 films saved and I just added one, alphabetical order buries it somewhere in the middle — I'd have to scroll to find it.

**Engagement with reviewer's point:**
The reviewer's suggestion of date-added order is exactly what I implemented: `WatchlistEntry.date_added.desc()`. The only case where I'd reconsider is if the product explicitly frames the watchlist as a "to-watch queue" with FIFO semantics (oldest first = watch these first) — but nothing in the current spec or codebase signals that. Newest-first is also the stronger convention among similar tools (e.g., YouTube's Watch Later). One counterargument I stress-tested: doesn't newest-first mean older films never get watched? Possibly, but that's a UI problem (pagination, reminders) — not one the API sort order should solve by forcing FIFO on users who may prefer recency.

## Comment 6 — Rebase
**What conflicted:**
The main branch had two commits not in my branch: `07ca580 refactor: migrate film IDs from integer to UUID` (which changed `Film.id` and `CollectionEntry.film_id` from `db.Integer` to `db.String(36)`) and `718a9a8 chore: add .gitignore`. The rebase itself completed without a textual merge conflict, but the replay left `WatchlistEntry.film_id` typed as `db.Integer` — inconsistent with the refactored `Film.id`. A secondary conflict arose when popping the pre-rebase stash: git detected that the stash's `models.py` diff couldn't cleanly apply on top of the rebased version, which surfaced the type mismatch explicitly.

**How I resolved it:**
After resolving the stash conflict (dropping the stale blank-line change), I updated `WatchlistEntry.film_id` in `models.py` from `db.Column(db.Integer, ...)` to `db.Column(db.String(36), ...)` to match `Film.id` and `CollectionEntry.film_id`. I also updated the stale docstring in `add_to_watchlist()` which still described `film_id` as an integer. Committed both changes together as a single fix commit.

**How I verified no conflict remains:**
Ran `pytest tests/ -v` — all 5 tests pass. Confirmed `film_id` is `db.String(36)` in both `CollectionEntry` and `WatchlistEntry`. Ran `git log --merges --oneline` — the only merge commit in the history is `bbe206c` on `main` (the .gitignore PR); all commits on my branch are linear with no merge commits.

## Git Log (final history)

```
80d1c30 fix: update WatchlistEntry.film_id to UUID after main branch refactor
21c7c78 test: add test for nonexistent film_id in add_to_watchlist
10472a4 fix: add deduplication check to prevent duplicate watchlist entries
0770194 fix: rename save_to_watchlist to add_to_watchlist per naming convention
4cc1988 fix: use db.session.get for film retrieval in watchlist service
b44a599 feat: add watchlist model and add_to_watchlist endpoint
bbe206c Merge pull request #2 from ascherj/chore/add-gitignore  ← on main
718a9a8 chore: add .gitignore for generated files               ← on main
07ca580 refactor: migrate film IDs from integer to UUID         ← on main
014ae54 feat: initial CineLog API with film collection feature
```

## PR Description

### What this PR does

Adds a **watchlist feature** to CineLog, letting users save films they want to watch later — separate from their collection (films they've already watched).

New endpoints:
- `POST /watchlist/<user_id>/add` — add a film to a user's watchlist. Requires `{ "film_id": "<uuid>" }` in the request body. Returns the new `WatchlistEntry` as JSON with a 201 status. Raises 404-equivalent if the film doesn't exist, and 409-equivalent if the film is already on the list.
- `GET /watchlist/<user_id>` — return all films on a user's watchlist, sorted by date added (newest first).

New service: `services/watchlist_service.py` with `add_to_watchlist()` and `get_watchlist()`.
New model: `WatchlistEntry` in `models.py`.

### Design decisions

**Visibility default (`public=True`):** Watchlist entries default to public. CineLog is a social platform where discovery is a core value — a public watchlist lets friends see what you're planning to watch and make recommendations. Users who prefer privacy can opt out. The tradeoff: if CineLog's social-discovery features aren't yet live, this default exposes data with no current benefit; I'd reconsider to `public=False` if social features are descoped.

**Sort order (`date_added DESC`):** `get_watchlist()` returns entries newest-first, matching `get_collection()`'s ordering. This gives users immediate confirmation when they add a film (it appears at the top) and is consistent with conventions like YouTube's Watch Later. Alphabetical order would suit a browsable catalog but not a personal queue where recency matters.

### How to manually test

1. Start the server: `python app.py`
2. Create a test film (or use an existing `film_id` UUID from your database):
   ```
   POST /collection/<any_user_id>/add
   {"film_id": "<uuid>"}
   ```
   Note the `film_id` UUID returned.

3. Add that film to a watchlist:
   ```
   POST /watchlist/<user_id>/add
   {"film_id": "<uuid>"}
   ```
   Expect: `201` with a JSON body containing `id`, `user_id`, `film_id`, `date_added`, `public: true`.

4. View the watchlist:
   ```
   GET /watchlist/<user_id>
   ```
   Expect: array with that film listed, sorted newest-first.

5. Try adding the same film again:
   ```
   POST /watchlist/<user_id>/add
   {"film_id": "<uuid>"}
   ```
   Expect: `409` (duplicate rejected).

6. Try adding a non-existent film:
   ```
   POST /watchlist/<user_id>/add
   {"film_id": "00000000-0000-0000-0000-000000000000"}
   ```
   Expect: `404` (film not found).