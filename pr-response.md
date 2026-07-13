# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:** 
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`, and updated the import and call site in `routes/watchlist/watchlist.py`, to follow the project's `verb_to_noun` naming convention (matching `add_to_collection()`).
**How I verified:**
I searched the codebase to confirm no references to `save_to_watchlist` remained anywhere (imports, call sites, or tests). I ran the existing test suite (`pytest tests/`) to confirm the rename didn't break anything else. I also exercised the real REST endpoint, `POST /watchlist/<user_id>/add`, through the Flask test client to confirm `add_to_watchlist()` is correctly wired up end to end and returns a 201 with the expected entry.

## Comment 2 — Deduplication
**What I did:**
**How I verified:**

## Comment 3 — Missing test
**What I did:**
**How I verified:**

## Comment 4 — Default visibility
**My position:**
**Reasoning:**
**Tradeoff acknowledged:**

## Comment 5 — Sort order
**My position:**
**Reasoning:**
**Engagement with reviewer's point:**

## Comment 6 — Rebase
**What conflicted:**
**How I resolved it:**
**How I verified no conflict remains:**

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->