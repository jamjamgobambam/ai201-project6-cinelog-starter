# PR Response Doc — CineLog Watchlist Feature

## AI Usage


**Where the reasoning was mine:** the positions taken in Comments 4 and 5 —
the private-by-default visibility argument and the date-added sort order
argument — are my own reasoning about CineLog's specific context. I used AI
as a devil's advocate after drafting each position (e.g., it raised the
counterargument that a public watchlist could drive social discovery,
similar to Goodreads' public "want to read" shelves). I considered that
counterargument and explain in Comment 4 below why I'm not swayed by it. I
also made the call on how to scope and split commits during the rebase
(e.g., deciding the relationship-bug fix belonged folded into the sort-order
commit rather than as a separate commit).

**Where AI helped with orientation/hygiene:** understanding `add_to_collection()`'s
pattern before Comments 1–3, exact `git rebase`/`git rebase -i` command
sequences, and verifying no stale integer-related references remained after
the UUID rebase (via targeted `grep` checks).

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in
`services/watchlist_service.py` and updated the one call site in
`routes/watchlist/watchlist.py` (both the import and the function call).

**How I verified:** Ran `grep -rn "save_to_watchlist" --include="*.py" .`
before and after the change to confirm all call sites were found and none
remained afterward. Ran the full test suite (`pytest tests/ -v`) — all 4
existing tests passed unchanged.

## Comment 2 — Deduplication

**What I did:** Added a duplicate check to `add_to_watchlist()` in
`services/watchlist_service.py`, following the same pattern as
`add_to_collection()` in `services/collection_service.py`: check the film
exists (raise `FilmNotFoundError` if not), then check for an existing
`WatchlistEntry` with the same `user_id`/`film_id` (raise a new
`AlreadyOnWatchlistError` if found), before creating the entry. 

**How I verified:** Ran the full test suite after the change — all tests
passed. (I did not write a dedicated test for the duplicate case itself,
since Comment 3 only required the nonexistent-film test; the duplicate path
is exercised indirectly by existing coverage patterns but not directly
unit-tested.)

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py` with
`test_add_to_watchlist_nonexistent_film_raises`, mirroring
`test_add_to_collection_nonexistent_film_raises` from `test_collection.py`:
same fixture structure (`app`, `sample_user`), same assertion style
(`pytest.raises(FilmNotFoundError)`). No shared `conftest.py` exists in this
codebase, so fixtures are duplicated per test file rather than centralized,
matching the existing pattern in `test_collection.py`.

**How I verified:** Ran `pytest tests/test_watchlist.py -v` (passed), then
the full suite `pytest tests/ -v` (5/5 passed at that point).

## Comment 4 — Default visibility

**My position:** Watchlist entries should default to `public=False`
(private), not `public=True` as originally implemented.

**Reasoning:** A watchlist represents future viewing intent, not completed
activity — it's fundamentally different in scope from a `CollectionEntry`,
which only exists once someone has actually watched and logged a film.
People often add movies to a watchlist that they're merely considering, not
committed to, and may not want to broadcast those tentative plans the way
they might want to show off a collection of films they've actually watched
and rated. Ratings and collections are inherently community-facing in a way
a "maybe someday" list isn't.

**Tradeoff acknowledged:** A counterargument worth taking seriously is that
a public watchlist could actually serve CineLog's stated "community" framing
(see README: "A community film tracking app") better than a private one —
apps like Goodreads make "want to read" shelves public by default precisely
because it drives discovery and lets friends see what you're about to dive
into. I don't think this outweighs the intent-vs-activity distinction above,
but I think the right way to balance both is to keep the default private
while still supporting an explicit public opt-in — which is why I'd
recommend implementing the `public` parameter on `add_to_watchlist()`
(stretch feature) so users who do want to signal their queue publicly can
choose to.

## Comment 5 — Sort order

**My position:** Agreeing with the reviewer — `get_watchlist()` should sort
by `date_added` descending (most recent first) rather than alphabetically by
title.

**Reasoning:** When browsing a watchlist, I think the more common use case
is "what did I just add, let me pick up where I left off" rather than
scanning for a specific title. Newly added films are more likely to be top
of mind.

**Engagement with reviewer's point:** The reviewer's stated reasoning was
"most users want to see what they added recently" — I agree with this for a
watchlist specifically, more so than I might for a general list, because a
watchlist is inherently forward-looking and recency-driven in a way a
completed collection isn't. If someone does need to find a specific title,
I'd argue search/filtering is a better mechanism than relying on sort order
to locate it — so alphabetical sort isn't solving that problem well even in
its own right. I'd leave alphabetical available as a secondary option in the
future rather than removing it entirely.

## Comment 6 — Rebase

**What conflicted:** While `feature/watchlist` was open, `main` merged
`refactor: migrate film IDs from integer to UUID`, changing `Film.id` from
`db.Integer` to `db.String(36)` (UUID). My branch's `models.py` still had
`Film.id` as `Integer` and `WatchlistEntry.film_id`/`CollectionEntry.film_id`
referencing it. Running `git rebase origin/main` produced a single content
conflict in `models.py` on the commit that introduced `WatchlistEntry`
(GitHub's PR page had reported "No conflicts with base branch" via its
textual-diff check, but that only reflects that the branches didn't touch
identical lines — it doesn't catch the semantic type mismatch between an
`Integer` and `String(36)` foreign key, which only surfaces as a real
problem once you look at what the code actually does).

**How I resolved it:** Kept the `WatchlistEntry` class from my branch, but
changed `film_id` from `db.Integer` to `db.String(36)` to match `main`'s
UUID scheme. After the initial rebase completed, I found and fixed several
follow-on issues that only became visible once the UUID conflict was
resolved:
- A pre-existing bug where `Film` had no relationship declared for
  `WatchlistEntry` (only for `CollectionEntry`), meaning `entry.film` failed
  in `get_watchlist()`. This wasn't caught earlier because no test exercised
  `get_watchlist()` until the Comment 5 sort-order test was written. Fixed
  by adding `watchlist_entries = db.relationship("WatchlistEntry", backref="film", lazy=True)`
  to `Film`.
- Stale integer-based docstrings and type comments in
  `services/watchlist_service.py` and `routes/watchlist/watchlist.py` (e.g.
  `film_id (int): ... pre-refactor`, `Body: { "film_id": <int> }`), updated
  to reflect UUID strings.
- `tests/test_watchlist.py`'s fake nonexistent-film fixture, previously a
  literal integer (`999999`) with a comment explaining that `Film.id` was
  still an `Integer` pre-refactor — updated to a UUID-format string
  (`"00000000-0000-0000-0000-000000000000"`) with a corrected comment.

**How I verified no conflict remains:** After each fix, ran the full test
suite (`pytest tests/ -v`) — all 6 tests passed. Ran
`grep -rn "integer\|Integer\|<int>\|999999"` across the watchlist files to
confirm no stale integer-related references remained. Confirmed
`git log --oneline --merges origin/main..HEAD` printed nothing (no merge
commits introduced). Confirmed via `git log --oneline` that `main`'s commits
(`07ca580 refactor: migrate film IDs...`, `718a9a8 chore: add .gitignore...`,
`bbe206c Merge pull request #2...`) appear as ancestors of my branch.

## Commit History

Final `git log --oneline` after rebasing onto `main` and rewriting history
with `git rebase -i` into conventional commit format:

![git log screenshot](git-log-screenshot.png)

```
76426d9 fix: update watchlist docstrings and test fixtures to use UUID film_id
449f45b fix: sort watchlist by date added instead of alphabetically
7c6d278 fix: default watchlist entries to private per visibility decision
d20bafd test: add test for nonexistent film_id in add_to_watchlist
4721fa3 fix: add deduplication check to prevent duplicate watchlist entries
9a7722e fix: rename save_to_watchlist to add_to_watchlist per naming convention
c14b50b fix: update film retrieval method to use db.session.get in collection and watchlist services
3ba54dc feat: add watchlist model and endpoint
```

No merge commits, linear history, all commits use conventional prefixes.

## PR Description

CineLog's watchlist feature lets users save films they intend to watch
later, separate from their collection of films they've already watched.
It adds a `WatchlistEntry` model and two endpoints:
`GET /watchlist/<user_id>` (view a user's watchlist, sorted by most
recently added) and `POST /watchlist/<user_id>/add` (add a film to the
watchlist, with duplicate protection).

**Design decisions:**
- **Visibility default:** Watchlist entries default to `public=False`.
  Unlike a collection (completed activity), a watchlist represents
  tentative future intent that users may not want to share by default.
  See Comment 4 for full reasoning and the acknowledged tradeoff.
- **Sort order:** Watchlists are sorted by `date_added` descending
  (most recent first), not alphabetically, since recently added films
  are more likely to be top of mind for the user. See Comment 5.

**Manual testing steps:**
1. `pip install -r requirements.txt`
2. `python app.py` (starts the app at `http://127.0.0.1:5000`)
3. Create a user and a film via the existing endpoints/seed data.
4. `POST /watchlist/<user_id>/add` with body `{"film_id": "<uuid>"}` —
   confirm a 201 response with the new entry, `public: false` by default.
5. Repeat the same POST — confirm it now raises `AlreadyOnWatchlistError`
   rather than creating a duplicate.
6. `GET /watchlist/<user_id>` — confirm the film appears, and add a second
   film to confirm ordering is newest-added-first.
7. Alternatively, run `pytest tests/ -v` to confirm all automated tests
   (including the watchlist-specific ones) pass.