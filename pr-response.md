# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` naming convention (consistent with `add_to_collection()` in the collection service). Updated the one call site in `routes/watchlist/watchlist.py` — both the import on line 8 and the call on line 32 — and updated the function docstring ("Save a film" → "Add a film").
**How I verified:** Ran `pytest tests/test_watchlist.py` to verify the watchlist service is still working as expected.

## Comment 2 — Deduplication
**What I did:** Added deduplication to `add_to_watchlist()` in `services/watchlist_service.py`, following the same pattern as `add_to_collection()`. Defined an `AlreadyInWatchlistError` exception and, before inserting, query for an existing `WatchlistEntry` matching the same `(user_id, film_id)` — if one exists, raise `AlreadyInWatchlistError` instead of silently creating a duplicate. Also documented the new exception in the function docstring.
**How I verified:** Added `tests/test_watchlist.py` and ran `pytest tests/test_watchlist.py` — 3 tests pass, including `test_add_to_watchlist_duplicate_raises`, which asserts the second add raises `AlreadyInWatchlistError` and that exactly one entry remains in the database.

## Comment 3 — Missing test
**What I did:** The missing-film test for the watchlist already exists in `tests/test_watchlist.py` as `test_add_to_watchlist_nonexistent_film_raises`, the equivalent of `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py`. It follows the same structure — the shared `app`/`sample_user` fixtures with an in-memory SQLite DB — and asserts that calling `add_to_watchlist()` with a film_id that doesn't exist raises `FilmNotFoundError` (via `pytest.raises`) rather than a database integrity error.
**How I verified:** Ran `pytest tests/test_watchlist.py::test_add_to_watchlist_nonexistent_film_raises` `pytest tests/test_watchlist.py -v` — all passes.

## Comment 4 — Default visibility
**My position:** I'm keeping `public=True` as the default for a new `WatchlistEntry`, while keeping the field per-entry so any individual item can be made private at add time or later.

**Reasoning:** CineLog is a social film app, not a private note-taking tool. The core loop we want to encourage is discovery: seeing what friends and other users intend to watch, comparing taste, and pulling recommendations off each other's lists. A watchlist is fundamentally a lower-stakes, forward-looking signal ("films I'm curious about") rather than a sensitive record of behavior — unlike, say, a viewing history, which is why the *collection* (films already watched, with ratings) is a reasonable candidate for stricter defaults but the watchlist is not. If watchlists defaulted to private, the vast majority of entries would stay private through inertia — most users never change a default — and the social graph would be starved of exactly the content that makes the product worth opening. Defaulting to public optimizes for the network effect and the shared-discovery behavior that is the whole reason a watchlist lives in a social app instead of a spreadsheet. It also matches the mental model users bring from comparable products (Letterboxd watchlists, Goodreads "want to read"), where a want-to-consume list is expected to be visible by default.

**Tradeoff acknowledged:** The real cost is the principle of least surprise and data minimization. A privacy-conscious user who adds a film without inspecting the visibility flag may not expect that entry to be publicly associated with them, and visibility is hard to walk back once something has been seen, indexed, or screenshotted — you can flip the flag, but you can't un-share. A `public=False` default is the more conservative, more defensible privacy stance and is what I'd choose for anything resembling viewing history or ratings. I'm accepting the surprise risk here specifically because (a) a watchlist is intent, not behavior, so the sensitivity is low, and (b) the field is per-entry, so the escape hatch already exists. To close the gap I'd add two things before this ships widely: a clearly visible visibility toggle on the add-film UI (so the default is a choice the user sees, not one made silently for them), and an account-level "default new watchlist items to private" preference for users who want to opt out of the public default wholesale. That keeps the discovery-friendly default for the median user without trapping the privacy-conscious minority.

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