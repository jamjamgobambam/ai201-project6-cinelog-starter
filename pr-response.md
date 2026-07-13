# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` naming convention already used by `add_to_collection()`. Updated the one call site in `routes/watchlist/watchlist.py` — both the import (`from services.watchlist_service import add_to_watchlist, get_watchlist`) and the function call inside `add_film()`.

**How I verified:** Ran a project-wide search for `save_to_watchlist` (not scoped to `.py` files, so it would also catch references in docs/config) and confirmed the only remaining occurrences are in the review-comment/instruction files (`pr-text.md`, `g6.md`, `p6.md`), not in any code. I also checked `tests/` specifically for any reference to `save_to_watchlist`, `add_to_watchlist`, or `watchlist_service` and found none — `tests/test_watchlist.py` doesn't exist yet (that's Comment 3). Ran `pytest tests/ -v` afterward; all 4 existing tests in `test_collection.py` still pass, confirming the rename introduced no regressions.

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