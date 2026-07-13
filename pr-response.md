# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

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
**Reasoning:**
**Tradeoff acknowledged:**

---

## Comment 5 — Sort order
**My position:**
**Reasoning:**
**Engagement with reviewer's point:**

---

## Comment 6 — Rebase
**What conflicted:**
**How I resolved it:**
**How I verified no conflict remains:**

---

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->
