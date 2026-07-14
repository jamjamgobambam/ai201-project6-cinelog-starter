# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used Claude Code (claude.ai/code) throughout this project for codebase orientation and implementation assistance. Specifically:

- **Orientation**: Asked for summaries of `models.py`, `collection_service.py`, and `test_collection.py` to understand existing patterns before reading the review comments.
- **Implementation**: Worked with the AI to implement Comments 1–3, following the existing patterns from the collection service.
- **Design argument stress-testing**: After drafting my responses to Comments 4 and 5, I used the AI to surface counterarguments — what a skeptical reviewer might push back on. For Comment 4, it raised the concern that users might not realize their watchlist is public by default; I incorporated that tradeoff explicitly in my response rather than ignoring it. For Comment 5, it confirmed my reasoning was well-grounded and consistent with the codebase.
- **Commit hygiene**: Used the AI to verify conventional commit format before finalizing history.

All design decisions and written arguments are my own reasoning, grounded in CineLog's specific context.

---

## Comment 1 — Rename

**What I did:**  
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` and updated the import and call site in `routes/watchlist/watchlist.py`. Also updated the docstring to reflect the correct argument type (`film_id (str): UUID of the film`).

**How I verified:**  
Searched the codebase for all references to `save_to_watchlist` — only two existed (the definition in the service and the import/call in the route). Ran the full test suite after the rename; all 4 existing tests passed.

---

## Comment 2 — Deduplication

**What I did:**  
Added an `AlreadyOnWatchlistError` exception class to `watchlist_service.py`, mirroring `AlreadyInCollectionError` in `collection_service.py`. Added a `filter_by` query check inside `add_to_watchlist()` before creating the entry — same pattern as `add_to_collection()`. Also added a `UniqueConstraint` on `(user_id, film_id)` to `WatchlistEntry` in `models.py` as a database-level guard, matching the constraint on `CollectionEntry`.

**How I verified:**  
Wrote `test_add_to_watchlist_duplicate_raises` which confirms that adding the same film twice raises `AlreadyOnWatchlistError` and leaves exactly one entry in the database. Test passes.

---

## Comment 3 — Missing test

**What I did:**  
Created `tests/test_watchlist.py` with the same fixture structure as `test_collection.py` (in-memory SQLite app, `sample_user`, `sample_film` fixtures). Wrote `test_add_to_watchlist_nonexistent_film_raises` as the direct equivalent of `test_add_to_collection_nonexistent_film_raises` — passes a fake UUID as `film_id` and asserts `FilmNotFoundError` is raised. Also included `test_add_to_watchlist_duplicate_raises` as a second test covering the deduplication logic from Comment 2.

**How I verified:**  
Ran `pytest tests/test_watchlist.py -v` — both tests pass. Ran `pytest tests/ -v` to confirm no regressions in collection tests.

---

## Comment 4 — Default visibility

**My position:**  
Keep `public=True` as the default.

**Reasoning:**  
CineLog is described as a *community* film tracking app — the social dimension is part of the product's identity. A watchlist that defaults to public enables the discovery features that give the platform its community value: users can browse each other's queues, find films they hadn't considered, and see what their friends are planning to watch. If watchlists were private by default, new users would get none of that social value until they deliberately changed a setting most users never touch.

The collection feature already establishes this as the expected model — logged films are visible to the community. Watchlists are the natural precursor to the collection, so a consistent visibility model makes the product simpler to understand.

**Tradeoff acknowledged:**  
The real risk of `public=True` is that users may save films without realizing their watchlist is visible — the "I want to watch that" list can feel more personal than a log of what you've already seen. The mitigation is clear UI labeling and an easy toggle, not a different default. Defaulting to private would silently degrade the community experience for every user in order to protect a minority who want privacy — that's the wrong tradeoff for a community-first app. The visibility field exists precisely so users who want privacy can set it; the default should serve the majority use case.

---

## Comment 5 — Sort order

**My position:**  
Change to date-added descending (newest first), as the reviewer suggested.

**Reasoning:**  
The original alphabetical sort was never a deliberate design decision — it was incidental. `get_collection()` sorts by `date_added.desc()`, and the watchlist is the natural companion to the collection. A user adding films to their watchlist is building a queue; the most recently added films are the ones freshest in their mind and most likely what they want to act on next. Alphabetical sort has no relationship to user intent — it just makes the list easier to scan like a directory, which is not how a watchlist is used.

**Engagement with reviewer's point:**  
The reviewer's argument is consistency with the rest of the codebase, and it's correct. There's no user-facing reason to sort a watchlist differently from a collection. I implemented the change: `order_by(WatchlistEntry.date_added.desc())`, which also let me remove the now-unnecessary `.join(Film)` that was only there to support the alphabetical sort.

---

## Comment 6 — Rebase

**What conflicted:**  
The `main` branch merged `refactor: migrate film IDs from integer to UUID` (commit `07ca580`), which changed `Film.id` from `db.Integer` to `db.String(36)` and updated `CollectionEntry.film_id` to match. On the `feature/watchlist` branch, `WatchlistEntry.film_id` was still `db.Column(db.Integer, db.ForeignKey("film.id"), nullable=False)` — a type mismatch with the post-refactor `Film.id`.

**How I resolved it:**  
Ran `git fetch origin && git rebase origin/main`. Resolved the conflict in `models.py` by updating `WatchlistEntry.film_id` to `db.Column(db.String(36), db.ForeignKey("film.id"), nullable=False)`, matching the refactored `Film.id` type. Updated the docstring in `watchlist_service.py` accordingly (`film_id (int)` → `film_id (str): UUID of the film`).

**How I verified no conflict remains:**  
Ran `git log --oneline` to confirm no merge commits. Ran `pytest tests/ -v` — all 6 tests pass after the rebase.

---

## PR Description

### Watchlist Feature — PR Description

**What this feature does:**  
Adds a personal watchlist to CineLog, allowing users to save films they want to watch later. The watchlist is separate from the collection (films already watched). Users can add films to their watchlist and view them via REST endpoints.

**Endpoints:**
- `GET /watchlist/<user_id>` — returns the user's watchlist, sorted newest-first
- `POST /watchlist/<user_id>/add` — adds a film to the watchlist; body: `{ "film_id": "<uuid>" }`

**Design decisions made:**

1. **Default visibility (`public=True`):** Watchlist entries default to public, consistent with CineLog's community-first identity. This enables social discovery out of the box. Users who want a private watchlist can set `public=False` explicitly. See Comment 4 in the PR Response Doc for full reasoning.

2. **Sort order (date-added descending):** `get_watchlist()` returns films sorted newest-first, matching `get_collection()`. This was changed from the original alphabetical sort, which had no design rationale and was inconsistent with the rest of the codebase.

**How to manually test:**

```bash
# Start the app
python app.py

# Add a film first (you'll need a valid film_id from the database)
curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'
# Expected: 201 with the watchlist entry JSON

# Try adding the same film again (deduplication check)
curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'
# Expected: 409 or 500 (AlreadyOnWatchlistError raised)

# View the watchlist
curl http://127.0.0.1:5000/watchlist/<user_id>
# Expected: 200 with list of films, sorted newest-first

# Run the test suite
pytest tests/ -v
# Expected: 6 tests pass
```

---

*Screenshot of `git log --oneline` showing final commit history to be added after interactive rebase in Milestone 4.*
