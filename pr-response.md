# PR Response Doc — CineLog Watchlist Feature

## AI Usage
Used Claude Code throughout this project. In Milestone 1, I used it to understand how `add_to_collection()` works and what pattern the deduplication check follows. In Milestone 2, I asked it to help identify all call sites of `save_to_watchlist()` before renaming. For Comments 4 and 5, I drafted my own positions first, then asked: "What counterargument would a careful code reviewer raise against keeping public=True as the default?" The AI raised the privacy-by-default principle and GDPR data minimization, which I had partially addressed but not framed clearly — I revised my Comment 4 reasoning to explicitly acknowledge the tradeoff. For Comment 5, the AI's counterargument (that alphabetical is better for large lists) was something I had already considered and rejected; no revision needed there. For commit history cleanup, I asked the AI to verify my commit messages followed conventional commit format before finalizing.

## Comment 1 — Rename
**What I did:**
Before touching any file, I ran `grep -rn "save_to_watchlist" --include="*.py"` project-wide to find every call site. It returned three results: the function definition on line 12 of `services/watchlist_service.py`, and both the import (line 8) and the call (line 32) in `routes/watchlist/watchlist.py`. I renamed all three — the `def save_to_watchlist` to `def add_to_watchlist`, the import, and the call — in two separate files.

**How I verified:**
After the edits, re-ran the same grep: zero results. Then ran `pytest tests/ -v` — 4/4 passed (no watchlist tests existed yet at this point). Committed as a standalone rename with no other changes mixed in.

## Comment 2 — Deduplication
**What I did:**
Added an `AlreadyInWatchlistError` exception class to `services/watchlist_service.py` and inserted a deduplication guard inside `add_to_watchlist()` immediately after the film-exists check. The guard uses `WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()` — if an entry is found, it raises `AlreadyInWatchlistError`. I modeled this directly on `add_to_collection()` in `services/collection_service.py`, which uses the same `filter_by(...).first()` → raise pattern with `AlreadyInCollectionError`.

I also updated `routes/watchlist/watchlist.py` to import `AlreadyInWatchlistError` and wrap the `add_to_watchlist()` call in a try/except that returns 409 Conflict — matching how the collection route handles duplicates.

**How I verified:**
- `pytest tests/ -v` — 4/4 passed.
- The `WatchlistEntry` model has a `UniqueConstraint("user_id", "film_id")`, so the database would reject a duplicate at the DB layer regardless. But the explicit service-layer check raises a clean, typed exception instead of a raw SQLAlchemy integrity error — same rationale as `add_to_collection()`.

## Comment 3 — Missing test
**What I did:**
Created `tests/test_watchlist.py` modeled on `tests/test_collection.py`. I used `test_add_to_collection_nonexistent_film_raises` (lines 98–107 in `test_collection.py`) as the template: same `app` fixture (isolated in-memory SQLite), same `sample_user` fixture, same `pytest.raises()` assertion structure. The test passes a fake UUID (`00000000-0000-0000-0000-000000000000`) to `add_to_watchlist()` and expects `FilmNotFoundError` before any DB write occurs.

**How I verified:**
- `pytest tests/test_watchlist.py -v` — 1 passed.
- `pytest tests/ -v` — 5 passed (all 4 collection tests + the new watchlist test).

## Comment 4 — Default visibility
**My position:**
Keep `public=True` as the default.

**Reasoning:**
CineLog is a social film discovery platform. The primary value of a watchlist — unlike a personal diary — is that it's shareable: friends recommend films based on what you haven't seen yet, users coordinate watch parties around shared queues, and discovery happens when people can see what others plan to watch. Defaulting to public enables all of these without any extra friction. This is also consistent with how comparable platforms (Letterboxd watchlists, Goodreads reading lists) handle social lists — public default, with an opt-out for users who want privacy. The data involved is film titles, not anything sensitive, so the exposure risk is low.

**Tradeoff acknowledged:**
The privacy-by-default argument is real: some users don't read settings and may be surprised to find their watchlist is visible to others. The "principle of least privilege" and GDPR data minimization both favor private defaults, because explicit opt-in for sharing is more respectful than opt-out. If CineLog ever adds features like "films I'm embarrassed to admit I want to watch" or user-defined list categories, the calculus shifts — at that point, private default makes more sense. For now, with watchlists that only contain film titles and a platform whose value proposition is social discovery, public default is the right call for the majority use case.

## Comment 5 — Sort order
**My position:**
Agree with the reviewer — sort by `date_added` descending (newest first). Already implemented.

**Reasoning:**
A watchlist is a personal queue for future watching, not a reference catalog. The most common actions when opening a watchlist are: "what did I just add?" and "what do I want to watch tonight?" Both of these favor recency over alphabetical order. Alphabetical order would only be more useful if users regularly scan for a specific film they already know is on the list — but if you know the title, you'd search, not browse. Date-added ordering is also consistent with `get_collection()`, which keeps the two list-type endpoints behaving the same way.

**Engagement with reviewer's point:**
The reviewer's reasoning — "most users want to see what they added recently" — is correct, and I initially underweighted it. I was optimizing for the browsing experience of a large, stable list, but watchlists are inherently dynamic: the most valuable signal is "what's new to me." Alphabetical order also breaks down as a navigation tool on long lists (scroll to a section, not scan every title). Date-added also carries implicit priority: if you added something recently, it's more top-of-mind to watch. I have no strong counterargument to the reviewer's preference, so I implemented it.

## Comment 6 — Rebase
**What conflicted:**
There were no git merge conflicts when rebasing — `git rebase origin/main` returned "Current branch feature/watchlist is up to date" because origin/main had not moved since the branch was created. The UUID-related issue the reviewer flagged was a code inconsistency, not a merge conflict: the watchlist service docstring still said `film_id (int): ID of the film. (Note: integer — pre-refactor)` and the route docstring said `Body: { "film_id": <int> }`, both left over from writing the initial feature against an older mental model. The actual runtime code already used string IDs correctly (`db.session.get(Film, film_id)` works with UUIDs).

**How I resolved it:**
Fixed both stale references: updated the `add_to_watchlist()` docstring to `film_id (str): UUID of the film.` and updated the route comment to `Body: { "film_id": "<uuid>" }`. These were committed in the same commit as the sort-order change (Comment 5), since both were pre-rebase cleanup of the initial implementation.

**How I verified no conflict remains:**
- `grep -rn "film_id.*int\|<int>" --include="*.py"` returns no matches in the watchlist files.
- `git log --oneline feature/watchlist` shows a linear history with no merge commits — all commits are direct descendants.
- `pytest tests/ -v` — 5/5 passed.

## Git Log (post-rebase clean history)

![git log output](<Screenshot 2026-07-12 at 7.18.15 PM.png>)

```
0c1ac20 docs: add pr-response.md with design decisions and review responses
f315ee4 fix: sort watchlist by date_added and update stale film_id references to UUID
99681c7 test: add test for nonexistent film_id in add_to_watchlist
79b8b6b fix: add deduplication check to prevent duplicate watchlist entries
6507cf8 fix: rename save_to_watchlist to add_to_watchlist per naming convention
3796868 feat: add WatchlistEntry model and watchlist endpoints
```
6 commits, all conventional format (`feat:`, `fix:`, `test:`, `docs:`), linear history — no merge commits.

## PR Description

### Summary

This PR adds a watchlist feature to CineLog. Users can now save films they want to watch in the future — separate from their collection, which tracks films they've already seen. The watchlist supports adding films, viewing the list, and prevents duplicate entries.

### What changed

- **Model** — `WatchlistEntry` in `models.py` stores `user_id`, `film_id`, `date_added`, and a `public` visibility flag. A unique constraint on `(user_id, film_id)` enforces no duplicates at the database level.
- **Service** — `services/watchlist_service.py` has `add_to_watchlist()` (checks the film exists, checks for duplicates, then inserts) and `get_watchlist()` (returns entries sorted newest-first).
- **Routes** — `routes/watchlist/watchlist.py` exposes two endpoints: `GET /watchlist/<user_id>` and `POST /watchlist/<user_id>/add`. The POST returns 404 if the film doesn't exist and 409 if it's already on the watchlist.
- **Tests** — `tests/test_watchlist.py` covers the nonexistent-film case for `add_to_watchlist()`.

### Design decisions

**Visibility default — `public=True`:** Watchlists are public by default because CineLog is a social discovery platform. The core use case is sharing what you plan to watch so friends can make recommendations and coordinate. Film titles are not sensitive data, so the exposure risk is low. Users who want a private list can opt out. A private default would protect inattentive users but would work against the platform's social value for everyone else.

**Sort order — newest first:** `get_watchlist()` sorts by `date_added` descending. A watchlist is a personal queue, not a reference catalog — the most useful thing to surface is what you added recently, not a sorted index of titles. This also matches the behavior of `get_collection()`, keeping the two list endpoints consistent.

### Manual testing

Start the app with `python app.py`. You'll need a user UUID and a film UUID — get film IDs from `GET /films/`.

1. **Add a film to the watchlist**
   ```
   POST /watchlist/<user_id>/add
   Content-Type: application/json
   {"film_id": "<film_uuid>"}
   ```
   Expected: `201` — returns the new entry with `id`, `user_id`, `film_id`, `date_added`, `public`.

2. **Try adding the same film again (deduplication)**
   Send the identical POST request a second time.
   Expected: `409 Conflict` — `{"error": "Film '<id>' is already on this user's watchlist"}`.

3. **Try adding a film that doesn't exist**
   ```
   POST /watchlist/<user_id>/add
   {"film_id": "00000000-0000-0000-0000-000000000000"}
   ```
   Expected: `404` — `{"error": "No film found with id '...'"}`.

4. **View the watchlist**
   ```
   GET /watchlist/<user_id>
   ```
   Expected: `200` — array of film objects, each with `date_added` and `public` fields, ordered newest-first. Add two films a few seconds apart to confirm the ordering.

5. **Run the test suite**
   ```
   pytest tests/ -v
   ```
   Expected: 5 passed.
