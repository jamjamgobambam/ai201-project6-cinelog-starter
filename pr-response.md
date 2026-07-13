# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used Claude throughout this project in the following ways:

**Codebase orientation:** I gave Claude the contents of `models.py`, `collection_service.py`, and `test_collection.py` and asked it to summarize what each file is responsible for and how the existing patterns work. This helped me understand the `verb_to_noun` naming convention and the deduplication pattern in `add_to_collection()` before I implemented the same pattern in `add_to_watchlist()`.

**Understanding the test structure:** I asked Claude to explain what fixtures `test_collection.py` uses and what I would need to replicate to write a test in the same style. This helped me write `test_watchlist.py` faster by confirming the in-memory SQLite fixture pattern before I started.

**Stress-testing design arguments (Comments 4 and 5):** After I wrote my own draft responses for the visibility default and sort order decisions, I asked Claude what counterarguments a careful code reviewer might raise. For Comment 4, it raised the reduced social engagement point — which I already had in mind but hadn't articulated clearly, so I strengthened that section. For Comment 5, the AI largely confirmed my reasoning rather than surfacing gaps. The final arguments are my own, grounded in how I understand the watchlist feature's purpose.

**Conflict resolution guidance:** During the rebase, I used Claude to understand what the UUID refactor on `main` had changed in `models.py` and confirm that the correct fix was updating `WatchlistEntry.film_id` from `db.Integer` to `db.String(36)`.

---

## Comment 1 — Rename
**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` naming convention (consistent with `add_to_collection()`, `remove_from_collection()`, `get_collection()`). Updated the import and the call site in `routes/watchlist/watchlist.py`. Used a project-wide search to confirm no other references to `save_to_watchlist` remained in the codebase.

**How I verified:**
Searched the full project for `save_to_watchlist` — only appeared in `instructions.md` (documentation), not in any code. Ran `pytest tests/ -v` and all 7 tests passed.

---

## Comment 2 — Deduplication
**What I did:**
Added deduplication logic to `add_to_watchlist()` following the exact pattern used in `add_to_collection()`. This involved two changes: (1) defining a new `AlreadyInWatchlistError` exception class in `watchlist_service.py`, and (2) querying for an existing `WatchlistEntry` with the same `user_id`/`film_id` pair before creating a new one — raising `AlreadyInWatchlistError` if one already exists. The check runs after the film existence check, matching `add_to_collection()`'s ordering exactly.

**How I verified:**
Added `test_add_to_watchlist_duplicate_raises` in `tests/test_watchlist.py` which calls `add_to_watchlist()` twice with the same IDs and asserts that `AlreadyInWatchlistError` is raised and only one entry exists in the database. Test passes. Full suite (`pytest tests/ -v`) — 7/7 passed.

---

## Comment 3 — Missing test
**What I did:**
Created `tests/test_watchlist.py` following the fixture and assertion structure of `tests/test_collection.py`. The file defines the same three fixtures (`app`, `sample_user`, `sample_film`) using an in-memory SQLite database. The required test — `test_add_to_watchlist_nonexistent_film_raises` — passes a fake UUID as `film_id` and asserts that `FilmNotFoundError` is raised rather than a database integrity error. I also added `test_add_to_watchlist_duplicate_raises` and `test_add_to_watchlist_creates_entry` to cover the deduplication and happy-path cases per the project's testing standards in `CONTRIBUTING.md`.

**How I verified:**
Ran `pytest tests/test_watchlist.py -v` — all 3 watchlist tests passed. Ran `pytest tests/ -v` — full suite of 7 tests passed.

---

## Comment 4 — Default visibility
**My position:**
Change `public` default from `True` to `False`. Watchlist entries should be private unless the user explicitly chooses to share them.

**Reasoning:**
CineLog is described as a community app, but that doesn't mean every action a user takes should default to being visible. A watchlist is personal — it reflects what someone wants to watch, which may include films they haven't told anyone about yet, or content they'd rather keep to themselves. Making entries private by default respects that. Users who want social discovery can still opt in by setting `public=True` when adding a film. This approach retains both privacy-conscious users and social users: the privacy-conscious user never has to worry about unexpected exposure, and the social user simply sets visibility explicitly. Defaulting to public would do the opposite — it forces privacy-conscious users to remember to opt out every time, and some will forget.

**Tradeoff acknowledged:**
The tradeoff is that social discovery is less automatic. A user who wants to share their watchlist has to take an extra step. This could reduce organic social engagement in the short term. However, the long-term cost of eroding user trust by defaulting to public is higher — users who feel their watchlist was unexpectedly visible are more likely to stop using the feature entirely than users who have to click one extra toggle to share.

---

## Comment 5 — Sort order
**My position:**
Switch the default sort to date-added (newest first), consistent with `get_collection()`. I also propose exposing a `?sort=` query parameter in the future so users can opt into alphabetical if they prefer it.

**Reasoning:**
A watchlist is a to-watch queue, not a catalog. The most relevant film at any given moment is the one you just added — that's what you're thinking about and most likely to watch next. Alphabetical ordering ignores recency entirely: a film added today starting with "Z" would appear at the bottom of a 50-item list, buried behind films added months ago. Date-added (newest first) surfaces the most relevant entries without requiring any scrolling. It also mirrors how `get_collection()` is ordered, which keeps the API behavior consistent and predictable across both features.

**Engagement with reviewer's point:**
The reviewer's preference for date-added is the right default for this use case, and I agree with it. The reason the original implementation used alphabetical was likely because it's a familiar, neutral ordering — but a watchlist is not a library index. Where alphabetical does have value (finding a specific film by name in a long list), that's best served by a dedicated sort option rather than making it the default. I'd propose adding a `?sort=alpha` query parameter to `GET /watchlist/<user_id>` as a follow-up, so users who want alphabetical can get it without it being forced on everyone.

---

## Comment 6 — Rebase
**What conflicted:**
Two conflicts arose during `git rebase origin/main`:
1. `.gitignore` — both `main` and `feature/watchlist` added a `.gitignore` at the same time. `main`'s version included `.pytest_cache/` which ours was missing.
2. `models.py` — `main`'s UUID refactor changed `Film.id` from `Integer` to `String(36)`, and our `WatchlistEntry` model still used `db.Column(db.Integer, db.ForeignKey("film.id"))` for `film_id`.

**How I resolved it:**
1. For `.gitignore`: kept all entries from both sides, adding `.pytest_cache/` from main to our version.
2. For `models.py`: removed the conflict markers and updated `WatchlistEntry.film_id` from `db.Integer` to `db.String(36)` to match the UUID refactor. This ensures `WatchlistEntry` is consistent with how `CollectionEntry` and `Film` now use UUID string IDs throughout.

**How I verified no conflict remains:**
Ran `git log --oneline` — branch history is linear with no merge commits. Ran `pytest tests/ -v` — all 7 tests pass. No conflict markers remain in any file.

---

## Git Log Screenshot

![git log --oneline](git-log.png)

---

## PR Description

### What this PR does

This PR adds a watchlist feature to CineLog. Users can save films they want to watch later via `POST /watchlist/<user_id>/add`, and retrieve their watchlist via `GET /watchlist/<user_id>`. The watchlist is separate from the collection (films already watched) — it is a to-watch queue.

### Design decisions

**Visibility default (`public=False`):** Watchlist entries default to private. Users must explicitly set `public=True` to share an entry. This protects users who don't expect their saved films to be visible, while still supporting social discovery for users who opt in.

**Sort order (date-added, newest first):** The watchlist is sorted by `date_added` descending, matching how `get_collection()` works. This surfaces the most recently added film first, which is most relevant for a to-watch queue. A future `?sort=alpha` query parameter could expose alphabetical ordering for users who prefer it.

### How to manually test

1. Start the app: `python app.py`
2. Add a film to a user's watchlist:
```
POST /watchlist/<user_id>/add
Body: { "film_id": "<film_uuid>" }
```
3. Verify the entry is returned:
```
GET /watchlist/<user_id>
```
4. Try adding the same film again — should return an error (duplicate prevented).
5. Try adding a film with a non-existent `film_id` — should return a 404-style error.
6. Run the full test suite to verify all cases: `pytest tests/ -v`
