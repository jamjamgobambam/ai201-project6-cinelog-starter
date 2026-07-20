\# PR Response Doc — CineLog Watchlist Feature



\## AI Usage

<!-- Fill in at the end — how you used AI tools during this project -->



## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` (function definition and docstring), and updated the one call site in `routes/watchlist/watchlist.py` (both the import statement and the function call in `add_film()`), following the project's `verb_to_noun` naming convention already used by `add_to_collection()`.

**How I verified:** Ran `git grep -n "save_to_watchlist"` before making changes to find every reference (3 matches: definition + import + call site, both in `watchlist_service.py` and `watchlist.py`). After editing, reran the same grep and got zero matches, confirming no call sites were missed. Also ran `pytest tests/ -v` to confirm the existing test suite (4 tests in `test_collection.py`) still passed after the change.



## Comment 2 — Deduplication
**What I did:** Added an `AlreadyInWatchlistError` exception to `services/watchlist_service.py`, mirroring `AlreadyInCollectionError` in `collection_service.py`. Inside `add_to_watchlist()`, added a check that queries for an existing `WatchlistEntry` with the same `user_id` and `film_id` before creating a new one — if found, raises `AlreadyInWatchlistError` instead of silently creating a duplicate. Also updated `routes/watchlist/watchlist.py` to catch `FilmNotFoundError` (404) and `AlreadyInWatchlistError` (409) in a try/except block, since the route previously had no error handling at all.

**How I verified:** Modeled the check directly on `add_to_collection()`'s existing dedup logic (`CollectionEntry.query.filter_by(user_id=..., film_id=...).first()`), which already handles this exact case for the collection feature. Wrote `test_add_to_watchlist_duplicate_raises` in `tests/test_watchlist.py`, which adds a film once, then asserts a second identical call raises `AlreadyInWatchlistError`, and confirms only one entry exists in the database afterward. Test passes.


## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` and added `test_add_to_watchlist_nonexistent_film_raises`, modeled directly on `test_add_to_collection_nonexistent_film_raises` in `test_collection.py`. It calls `add_to_watchlist()` with a film_id that doesn't exist and asserts `FilmNotFoundError` is raised.

**How I verified:** Ran `pytest tests/test_watchlist.py -v` and confirmed the test passes, along with two other tests I added in the same file (`test_add_to_watchlist_creates_entry` for the happy path, and `test_add_to_watchlist_duplicate_raises` for Comment 2). Also ran the full suite (`pytest tests/ -v`) to confirm all 7 tests across both test files pass with no regressions.



## Comment 4 — Default visibility
**My position:** Watchlists should default to `public=False` (private).

**Reasoning:** A watchlist is fundamentally different from a collection. A `CollectionEntry` represents a film you've already watched — it's final, it doesn't change. A `WatchlistEntry` represents films you're still deciding about — you add things impulsively, remove them, and your taste shifts before you've actually watched anything. Because a watchlist is unfinished by nature, making it public by default means showing other users a snapshot of your taste that may not represent what you actually care about — an early draft, not a finished statement. Defaulting to private gives users the chance to curate their watchlist before it's visible to the community, rather than broadcasting something still in flux.

**Tradeoff acknowledged:** The obvious cost is community engagement — if watchlists default to private, and defaults tend to stick (most users won't go out of their way to flip a setting), CineLog loses some of the discovery and discussion value the public option was designed for: users bonding over shared "want to watch" picks, or discovering new films through what others are planning to watch. I think this is an acceptable tradeoff because a watchlist that doesn't yet represent someone's real taste isn't good material for community discovery anyway — better to let users opt in once their list actually reflects what they mean to share, than to default to exposing something unfinished.



## Comment 5 — Sort order
**My position:** Watchlists should sort by `date_added` ascending — oldest entries first (FIFO).

**Reasoning:** The order someone adds films to a watchlist reflects something about intent — the films added first were the first ones that came to mind, which suggests they mattered enough to add before anything else. Sorting oldest-first surfaces those longstanding intentions rather than burying them under whatever was added most recently. It also matches a practical use case Dani raised: helping users finally get around to watching something they've been meaning to for a while, rather than letting older entries get lost at the bottom of the list.

**Engagement with reviewer's point:** The maintainer's stated reasoning was "most users want to see what they added recently," which actually argues for newest-first, not just "date-added" in the abstract — Dani's reply focuses on a different angle: helping someone reach the oldest thing they still haven't watched. I agree with the underlying premise that recency matters, but I think oldest-first better serves the watchlist's actual purpose (getting through films you intended to watch, not just admiring what you recently added). A newest-first sort risks making a watchlist feel like a feed to browse rather than a to-do list to work through. That said, I could see offering a toggle between both orders in the future — but if I have to pick one default, oldest-first better supports actually finishing a watchlist rather than just reviewing it.


## Comment 6 — Rebase
**What conflicted:** Ran `git fetch origin` followed by `git rebase origin/main`. Two conflicts occurred: (1) `.gitignore` — both my branch and `main` had independently added one; main's version additionally ignored `.pytest_cache/`. (2) `models.py` — `main` had migrated `Film.id` and all foreign keys from integer to UUID (`db.String(36)`) as part of a merged refactor, but my `WatchlistEntry.film_id` column still used `db.Integer`, since it was written before that refactor landed.

**How I resolved it:** For `.gitignore`, merged both versions into one file with all ignore patterns (`.pytest_cache/` added alongside my existing entries). For `models.py`, kept my `WatchlistEntry` class (which didn't exist on `main`) but changed `film_id = db.Column(db.Integer, ...)` to `film_id = db.Column(db.String(36), db.ForeignKey("film.id"), nullable=False)` to match the UUID type used by `Film.id` and `CollectionEntry.film_id`. After the rebase completed with no further conflicts, I also updated a stale docstring in `services/watchlist_service.py` that still described `film_id` as an integer, and updated the fake film_id in `test_add_to_watchlist_nonexistent_film_raises` from an integer placeholder to a UUID-formatted string, matching the style already used in `test_collection.py`.

**How I verified no conflict remains:** After `git rebase --continue` completed, ran `git log --oneline -15` to confirm a fully linear history with no merge commits on my branch (the one merge commit visible, `bbe206c`, is from upstream `main`'s own history, not something I introduced). Ran the full test suite (`pytest tests/ -v`) after the rebase and again after the docstring/test cleanup — all 7 tests passed both times, confirming the UUID migration didn't break existing behavior.



\## PR Description

<!-- Written at the end — feature overview, design decisions, manual testing steps -->

