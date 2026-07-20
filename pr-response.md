# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used as a pair-programming assistant throughout the review response work. Specifically:
- **Documentation:** Drafted each Comment 1–6 entry in this file as work landed, including the longer design write-ups for default visibility and sort order, plus the final PR description.
- **Process help:** Suggested Conventional Commit messages from `CONTRIBUTING.md`, explained pytest/env and rebase conflict output, and guided interactive rebase (`reword`) for cleaning commit messages.
I reviewed and accepted the edits myself; design positions (especially Comments 4 and 5) reflect my product choices, with the assistant helping articulate tradeoffs and keep the code aligned with collection patterns.

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`, including the docstring. Updated the import and call site in `routes/watchlist/watchlist.py`.
**How I verified:** Project-wide search for `save_to_watchlist` returned no remaining matches. Confirmed the only call sites were the definition, the route import, and the route POST handler .

## Comment 2 — Deduplication
**What I did:** Added `AlreadyInWatchlistError` and a pre-insert lookup in `add_to_watchlist()`, matching `add_to_collection()`: query by `user_id` + `film_id`, raise if an entry already exists. Updated the watchlist route to return 409 on duplicates (and 404 on missing films), same as the collection route.
**How I verified:** Compared the new check and exception handling against `add_to_collection()` / `routes/collection.py`. Confirmed a duplicate add raises `AlreadyInWatchlistError` before a second row is created.

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` with the same `app` / `sample_user` fixtures as `tests/test_collection.py`, and added `test_add_to_watchlist_nonexistent_film_raises` mirroring `test_add_to_collection_nonexistent_film_raises` (assert `FilmNotFoundError` for a nonexistent film id). Used integer `99999` as the fake id because watchlist film ids are still integers on this branch.
**How I verified:**

## Comment 4 — Default visibility
**My position:** Keep `public=True` as the default on `WatchlistEntry`. New watchlist adds should be shareable unless the user explicitly opts out.

**Reasoning:** CineLog is framed as a community film tracking app, not a private diary. The watchlist is the social surface — “here’s what I’m planning to watch” — so the default should optimize for discovery and lightweight sharing with friends. If every entry starts private, users have to flip visibility on one by one before their list is useful to anyone else; most people won’t bother, and the feature quietly becomes invisible. Public-by-default matches that intended behavior: adding a film is also a soft recommendation signal, and privacy remains available when someone wants it. I’m optimizing for the common case of casual communal use, not for users treating the watchlist as a sealed backlog.

**Tradeoff acknowledged:** Defaulting to private (`public=False`) would be the safer privacy posture. Watchlists can reveal taste, upcoming plans, or films someone isn’t ready to associate with publicly, and private-by-default would prevent accidental oversharing. The cost of that choice is friction and lower network effects: shared watchlists become opt-in busywork, and the community product loses the ambient social value the feature is meant to create. I’m accepting that privacy risk in exchange for making sharing the path of least resistance, with the expectation that an explicit private toggle (or bulk privacy control) is how users who need it opt out.

## Comment 5 — Sort order
**My position:** Adopt the maintainer’s preference: sort `get_watchlist()` by `date_added` descending (newest first), matching `get_collection()`. I updated `services/watchlist_service.py` accordingly and dropped the alphabetical `Film.title` ordering.

**Reasoning:** A watchlist is a queue of intent more than a static catalog. When someone opens it, the useful question is usually “what did I save recently?” — the film they just heard about and don’t want to lose — not “where does *Alien* sit relative to *Zodiac*?” Recency also makes the list feel alive after each add: the new entry appears at the top immediately, which is the feedback users expect from a save action. Alphabetical order is great for lookup in a large browsable library, but a personal watchlist is typically short and time-ordered in the user’s head (“I added that last night”). Sorting by `date_added` desc matches that mental model and keeps collection vs. watchlist list semantics consistent across the API.

**Engagement with reviewer’s point:** The reviewer’s consistency argument is the right one. Collection already returns newest-first by `date_added`; having watchlist return A–Z made the two “user’s films” endpoints behave differently for no product reason, which forces clients to special-case sorting and confuses anyone who assumes shared list conventions. I initially kept title sort because a to-watch list can feel like something you scan by name, but that optimizes for search-in-a-sorted-list rather than for “what’s next / what’s new,” and search is better solved with an explicit query/filter later — not by baking A–Z into the default feed. Agreeing with the reviewer: default sort should follow the same recency contract as collection; alphabetical can be a future `?sort=title` option if we need both.

## Comment 6 — Rebase
**What conflicted:** `.gitignore` — add/add conflict during `git rebase origin/main`. Both `main` and this branch had added a `.gitignore`; `main` also included `.pytest_cache/`, while the branch version did not.
**How I resolved it:** Kept a single merged `.gitignore` with the shared ignore rules plus `.pytest_cache/` from `main`, removed conflict markers, then `git add .gitignore` and `git rebase --continue`. The remaining commits replayed cleanly.
**How I verified no conflict remains:** `git status` shows a clean working tree on `feature/watchlist` with the rebase finished. `git ls-files -u` is empty (no unmerged paths), and a search for conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) across project files found none.

## PR Description

### Summary
Adds a watchlist so users can save films they want to watch later, separate from the collection of films they've already logged. Includes `GET /watchlist/<user_id>` and `POST /watchlist/<user_id>/add`, with service-layer validation for missing films and duplicate adds.

### Design decisions
- **Visibility:** `WatchlistEntry.public` defaults to `True` so new saves are shareable in a community app; users who need privacy can opt out later.
- **Sort order:** `get_watchlist()` returns newest-first by `date_added`, matching `get_collection()` so both list endpoints share the same recency contract.
- **Naming / errors:** Service uses `add_to_watchlist()` (verb_to_noun). Duplicates raise `AlreadyInWatchlistError` → HTTP 409; missing films → HTTP 404.

### Manual testing
1. Start the app: `python app.py` (http://localhost:5005).
2. Create or note a user id and a film id (`GET /films/`).
3. `POST /watchlist/<user_id>/add` with `{"film_id": "<uuid>"}` → expect `201` and a watchlist entry (`public: true`).
4. Repeat the same POST → expect `409`.
5. POST with a fake film id → expect `404`.
6. `GET /watchlist/<user_id>` → expect films newest-first; the most recently added title should be first.
7. Run `pytest tests/test_watchlist.py -v`.
