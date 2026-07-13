# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end -->

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` naming convention used elsewhere (e.g. `add_to_collection()`).
**How I verified:** Used VS Code's Rename Symbol (F2) to update the definition and its call site in `routes/watchlist/watchlist.py`, then did a project-wide search for `save_to_watchlist` to confirm no references remained. Ran `pytest tests/ -v` to confirm the test suite still passes.

## Comment 2 — Deduplication
**What I did:** Added a duplicate check in `add_to_watchlist()` mirroring `add_to_collection()`'s pattern — query for an existing `WatchlistEntry` with the same `user_id`/`film_id` before creating a new one, and raise a new `AlreadyInWatchlistError` if found (consistent with `AlreadyInCollectionError`). Updated the route to catch this and return 409 Conflict.
**How I verified:** Ran `pytest tests/ -v` to confirm existing tests still pass; manually reasoned through the duplicate-add case against the collection service's equivalent behavior.

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` with `test_add_to_watchlist_nonexistent_film_raises`, modeled directly on `test_add_to_collection_nonexistent_film_raises` — same fixture structure (`app`, `sample_user`, `sample_film`), same assertion pattern (`pytest.raises(FilmNotFoundError)`). Used an integer fake ID rather than a UUID string since `WatchlistEntry.film_id` is still pre-refactor at this point in the branch (this gets addressed in Comment 6).
**How I verified:** Ran `pytest tests/test_watchlist.py -v`, then the full suite with `pytest tests/ -v` to confirm nothing else broke.

## Comment 4 — Default visibility
**My position:** I'm keeping the `public=True` default.

**Reasoning:** A watchlist is fundamentally a discovery tool, not a private record. The core value of seeing what other people want to watch is that it gives you a bigger pool of recommendations — I personally get most of my show and movie ideas from what friends are currently interested in, not algorithmic suggestions. If watchlists defaulted to private, that discovery loop breaks: my friends wouldn't see what I'm eyeing, and I wouldn't see theirs, unless everyone remembered to manually flip a visibility toggle — which most users won't bother doing. A default that requires effort to get real value out of the feature effectively kills the feature for the majority of users who won't change the setting either way.

**Tradeoff acknowledged:** The real cost of `public=True` is that a watchlist can reveal a user's aspirational or niche interests before they've "vetted" them by actually watching — someone might not want their whole friend group seeing that they added ten different horror movies in one week. Unlike a *collection* (movies already watched, more like a finished record), a watchlist is more exposing because it shows intent and curiosity in real time. I think that's a reasonable cost given the feature's purpose, but it's the tradeoff I'm accepting, and it's why a per-entry `public` toggle (see stretch feature) is still worth having for users who do want to opt out selectively.

## Comment 5 — Sort order
**My position:** I'm implementing the maintainer's suggestion — sorting by date added (newest first) instead of alphabetical.

**Reasoning:** This matches how I'd actually use the feature myself: I add something to my watchlist in the moment, usually while I'm mid-way through watching something else and think "I want to check that out next." The context that made me add it (a recommendation, a trailer, a friend mentioning it) is freshest right when I added it, and that's usually when I'm most likely to actually follow through and watch it soon. If the list is sorted alphabetically instead, that "just added, still excited about it" item could get buried below a dozen older, less time-sensitive entries, defeating the whole point of a watchlist as a queue of near-term intentions.

**Engagement with reviewer's point:** The maintainer's stated reasoning — that most users want to see what they added recently — lines up with my own use case, so I don't think there's a real tension to resolve here; alphabetical was likely just inherited from the collection service's pattern rather than a deliberate choice for the watchlist's actual use case. I did consider whether alphabetical still has value for users with long watchlists who want to scan for something specific, but a `GET /watchlist/<user_id>` endpoint returning JSON doesn't offer a UI-level "search" affordance today, so that benefit doesn't really apply here yet — if the app ever adds a searchable watchlist UI, alphabetical or a client-side sort toggle could be revisited then.

## Comment 6 — Rebase
**What conflicted:** Ran `git rebase origin/main` to bring in the UUID refactor (`refactor: migrate film IDs from integer to UUID`). The rebase itself completed without git reporting an explicit text conflict in `models.py`, but it resolved by silently keeping main's version of the file — which meant the `WatchlistEntry` model (only present on my branch, since it didn't exist yet on `main`) was dropped entirely. This wasn't caught by git as a conflict because `main` never had `WatchlistEntry` to conflict with in the first place.

**How I resolved it:** Re-added the `WatchlistEntry` class to `models.py`, this time with `film_id` as `db.String(36)` (UUID) instead of the original `db.Integer`, matching the new `Film.id` type. I also found and fixed a related bug this surfaced: `get_watchlist()` calls `entry.film.to_dict()`, which depends on a SQLAlchemy `backref` — but no `watchlist_entries` relationship had been wired up on `Film` to create that backref, so it would have raised an `AttributeError` at runtime. Added `watchlist_entries = db.relationship("WatchlistEntry", backref="film", lazy=True)` to the `Film` model. Also updated `tests/test_watchlist.py`'s fake film ID from an integer to a UUID-shaped string, and corrected the `film_id` type in `add_to_watchlist()`'s docstring.

**How I verified no conflict remains:** Ran `pytest tests/ -v` — all tests pass. Confirmed `WatchlistEntry` is present in `models.py` via search, and confirmed `git merge-base --is-ancestor origin/main HEAD` returns true, meaning my branch is properly rebased on top of the refactor commit with a linear history (verified via `git log --oneline --graph`).

## PR Description

**What this feature does:** Adds a watchlist feature to CineLog, letting users save films they want to watch later, view their watchlist, and avoid duplicate entries. Includes a new `WatchlistEntry` model, `add_to_watchlist()`/`get_watchlist()` service functions, and two REST endpoints: `GET /watchlist/<user_id>` and `POST /watchlist/<user_id>/add`.

**Design decisions made:**
- **Default visibility:** Watchlists default to `public=True`. A public watchlist supports discovery — seeing what friends want to watch is a primary way users find new films/shows to add to their own list. See Comment 4 for the full reasoning and tradeoff.
- **Sort order:** Watchlists are sorted by date added (newest first) rather than alphabetically, since users are most likely to act on something they just added while the context (a recommendation, a trailer) is still fresh. See Comment 5 for full reasoning.

**How to manually test:**
1. Start the app: `python app.py`
2. Add a film to a user's watchlist:

## AI Usage
I used Claude throughout this project for orientation (understanding `add_to_collection()`'s pattern before writing the watchlist equivalents) and for git/rebase troubleshooting (the interactive rebase hit several real conflicts and OneDrive-related file-lock issues that needed step-by-step resolution).

For Comments 4 and 5 (the design decisions), I used Claude as a sounding board rather than an author: I gave my own gut reasoning first — for Comment 4, that I personally rely on friends' watchlists for recommendations, which argues for `public=True`; for Comment 5, that I add things to my watchlist in the moment and want to see recent additions first, matching the maintainer's preference. Claude helped me organize and word those points into full written responses, but the underlying reasoning and position in both cases were mine, not generated by the AI.