# PR Response Doc — CineLog Watchlist Feature

## AI Usage

## Comment 1 — Rename
**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`. I also updated the import and function call in `routes/watchlist/watchlist.py`.

**How I verified:**
I used a project-wide search for `save_to_watchlist` and found the service definition plus the route import/call site. After renaming them, I ran `pytest tests/ -v`, and all tests passed. I also searched again to confirm there were no remaining `save_to_watchlist` references.

---

## Comment 2 — Deduplication
**What I did:**
Added deduplication logic to `add_to_watchlist()`. Before creating a new `WatchlistEntry`, the function now checks whether an entry already exists for the same `user_id` and `film_id`. If it already exists, it raises `AlreadyInWatchlistError` instead of creating a duplicate.

**How I verified:**
I modeled the logic after `add_to_collection()` in `services/collection_service.py`, which checks for an existing `CollectionEntry` before adding a new one. I ran `pytest tests/ -v`, and all tests passed.
---

## Comment 3 — Missing Test
**What I did:**

**How I verified:**

---

## Comment 4 — Default Visibility
**My position:**

**Reasoning:**

**Tradeoff acknowledged:**

---

## Comment 5 — Sort Order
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

### Summary

### Design Decisions

### Manual Testing