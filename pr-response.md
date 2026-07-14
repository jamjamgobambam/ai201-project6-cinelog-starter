# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->
I used Claude Code throughout this project in a few distinct ways:

- **Verification, not just implementation:** For Comment 1 (rename) and Comment 2 (deduplication), I asked Claude to confirm the changes actually worked rather than trust the diff alone — it ran the real REST endpoints (`POST /watchlist/<user_id>/add`) through the Flask test client to check status codes and response bodies directly.
- **Bug-hunting for false positives:** For Comment 3 (missing test), I asked Claude to prove the new test wasn't passing vacuously. It temporarily removed the `FilmNotFoundError` guard in `add_to_watchlist()`, reran the test to confirm it failed as expected, then restored the guard — giving me actual evidence the test exercises the code path, not just an assumption that it does.
- **Rebase conflict resolution (Comment 6):** After rebasing `feature/watchlist` onto `main`'s `Film.id` integer-to-UUID refactor, I used Claude to resolve the resulting `models.py` conflict and to search the rest of the watchlist code for any remaining integer-ID assumptions I might have missed.
- **Drafting and refining Comments 4 and 5:** For both, I wrote my own initial position first, then asked Claude to help me think through counterarguments and tighten the prose. For Comment 4 (default visibility), I asked what a privacy-focused reviewer would push back on; Claude pointed out that "users don't think about privacy" cuts both ways, which sharpened how I framed the tradeoff I was already leaning toward, rather than changing my position. For Comment 5 (sort order), my position (date-added, matching the maintainer's stated preference) was decided before I asked for help; I used Claude only to fix grammar and tighten the explanation of why alphabetical sorting fails to reflect recency, the underlying argument and the decision to implement `WatchlistEntry.date_added.desc()` were mine.

## Comment 1 — Rename
**What I did:** 
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`, and updated the import and call site in `routes/watchlist/watchlist.py`, to follow the project's `verb_to_noun` naming convention (matching `add_to_collection()`).
**How I verified:**
I searched the codebase to confirm no references to `save_to_watchlist` remained anywhere (imports, call sites, or tests). I ran the existing test suite (`pytest tests/`) to confirm the rename didn't break anything else. I also exercised the real REST endpoint, `POST /watchlist/<user_id>/add`, through the Flask test client to confirm `add_to_watchlist()` is correctly wired up end to end and returns a 201 with the expected entry.

## Comment 2 — Deduplication
**What I did:** 
Added deduplication logic to `add_to_watchlist()` in `services/watchlist_service.py`: it now checks for an existing `WatchlistEntry` with the same `(user_id, film_id)` before inserting, and raises a new `AlreadyInWatchlistError` if one is found — mirroring the pattern already used in `add_to_collection()`. Updated the `POST /watchlist/<user_id>/add` route in `routes/watchlist/watchlist.py` to catch `AlreadyInWatchlistError` and return a 409, consistent with how the collection endpoint handles `AlreadyInCollectionError`.
**How I verified:**
I ran the existing test suite (`pytest tests/`) to confirm nothing else broke. I also exercised the real REST endpoint through the Flask test client: the first `POST /watchlist/<user_id>/add` for a given film returns 201, and a second POST for the same film returns 409 with an "already in this user's watchlist" error, confirming no duplicate entry is created.

## Comment 3 — Missing test
**What I did:** 
Created `tests/test_watchlist.py`, mirroring the fixture and test structure already used in `test_collection.py`. Added `test_add_to_watchlist_creates_entry`, `test_add_to_watchlist_duplicate_raises`, and `test_add_to_watchlist_nonexistent_film_raises`, matching `test_add_to_collection_creates_entry`, `test_add_to_collection_duplicate_raises`, and `test_add_to_collection_nonexistent_film_raises` in `test_collection.py`.
**How I verified:**
I ran the new tests and confirmed all three passed. To rule out a false positive on `test_add_to_watchlist_nonexistent_film_raises`, I temporarily removed the `FilmNotFoundError` guard in `add_to_watchlist()` and reran that test, confirming it failed as expected (`DID NOT RAISE FilmNotFoundError`), then restored the guard and confirmed the full suite passed again.

## Comment 4 — Default visibility
**My position:**
Keep `public=True` as the default.
**Reasoning:**
The watchlist is a social-oriented feature, similar to archive or like. Most users adding a film to their watchlist are not thinking about privacy and just expressing intent to watch something. Defaulting to public lets the feature support sharing without requiring an extra step.
**Tradeoff acknowledged:**
This is an opt-out model, so it favors convenience over privacy. Users who do care about privacy have no protection until they notice the setting and manually switch it, and new users may not realize their watchlist is public by default. If privacy complaints become common, we should consider surfacing this default explicitly at signup or when a user first adds a film.

## Comment 5 — Sort order
Default to date added
**Reasoning:**
The watchlist represents intent to watch, and that intent is time-sensitive: a film added yesterday is more likely to reflect what a user is currently interested in than one added six months ago. Sorting by date added surfaces that recency signal automatically. Alphabetical order has no relationship to relevance, it just means the same films (e.g., anything starting with "A") permanently occupy the top of the list regardless of how long ago they were added or whether the user still cares about them, which actively buries newer, more relevant entries.
**Engagement with reviewer's point:**
This directly matches the maintainer's stated reasoning that "most users want to see what they added recently," so I'm implementing date-added (newest first) as the default rather than proposing a third option. Alphabetical sorting still has value as a way to browse or search a long list, so rather than dropping it entirely, it could be added later as an optional sort parameter, but that's a separate enhancement, not a reason to make it the default. I updated `get_watchlist()` in `services/watchlist_service.py` to order by `WatchlistEntry.date_added.desc()` instead of `Film.title.asc()`, consistent with how `get_collection()` already sorts by newest first. While testing this change, I also found that `get_watchlist()` was broken independent of sort order — it relied on a `WatchlistEntry.film` relationship that didn't exist in `models.py`, so any call to it raised an `AttributeError`. I added that relationship (`film = db.relationship("Film", backref="watchlist_entries", lazy=True)`) so the endpoint works at all, and added `test_get_watchlist_returns_newest_first` in `tests/test_watchlist.py`, mirroring `test_get_collection_returns_newest_first`, to verify the new sort order.

## Comment 6 — Rebase
**What conflicted:**
I rebased `feature/watchlist` onto `main`, which had merged `refactor: migrate film IDs from integer to UUID` (`Film.id` changed from `db.Integer` to `db.String(36)`). My watchlist code still assumed integer film IDs, so rebasing surfaced two conflicts:
- `.gitignore` — a trivial conflict from `.pytest_cache/` being added on both branches independently.
- `models.py` — a real conflict: `WatchlistEntry` had never been re-added on top of main's refactored version of the file (none of my replayed commits' diffs actually touched that class, since it originated before the branch diverged), and the copy that did land still declared `film_id = db.Column(db.Integer, db.ForeignKey("film.id"), ...)`, which no longer matched `Film.id`'s new UUID type.

**How I resolved it:**
I resolved `.gitignore` by keeping the union of ignored paths (`.pytest_cache/`, `.venv/`, `venv/`). I resolved `models.py` by restoring `WatchlistEntry` and changing `film_id` to `db.String(36)`, matching `Film.id` and the pattern already used by `CollectionEntry.film_id`. I then searched the rest of the watchlist code for any remaining integer-ID assumptions and updated them: the `film_id (int)` docstring in `add_to_watchlist()` (`services/watchlist_service.py`) now reads `film_id (str): UUID of the film.`, and the `Body: { "film_id": <int> }` docstring in the `/watchlist/<user_id>/add` route (`routes/watchlist/watchlist.py`) now reads `Body: { "film_id": "<uuid>" }`. In `tests/test_watchlist.py`, `test_add_to_watchlist_nonexistent_film_raises` used `fake_film_id = 999999` (an int), which no longer meaningfully tests against a UUID-typed column, so I changed it to `"00000000-0000-0000-0000-000000000000"`, consistent with how `test_collection.py` tests the same case.

**How I verified no conflict remains:**
After `git rebase --continue` completed, `git status` showed a clean working tree with no unmerged paths, and `git rebase --continue` reported "Successfully rebased and updated refs/heads/feature/watchlist." I ran `git log --graph --oneline` to confirm the branch history is linear on top of main's refactor commit, with no new merge commits introduced by the rebase (`git log --merges` shows only the pre-existing `Merge pull request #2` from main, not anything created locally). Finally, I ran the full test suite (`pytest tests/`) and confirmed all 8 tests pass, including the watchlist tests exercising the UUID-typed `film_id`.

## Add remove_from_watchlist
**Implementation**
Added `remove_from_watchlist(user_id, film_id)` to `services/watchlist_service.py`, mirroring `remove_from_collection()`'s existing pattern: it looks up the `WatchlistEntry` for the given `(user_id, film_id)`, raises a new `NotInWatchlistError` if none exists, otherwise deletes the entry, commits, and returns `True`. Added the corresponding `DELETE /watchlist/<user_id>/remove` route in `routes/watchlist/watchlist.py`, matching the `DELETE /collection/<user_id>/remove` route: it reads `film_id` from the request body and catches `NotInWatchlistError`, returning a 404.

**Tests added**
Added `test_remove_from_watchlist_removes_entry` and `test_remove_from_watchlist_not_in_watchlist_raises` to `tests/test_watchlist.py`, following the same fixture and assertion structure as the existing `add_to_watchlist` tests.

**How I verified**
Ran the full test suite (`pytest tests/`) and confirmed all 10 tests pass. I also exercised the real REST endpoint through the Flask test client: `POST /watchlist/<user_id>/add` followed by `DELETE /watchlist/<user_id>/remove` returns 201 then 200, and calling `DELETE` a second time for the same film returns 404 with `"Film '<id>' is not on this user's watchlist"`, confirming the entry was actually removed rather than silently ignored.

## Add Second Test


## Additional test — beyond Comment 3
**Edge case chosen:** I already added another 2 different edge cases in comment 3. For here, `get_watchlist()` called with a `user_id` that doesn't exist in the database.

**Why:** All the tests added for Comment 3 exercise `add_to_watchlist()`, which explicitly validates its input and raises `FilmNotFoundError` for a bad `film_id`. `get_watchlist()` has no equivalent validation — it never checks that `user_id` corresponds to a real `User`, it just filters `WatchlistEntry` by `user_id`. I wanted a test that would catch a regression if someone later "improved" `get_watchlist()` by adding a `User` existence check that raises an error instead of returning an empty list — that would be a breaking behavior change for any caller (e.g. a new user with an empty watchlist) that currently expects `[]`.

Added `test_get_watchlist_nonexistent_user_returns_empty` in `tests/test_watchlist.py`, asserting that `get_watchlist()` returns `[]` for a nonexistent `user_id` rather than raising.

**How I verified:** Ran the full test suite (`pytest tests/`) and confirmed all 11 tests pass, including this one.

## Add visibility toggle to add_to_watchlist
**Implementation**
Added an optional `public` parameter to `add_to_watchlist(user_id, film_id, public=True)` in `services/watchlist_service.py`, so callers can set visibility explicitly instead of relying on the `WatchlistEntry.public` column default. The default (`True`) preserves the existing behavior from Comment 4. Updated the `POST /watchlist/<user_id>/add` route in `routes/watchlist/watchlist.py` to read an optional `"public"` field from the request body (`data.get("public", True)`) and pass it through.

**Tests added**
Added `test_add_to_watchlist_defaults_to_public` (confirms the existing default still holds when `public` isn't passed) and `test_add_to_watchlist_respects_explicit_public_false` (confirms passing `public=False` persists correctly) to `tests/test_watchlist.py`.

**How I verified**
Ran the full test suite (`pytest tests/`) and confirmed all 13 tests pass. I also exercised the real REST endpoint through the Flask test client: `POST /watchlist/<user_id>/add` without a `public` field still returns an entry with `public: true`, and passing `"public": false` in the body returns an entry with `public: false`.

## Screenshot
![alt text](image.png)

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->

### Overview
Adds the watchlist feature to CineLog: users can save films they want to watch later, remove them, and view their watchlist. This introduces three endpoints under `/watchlist`:

- `GET /watchlist/<user_id>` — returns the user's watchlist, sorted by most recently added first.
- `POST /watchlist/<user_id>/add` — adds a film to the user's watchlist. Body: `{ "film_id": "<uuid>", "public": true }` (`public` optional, defaults to `true`).
- `DELETE /watchlist/<user_id>/remove` — removes a film from the user's watchlist. Body: `{ "film_id": "<uuid>" }`.

Backed by a new `WatchlistEntry` model (`user_id`, `film_id`, `date_added`, `public`), and a `services/watchlist_service.py` module (`add_to_watchlist`, `remove_from_watchlist`, `get_watchlist`) following the same `verb_to_noun` pattern and error-handling conventions already used by `services/collection_service.py`.

### Design decisions
- **Default visibility (`public=True`):** Watchlist entries default to public, since the feature is meant to support sharing/discovery (see Comment 4). Callers can opt out per entry by passing `"public": false` on add.
- **Sort order (newest first):** `get_watchlist()` sorts by `date_added` descending rather than alphabetically, since recency is a better signal of current interest than title (see Comment 5).
- **Deduplication:** `add_to_watchlist()` raises `AlreadyInWatchlistError` (409) if the film is already on the user's watchlist, rather than silently creating a duplicate entry — mirroring `add_to_collection()`'s existing `AlreadyInCollectionError` behavior.
- **UUID film IDs:** `WatchlistEntry.film_id` is a UUID string (`db.String(36)`), consistent with `Film.id` after the `refactor: migrate film IDs from integer to UUID` change on `main` (see Comment 6).

### Manual testing steps
With the app running (`python app.py`, default `sqlite:///cinelog.db`):

1. Create a user and a film (e.g. via the existing `/films` and a direct DB insert, or reuse IDs from `/collection` testing).
2. Add a film to the watchlist:
   ```
   curl -X POST http://localhost:5000/watchlist/<user_id>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "<film_id>"}'
   ```
   Expect `201` with the new entry, `"public": true`.
3. Add the same film again — expect `409` with an "already in this user's watchlist" error.
4. View the watchlist:
   ```
   curl http://localhost:5000/watchlist/<user_id>
   ```
   Expect the film to appear, most-recently-added first if multiple entries exist.
5. Add a film with `"public": false` — expect the returned entry to have `"public": false`.
6. Remove a film:
   ```
   curl -X DELETE http://localhost:5000/watchlist/<user_id>/remove \
     -H "Content-Type: application/json" \
     -d '{"film_id": "<film_id>"}'
   ```
   Expect `200` with `{"message": "Removed from watchlist"}`.
7. Remove the same film again — expect `404` with a "not on this user's watchlist" error.

Automated coverage: `pytest tests/test_watchlist.py` (13 tests covering add, dedup, nonexistent film, remove, not-in-watchlist, sort order, nonexistent user, and visibility toggle).