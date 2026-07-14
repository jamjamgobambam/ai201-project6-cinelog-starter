# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` convention (`add_to_collection`, `remove_from_collection`, `get_collection`). Updated the one call site in `routes/watchlist/watchlist.py` (both the import and the function call).

**How I verified:** Ran `grep -rn "save_to_watchlist"` across the project (excluding `.venv`) and got zero matches. Confirmed `routes.watchlist.watchlist` and `services.watchlist_service.add_to_watchlist` still import without errors.

## Comment 2 — Deduplication
**What I did:** Added an `AlreadyInWatchlistError` exception and a duplicate check in `add_to_watchlist()`, mirroring `add_to_collection()`'s pattern exactly: query for an existing `WatchlistEntry` by `(user_id, film_id)` before inserting, and raise if one is found. I also updated the `/watchlist/<user_id>/add` route to catch `FilmNotFoundError` (404) and `AlreadyInWatchlistError` (409), since `add_to_watchlist()` could already raise `FilmNotFoundError` but the route wasn't catching either exception — following the full pattern used in `routes/collection.py`, not just the service-layer check.
**How I verified:** Ran a manual script against an in-memory SQLite app: added a film to a watchlist (succeeded), then attempted to add the same film again and confirmed `AlreadyInWatchlistError` was raised instead of creating a duplicate row.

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
