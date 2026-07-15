# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used AI throughout this project in two main ways. First, as a learning resource — to understand parts of the codebase I wasn't familiar with, like how the Flask app factory pattern ties `app.py`, `models.py`, and the blueprints together, and how the existing collection feature's patterns (error handling, test structure, service layer) were meant to be mirrored for the watchlist feature. Second, I used it to improve my answers after writing them myself: for the design decision comments (visibility default and sort order), I wrote my own position first, then asked AI to challenge it and point out tradeoffs I hadn't considered, and revised my reasoning based on that before finalizing what's in this doc. The positions themselves are mine — AI helped me stress-test and sharpen the reasoning, not decide the answer.

## Comment 1 — Rename
**What I did: Renamed save_to_watchlist() to add_to_watchlist() in services/watchlist_service.py; updated the import in routes/watchlist/watchlist.py**
**How I verified: grep -rn "save_to_watchlist" across the codebase returns no matches; create_app() imports and initializes successfully with both watchlist routes registered.**

## Comment 2 — Deduplication
**What I did: Added an AlreadyInWatchlistError exception and duplicate check to add_to_watchlist() in services/watchlist_service.py, mirroring the pattern in add_to_collection() (collection_service.py) — checks for an existing WatchlistEntry by user_id/film_id before creating a new one.**
**How I verified: Called add_to_watchlist() directly in a Python shell with the same user_id/film_id twice — second call raised AlreadyInWatchlistError as expected. Note: routes/watchlist/watchlist.py doesn't yet catch this exception, so the HTTP layer will currently return a 500 on a duplicate POST rather than a 409 — follow-up needed to match routes/collection.py's error handling.**

## Comment 3 — Missing test
**What I did: Created tests/test_watchlist.py with test_add_to_watchlist_nonexistent_film_raises, mirroring test_add_to_collection_nonexistent_film_raises's fixture and assertion structure. While verifying, found that watchlist_service.py had a duplicate local FilmNotFoundError class shadowing the one imported from collection_service — removed it so both modules share the same exception class.**
**How I verified: pytest tests/test_watchlist.py -v → 1 passed. pytest tests/ -v → all 5 tests passed after removing the duplicate exception class.**

## Comment 4 — Default visibility
**My position: `public` should default to `False`.**
**Reasoning: A watchlist is personal — it's what a user wants to watch, not something they've chosen to show off. Whether to share it should be the user's choice, not something turned on for them by default.**
**Tradeoff acknowledged: This means watchlists stay private unless a user turns sharing on, so a future "see what friends want to watch" feature would start with very little visible data, since most people never change a default. Right now this has no real effect yet either way, since no code actually reads `public` to show one user's watchlist to another.**

## Comment 5 — Sort order
**My position: I'll switch the watchlist to sort by `date_added` (newest first), matching the maintainer's preference.**
**Reasoning: A watchlist is something people keep adding to over time, so the most useful view is usually "what did I just add" rather than A-to-Z. Sorting by date also matches how `get_collection()` already sorts (`date_added.desc()`), so the two features behave the same way instead of each having its own rule a user has to remember.**
**Engagement with reviewer's point: The maintainer didn't give a reason, but the most likely one is exactly that consistency point — there's no obvious reason for `collection` and `watchlist` to sort differently, and picking alphabetical for one and date for the other looks like an accident of two people building each feature separately rather than a deliberate choice. Alphabetical isn't wrong on its own (it's easier to scan for a specific title), but with no stated reason to diverge, matching the existing pattern is the safer default. Changed `services/watchlist_service.py` to `order_by(WatchlistEntry.date_added.desc())`.**

## Comment 6 — Rebase
**What conflicted: Two things. First, `.gitignore` — both branches added the file separately, so git couldn't tell which to keep. Second, and bigger: while my branch was doing watchlist work, `main` did its own refactor changing film IDs from plain numbers to UUIDs, and in the process `WatchlistEntry` got removed from `models.py` entirely (the watchlist feature didn't exist on `main` yet, so it probably looked unused). Git didn't flag this as a normal conflict since it wasn't the same lines being edited — it only showed up as an `ImportError: cannot import name 'WatchlistEntry'` when I ran the tests after the rebase.**
**How I resolved it: Kept both `.gitignore` entries. Added `WatchlistEntry` back to `models.py`, rebuilt to match the new UUID style the other models now use (`user_id`/`film_id` as UUID strings instead of numbers). Also fixed a leftover comment in `watchlist_service.py` that still described `film_id` as an integer — it's a UUID string now, same as the rest of the app.**
**How I verified no conflict remains: `git status` shows a clean working tree. `pytest tests/ -v` — all 5 tests pass. Booted the app directly and confirmed all routes, including both watchlist endpoints, load without errors.**

## Commit History

`git log --oneline origin/main..HEAD` — 7 commits, conventional format, no merge commits:

![git log output](./Screenshot%202026-07-14%20at%2010.22.37%E2%80%AFPM.png)

## PR Description

### Add watchlist feature

This PR adds a watchlist so users can save films they want to watch later, separate from their collection of already-watched films. It adds an endpoint to view a user's watchlist and one to add a film to it.

Two design decisions: entries are private by default, since a watchlist feels personal and sharing should be something a user opts into rather than a default they'd need to turn off. And the list is sorted by most-recently-added rather than alphabetically, matching how the collection feature already sorts and better fitting a list people keep adding to over time.