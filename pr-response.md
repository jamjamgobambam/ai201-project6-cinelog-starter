# PR Response Doc — CineLog Watchlist Feature

## AI Usage

## Comment 1 — Rename
**What I did:** 
I renamed `save_to_watchlist()` to `add_to_watchlist()` in
`services/watchlist_service.py` and updated every call site in
`routes/watchlist/watchlist.py` to match the project's existing
`verb_to_noun` naming convention.

**How I verified:** 
I performed a project-wide search for `save_to_watchlist` to confirm there
were no remaining references, then ran the full test suite with `pytest tests/ -v`.

## Comment 2 — Deduplication
**What I did:**
I added a duplicate check in `add_to_watchlist()` before creating a new
`WatchlistEntry`. Following the same pattern as `add_to_collection()`, the
function now checks for an existing `(user_id, film_id)` pair and raises
`AlreadyInWatchlistError` if the film is already in the user's watchlist.

**How I verified:**
I compared the implementation with `add_to_collection()` to ensure the same
control flow was followed, then ran the test suite using `python -m pytest tests/ -v` to verify no existing functionality was broken.


## Comment 3 — Missing test
**What I did:**
I created `tests/test_watchlist.py` and added `test_add_to_watchlist_nonexistent_film_raises()`. The test follows the same
fixture and assertion structure as `test_add_to_collection_nonexistent_film_raises()` and verifies that
`add_to_watchlist()` raises `FilmNotFoundError` when the provided `film_id`
does not exist.

**How I verified:**
I ran:

```bash
python -m pytest tests/test_watchlist.py -v

Then I ran:

```bash
python -m pytest tests/ -v
```
to confirm the new test passed and that no existing tests were affected.


## Comment 4 — Default visibility
**My position:**
I agree with keeping `public=True` as the default for watchlist entries.
**Reasoning:**
CineLog is designed as a social platform where users can share movies and
discover new recommendations. Making watchlists public by default encourages
sharing and helps users explore what others are planning to watch.
**Tradeoff acknowledged:**
I recognize that some users may prefer to keep their watchlists private. In a
future version, it would be useful to let users choose their default privacy
setting or change the visibility of individual watchlist entries.
## Comment 5 — Sort order
**My position:**
I agree that sorting watchlists by date added is a better default than sorting alphabetically.
**Reasoning:**
Users typically want to continue watching movies they recently saved or review the newest additions to their watchlist. Ordering by date added better matches this common workflow and preserves the sequence in which users built their watchlist.
**Engagement with reviewer's point:**
I understand the value of alphabetical ordering because it makes it easier to locate a specific title. However, I agree that "date added" is a more natural default for most users. If both use cases become important, a future improvement could allow users to choose between multiple sort options.
## Comment 6 — Rebase
**What conflicted:**
The main branch had been updated with changes to film ID handling, so I rebased my feature branch onto the latest `main` to ensure my implementation was based on the current codebase.
**How I resolved it:**
I rebased my branch onto `origin/main` and verified that my watchlist implementation remained compatible with the updated codebase.
**How I verified no conflict remains:**
I ran the full test suite with:

```bash

python -m pytest tests/ -v
## PR Description