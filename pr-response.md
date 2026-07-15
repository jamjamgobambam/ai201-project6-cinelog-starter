# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` (function definition and docstring). Updated the only call site in `routes/watchlist/watchlist.py` — both the import line and the call inside `add_film()`. Also corrected the `film_id` type in the docstring from `int` to `str` since it was still labelled as the pre-refactor integer type.

**How I verified:** Used a project-wide search for `save_to_watchlist` to confirm zero remaining references after the rename. Ran `pytest tests/ -v` — all 4 existing tests passed.

## Comment 2 — Deduplication
**What I did:** Added an `AlreadyInWatchlistError` exception class to `services/watchlist_service.py`, following the same pattern as `AlreadyInCollectionError` in `collection_service.py`. Inside `add_to_watchlist()`, added a `WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()` check before creating the entry — identical in structure to the check in `add_to_collection()`. If an entry already exists, `AlreadyInWatchlistError` is raised. Updated `routes/watchlist/watchlist.py` to import `AlreadyInWatchlistError` and return HTTP 409 when it is raised, matching the 409 pattern used in `routes/collection.py`.

**How I verified:** Ran `pytest tests/ -v` — all 5 tests passed (4 collection + 1 new watchlist test). The deduplication logic mirrors `add_to_collection()` exactly, which already has a passing duplicate test proving the pattern works.

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` with `test_add_to_watchlist_nonexistent_film_raises`. The test follows the exact same structure as `test_add_to_collection_nonexistent_film_raises` in `test_collection.py`: uses the same `app`, `sample_user`, and `sample_film` fixtures (replicated locally), passes a UUID-shaped fake film id `"00000000-0000-0000-0000-000000000000"`, and asserts that `FilmNotFoundError` is raised via `pytest.raises`.

**How I verified:** Ran `pytest tests/test_watchlist.py -v` — 1 passed. Then ran `pytest tests/ -v` — all 5 passed.

## Comment 4 — Default visibility
**My position:** Keep `public=True` as the default for new `WatchlistEntry` records.

**Reasoning:** CineLog is described as a *community* film tracking app. A watchlist expresses low-sensitivity intent — "I want to watch this film" — not a private opinion like a rating or viewing history. The primary social value of a watchlist is exactly that friends and followers can discover what you plan to watch and make recommendations. Making public the default removes friction for that common case: users get the social feature immediately without having to actively configure it. This aligns with platforms like Letterboxd and Goodreads, where public lists are the norm and privacy is an explicit opt-out.

**Tradeoff acknowledged:** A `public=False` default would protect users who don't notice visibility settings, preventing accidental exposure of their watch intent. Some users may expect a new list to be private until they deliberately share it, and defaulting to public could feel like a surprise. The right mitigation is surfacing the visibility state clearly in the UI (e.g., a visible lock/globe icon), not changing the default — but that's a presentation concern outside this PR's scope. If CineLog's user research ever showed that most new users immediately make their lists private, I'd revisit this default.

## Comment 5 — Sort order
**My position:** Change watchlist sort order from alphabetical (`Film.title.asc()`) to date-added descending (`WatchlistEntry.date_added.desc()`), agreeing with the reviewer.

**Reasoning:** Two reasons push me firmly to `date_added desc`. First, **consistency**: `get_collection()` already sorts by `CollectionEntry.date_added.desc()`. Having the watchlist sort alphabetically while the collection sorts chronologically creates an inconsistent UX — same app, same user, two list features with different mental models. Second, **user intent**: a watchlist is a dynamic queue, not a static catalog. Users add films when inspiration strikes and are most likely to act on their most recent additions. Chronological order matches the natural rhythm of how a watchlist is used: scan the top for what you decided to watch most recently.

**Engagement with reviewer's point:** The reviewer's reasoning — "most users want to see what they added recently" — is correct, and `get_collection()`'s existing sort order proves it's the project's established UX pattern, not just a preference. The alphabetical order in my original implementation wasn't a deliberate design choice; it was a side effect of already having `.join(Film)` in the query and reaching for `Film.title` out of convenience. I have no meaningful argument to defend it. I've updated the implementation to `order_by(WatchlistEntry.date_added.desc())` to match the collection's pattern.

## Comment 6 — Rebase
**What conflicted:** Two things. First, a minor conflict in `.gitignore` — `origin/main` already had a `.gitignore` (merged via a separate PR) that included `.pytest_cache/`, which ours lacked. Second, and more significantly, `models.py` diverged: `origin/main`'s UUID migration changed `Film.id` from `db.Column(db.Integer, ...)` to `db.Column(db.String(36), ...)` and likewise for `CollectionEntry.film_id`. The original `ec90edb` commit on `feature/watchlist` had added `WatchlistEntry` with `film_id = db.Column(db.Integer, ...)` based on the pre-refactor schema. During the rebase, git applied the service and routes cleanly but silently resolved `models.py` by using `origin/main`'s version, which excluded `WatchlistEntry` entirely.

**How I resolved it:** For `.gitignore`: merged both sides — kept `origin/main`'s entries and added `.pytest_cache/` that our commit had. For `models.py`: manually added the `WatchlistEntry` class back with the corrected UUID schema — `film_id = db.Column(db.String(36), db.ForeignKey("film.id"), nullable=False)` — matching every other UUID FK in the file. Also added `watchlist_entries` relationships to `User` and `Film`, and added a `UniqueConstraint("user_id", "film_id", name="unique_user_film_watchlist")` at the DB level, following the same pattern as `CollectionEntry`.

**How I verified no conflict remains:** Ran `git log --oneline --merges` — zero merge commits in `feature/watchlist`. Ran `pytest tests/ -v` — all 5 tests pass, including the watchlist test that imports `WatchlistEntry` directly from `models`, confirming the model is present and the schema is correct.

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->
