# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the `verb_to_noun` convention already used by `add_to_collection()` / `remove_from_collection()`. To find every call site, I ran a project-wide search (`grep -rn "save_to_watchlist" --include="*.py" .`) rather than relying on memory of where it was used. That turned up one file, `routes/watchlist/watchlist.py`, with two references: the import statement and the call inside `add_film()`. Updated both.
**How I verified:** Re-ran the same grep after editing — zero remaining matches for `save_to_watchlist` anywhere in the project. Also ran `python3 -m py_compile` on both changed files to confirm the rename didn't leave a broken import.

## Comment 2 — Deduplication
**What I did:** Added dedup handling to `add_to_watchlist()`, modeled directly on `add_to_collection()` in `services/collection_service.py`: a new `AlreadyInWatchlistError` exception, and a `WatchlistEntry.query.filter_by(user_id=..., film_id=...).first()` check that raises before a duplicate row can be created. Also updated `routes/watchlist/watchlist.py` to catch `AlreadyInWatchlistError` and return `409`, matching how `routes/collection.py` handles `AlreadyInCollectionError`.
**How I verified:** Traced the logic against the equivalent collection test (`test_add_to_collection_duplicate_raises`) to confirm the same call-twice-and-expect-an-exception behavior applies. I was not able to execute `pytest` in my sandboxed environment (no network access to install dependencies), so I verified statically: `py_compile` for syntax correctness, and a manual read-through confirming the query filter matches on both `user_id` and `film_id` the same way the collection version does. **I have not yet added a dedicated duplicate-watchlist test** (e.g., `test_add_to_watchlist_duplicate_raises`) — only the nonexistent-film test exists so far (see Comment 3). Recommend adding that test and running `pytest tests/test_watchlist.py -v` locally before merging, to actually exercise this path rather than relying on static review alone.

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` with `app` and `sample_user` fixtures structured identically to `tests/test_collection.py` (in-memory SQLite, same setup/teardown), then wrote `test_add_to_watchlist_nonexistent_film_raises`.
**Which test I used as a model:** `test_add_to_collection_nonexistent_film_raises` — same `pytest.raises(FilmNotFoundError)` structure and fixture usage. One deliberate deviation: I used an integer `fake_film_id = 999999` instead of a UUID string, since in this branch `Film.id` / `WatchlistEntry.film_id` are still `db.Integer` (pre-refactor), not UUID like `CollectionEntry`.
**How I verified:** `python3 -m py_compile tests/test_watchlist.py` confirmed valid syntax. I could not run `pytest` itself in this sandbox (no package installs available). **Coverage gap:** CONTRIBUTING.md asks for three tests per new service function — happy path, duplicate/conflict, nonexistent ID — but only the nonexistent-ID case has been written. Still need `test_add_to_watchlist_creates_entry` and `test_add_to_watchlist_duplicate_raises` before this comment is fully resolved. Run `pytest tests/ -v` locally to confirm all pass.

## Comment 4 — Default visibility
**My position:** Keep `public = True` as the default on `WatchlistEntry`.
**Reasoning:** CineLog is positioned as a *community* film tracking app — the README leads with that word — and a watchlist is exactly the kind of data that makes a community feature work: it's what turns "I logged a film" into "here's what my friends are planning to watch next," which is the hook for discovery and for getting other users to add films too. If watchlist entries default to private, that entire loop starts empty for every new user and depends on them finding and flipping a visibility setting they don't yet know exists — most users never touch settings they aren't prompted to touch, so a private-by-default watchlist would likely stay private forever in practice, defeating the point of adding `public` as a field at all. Optimizing for "the social feature actually gets used" means the default has to be the state that requires no action.
**Tradeoff acknowledged:** The real cost is that this is an opt-out rather than opt-in privacy model — a user's watchlist is exposed the moment they add a film, before they've necessarily thought about who can see it. That's a legitimate surprise-and-trust risk: someone might not want it visible that they're about to watch something embarrassing, or might simply not realize "watchlist" doubles as "public activity feed" until a friend mentions it. The safer default from a pure privacy standpoint is `public = False`, requiring explicit opt-in — but that trades away most of the feature's value, since opt-in social features see a small fraction of the adoption that opt-out ones do.
**Gap worth flagging:** Right now this tradeoff isn't even user-controllable — `add_to_watchlist(user_id, film_id)` has no `public` parameter, so every entry is created with the model default and there's no endpoint to override it per-entry. Defaulting to `True` is more defensible if we also ship a way to set an item (or the whole watchlist) to private; otherwise "default" and "only" visibility are the same thing, which is a harder position to hold.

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