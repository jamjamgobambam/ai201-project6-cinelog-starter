# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- placeholder, filled in at the end -->

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` naming convention (`add_to_collection`, `remove_from_collection`). Updated the one call site in `routes/watchlist/watchlist.py`.

**How I verified:** Ran a project-wide search for `save_to_watchlist` after the rename to confirm no references were left, then ran the full test suite.

## Comment 2 — Deduplication
**What I did:** Added a duplicate check to `add_to_watchlist()` that queries for an existing `WatchlistEntry` for the same `user_id`/`film_id` before inserting, raising a new `AlreadyOnWatchlistError` if one exists — directly modeled on `add_to_collection()`'s use of `AlreadyInCollectionError` in `services/collection_service.py`. I also updated the `POST /watchlist/<user_id>/add` route to catch `FilmNotFoundError` (404) and `AlreadyOnWatchlistError` (409), matching `routes/collection.py`, since without that the new exception would have surfaced as an unhandled 500.

**How I verified:** Added `test_add_to_watchlist_duplicate_raises` in `tests/test_watchlist.py`, asserting the second call raises and that only one row exists afterward. Full suite passes (11/11).

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py`, using `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py` as the template — same `app`/`sample_user`/`sample_film` fixtures, same fake-UUID pattern, asserting `FilmNotFoundError` is raised.

**How I verified:** `pytest tests/test_watchlist.py -v` — all tests pass, including the requested nonexistent-film case.

## Comment 4 — Default visibility
**My position:** Keep `public=True` as the default, but make it an explicit, overridable parameter rather than an implicit default baked only into the model column.

**Reasoning:** CineLog's own README describes it as "a community film tracking app" — the whole point of a `WatchlistEntry` existing as a separate, visible-by-default concept is that other users can see what films someone plans to watch, which is what makes a "community" feel like one instead of a personal spreadsheet. A `public=False`-by-default watchlist would mean every new user starts invisible, and most users never revisit a setting they didn't know existed — so the realistic outcome of defaulting to private is not "users who wanted privacy get it," it's "the discovery feature nobody opts into." Defaulting to `public=True` optimizes for the platform's core discovery/social loop working out of the box.

**Tradeoff acknowledged:** This does mean a user who adds an embarrassing or spoiler-heavy title (or just doesn't want their taste in film broadcast) is exposed by default until they notice and change it — a real privacy cost, and the opposite default would avoid it entirely. I don't think that cost is small, which is why I didn't just leave the default silently in place: I added an explicit `public` parameter to `add_to_watchlist()` and to the `POST /watchlist/<user_id>/add` body (see the stretch feature below) so a caller who cares about privacy can opt out at the moment of adding, instead of the only path being "add publicly, then discover and use a separate settings/edit flow." That's a meaningfully lower-friction privacy story than a hidden default would have been on its own.

## Comment 5 — Sort order
**My position:** Keep `get_watchlist()` sorted alphabetically by title (the existing behavior), rather than switching to date-added descending.

**Reasoning:** A watchlist and a collection serve different jobs in this app. The collection (`get_collection()`, sorted newest-first) is a *log* — its job is to answer "what did I recently watch," so recency is the right signal. The watchlist's job is different: it's films the user hasn't watched yet and is actively deciding among — its job is "what should I watch next," which means the primary interaction is *browsing/searching a list*, not reviewing a timeline. Once a watchlist grows past a handful of entries (and unlike a collection, entries sit there indefinitely until watched or removed — some for months), "recently added" stops correlating with anything the user cares about, while alphabetical order gives a stable, predictable position for any given title so a user can actually find "did I already add that one?" without scanning the whole list.

**Engagement with reviewer's point:** The reviewer's point — "most users want to see what they added recently" — is true and is exactly right for the collection page. I'd push back on applying it to the watchlist specifically, since a freshly-added watchlist entry doesn't need to be surfaced the way a freshly-logged watched film does: nothing time-sensitive happens to a film sitting in a to-watch list. I don't think this is a closed case, though — if usage data ever showed most watchlists stay short (say, under ~10 films) and get worked through quickly rather than accumulating, the recency argument would get stronger and alphabetical's lookup advantage would matter less. Given we don't have that data yet, I kept the existing default and added `test_get_watchlist_returns_alphabetical_order` in `tests/test_watchlist.py` to lock the decision in as a regression test, so a future change is a deliberate, visible diff rather than an accidental sort regression.

## Comment 6 — Rebase
**What conflicted:** `main` picked up `refactor: migrate film IDs from integer to UUID` while this PR was open, changing `Film.id` and `CollectionEntry.film_id` from `db.Integer` to `db.String(36)`. That refactor's commit history never included the watchlist branch's `WatchlistEntry` model, so when I ran `git fetch origin && git rebase origin/main`, git's 3-way merge on `models.py` didn't stop with conflict markers at all — it auto-resolved by silently *deleting the entire `WatchlistEntry` class*. Git had no way to know the class mattered; from its diff's perspective, "main never has this text" and "the refactor's diff removes this text" looked consistent, so it merged clean. This is the more dangerous kind of conflict: the rebase reports success, but the branch is now broken.

**How I resolved it:** I didn't trust the "successful" rebase — I read `models.py` afterward and noticed `WatchlistEntry` was gone even though `Film.watchlist_entries = db.relationship("WatchlistEntry", ...)` was still referencing it. I restored the `WatchlistEntry` class from the pre-rebase commit (via `git show <old-sha>:models.py`), with `film_id` retyped to `db.String(36)` to match the now-UUID `Film.id`/`CollectionEntry.film_id`. I also cleaned up the stale "integer — pre-refactor" docstring notes left in `models.py` and `services/watchlist_service.py`, and updated the route docstrings' example request bodies from `<int>` to `"<uuid>"`.

**How I verified no conflict remains:** `git status` showed a clean tree with no unresolved markers after the rebase finished, and `git log --oneline main..feature/watchlist` shows only this branch's own commits with no merge commits — but I treated a "clean" rebase as unproven rather than done. I read the rebased `models.py` in full before moving on, which is how I caught the missing `WatchlistEntry` class (its own relationship line, `Film.watchlist_entries`, was still referencing a class that no longer existed). After restoring it, I ran `pytest tests/ -v` and confirmed the full suite passes (11/11), including the watchlist tests that exercise the now-UUID `film_id` end to end.

## PR Description
<!-- placeholder, filled in at the end -->
