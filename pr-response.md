# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used Claude throughout this project for a few specific things:
- **Codebase orientation** (Milestone 1): before reading the review comments, I had
  Claude help me understand `add_to_collection()` and the test structure in
  `test_collection.py` so I could recognize the existing verb_to_noun naming
  convention and dedup pattern before applying them to the watchlist code.
- **Git/PowerShell troubleshooting**: I ran into several environment issues
  (PATH pointing to the wrong venv, a broken vim editor config for git rebase,
  merge conflicts during the rebase) and used Claude to diagnose and fix each one.
- **Stress-testing Comments 4 and 5**: after drafting my own position on default
  visibility and sort order, I asked what counterarguments a careful reviewer
  might raise. [Fill in: what, if anything, changed as a result — e.g. "This
  confirmed my reasoning held up / made me add the tradeoff acknowledgment for
  the social-discovery cost of a private default."]

AI did not write my Comment 4 or Comment 5 positions — those reflect my own
reasoning about CineLog's specific watchlist-vs-collection distinction.

## Comment 1 — Rename
**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in
`services/watchlist_service.py` to match the project's `verb_to_noun` naming
convention already used by `add_to_collection()`. Updated the one call site in
`routes/watchlist/watchlist.py` (both the import and the function call).

**How I verified:**
Searched the codebase for any remaining references to `save_to_watchlist` using
`Select-String -Path *.py, services\*.py, routes\*.py, routes\watchlist\*.py,
tests\*.py -Pattern "save_to_watchlist"` and confirmed zero matches remained.
Ran `pytest tests/ -v` to confirm nothing broke.

## Comment 2 — Deduplication
**What I did:**
Added a check in `add_to_watchlist()` that queries for an existing
`WatchlistEntry` with the same `user_id` and `film_id` before creating a new
one. If found, it raises a new `AlreadyInWatchlistError` instead of silently
creating a duplicate row. This mirrors the exact pattern used in
`add_to_collection()` (existence check first, dedup check second, then create).

**How I verified:**
Wrote `test_add_to_watchlist_duplicate_raises` in `tests/test_watchlist.py`,
which adds a film to the watchlist, attempts to add it again, and asserts
`AlreadyInWatchlistError` is raised while confirming only one entry exists in
the database afterward. Test passes.

## Comment 3 — Missing test
**What I did:**
Created `tests/test_watchlist.py` and wrote
`test_add_to_watchlist_nonexistent_film_raises`, following the same
fixture and assertion structure as
`test_add_to_collection_nonexistent_film_raises` in `test_collection.py`.
It attempts to add a fake film_id that doesn't exist and asserts
`FilmNotFoundError` is raised.

**How I verified:**
Ran `pytest tests/test_watchlist.py -v`, then the full suite with
`pytest tests/ -v` — all tests pass. After the Comment 6 rebase, I re-ran this
specific test to confirm it correctly exercises the UUID-typed `Film.id` column
(using a fake UUID string as the nonexistent ID) rather than the old integer ID.

## Comment 4 — Default visibility
**My position:**
I changed the default from `public=True` to `public=False`. New watchlist
entries are private unless the user explicitly opts in to sharing.

**Reasoning:**
A watchlist is fundamentally different from a collection. A collection reflects
films a user has already watched and rated — a completed, considered action.
A watchlist reflects films a user is curious about but hasn't committed to —
it can expose interests a user isn't ready to have judged or discussed (genres
they're embarrassed by, films tied to something personal, or just half-formed
intentions they haven't acted on). Defaulting to public assumes users want that
exposed automatically, which isn't a safe assumption to make on their behalf.
Privacy-by-default also follows the general principle that opt-in sharing is
safer than opt-out: it's easier for a user to notice and enable a "share my
watchlist" toggle than to notice, after the fact, that something they didn't
want visible already was.

**Tradeoff acknowledged:**
The cost is reduced social value out of the box — one of the appealing things
about a watchlist feature is the "see what your friends are planning to watch"
dynamic, and that's weaker if most lists start private. Some users may never
discover or bother enabling the sharing toggle, so the social/discovery
feature becomes effectively opt-in rather than the default experience. I think
that's an acceptable cost: the downside of over-sharing (a private list exposed
without the user realizing) is worse than the downside of under-sharing (a
social feature going unused until a user opts in).

## Comment 5 — Sort order
**My position:**
I agree with switching the default sort from alphabetical (`Film.title.asc()`)
to most-recently-added first (`WatchlistEntry.date_added.desc()`).

**Reasoning:**
A watchlist is closer to a queue than a reference list — users are mainly
checking "what did I just add" or "what's next," not looking up a specific
title by name. Sorting by recency also brings the watchlist in line with
`get_collection()`, which already sorts by `date_added.desc()`, so the two
features behave consistently rather than surprising users who expect list
ordering to work the same way across the app.

**Engagement with reviewer's point:**
The reviewer's stated reasoning — "most users want to see what they added
recently" — matches the queue-like mental model above, so I don't see a strong
case for keeping alphabetical here. The one scenario where alphabetical would
win is a very large watchlist where a user is hunting for one specific title,
but that's better solved by adding search/filter later than by changing the
default sort order for everyone.

## Comment 6 — Rebase
**What conflicted:**
Two conflicts came up during the rebase onto `origin/main`:
1. `.gitignore` — both my branch and `main` had independently added a
   `.gitignore` file (add/add conflict). Resolved by keeping `main`'s version
   since it was already the merged, authoritative one.
2. `models.py` — `main` had no knowledge of my `WatchlistEntry` model at all,
   so the conflict was really "add this class, but using the new UUID
   convention." My `WatchlistEntry.film_id` was still typed as `db.Integer`,
   left over from before the refactor, and needed to match `Film.id`'s new type.

**How I resolved it:**
Changed `WatchlistEntry.film_id` from `db.Column(db.Integer, ...)` to
`db.Column(db.String(36), ...)` to match the UUID type now used by `Film.id`
and every other foreign key in the schema (e.g. `CollectionEntry.film_id`).
Kept my `public=False` default and other watchlist logic unchanged — only the
column type needed to change.

**How I verified no conflict remains:**
Ran `git log --oneline` to confirm a fully linear history on top of `main`
with no merge commits. Ran `pytest tests/ -v` — all 7 tests pass, including
`test_add_to_watchlist_nonexistent_film_raises`, which specifically exercises
a fake UUID string as a nonexistent film_id and now correctly raises
`FilmNotFoundError` against the UUID-typed `Film.id` column.

## PR Description
This PR adds a watchlist feature to CineLog, allowing users to save films they
want to watch later, separate from their collection of films already watched.

**What it does:**
- `POST /watchlist/<user_id>/add` — add a film to a user's watchlist
- `GET /watchlist/<user_id>` — view a user's watchlist, sorted by most
  recently added first
- Prevents duplicate entries for the same user/film pair
- Raises clear errors for nonexistent films or duplicate watchlist entries

**Design decisions:**
- **Default visibility (`public=False`)**: watchlist entries default to
  private, since a watchlist can expose more casual/uncommitted interests than
  a completed collection. Users can opt in to sharing explicitly. See
  Comment 4 above for full reasoning.
- **Sort order (`date_added` descending)**: watchlists are sorted by most
  recently added first rather than alphabetically, matching the existing
  `get_collection()` behavior and the queue-like way users interact with a
  watchlist. See Comment 5 above for full reasoning.

**How to manually test:**
1. Start the app: `python app.py`
2. Create a user and a film via the existing endpoints (or seed the database).
3. Add a film to the watchlist:curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add 
-H "Content-Type: application/json" 
-d "{"film_id": "<film_uuid>"}"
4. View the watchlist: curl http://127.0.0.1:5000/watchlist/<user_id>
Confirm the film appears with `"public": false`.
5. Attempt to add the same film again — confirm you get an error rather than
   a duplicate entry.
6. Add a second film and confirm it appears first in the watchlist (most
   recently added first).

   ![screenshot of `git log --oneline` output](image.png)