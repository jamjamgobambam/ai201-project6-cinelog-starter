# PR Response — Watchlist Feature

## AI Usage

- **Codebase orientation (Milestone 1):** Used AI to summarize `models.py` and
  `services/collection_service.py` and to walk through what `add_to_collection()`
  does step-by-step, then verified the summaries against the actual code before
  relying on them (e.g., confirmed `Film.id`/`film_id` are `Integer` in this
  branch, not UUID, despite a stale docstring claiming otherwise).
- **Stress-testing Comments 4 and 5:** After drafting my visibility-default and
  sort-order arguments, I gave an independent AI reviewer both drafts and asked:
  "What counterargument would a careful code reviewer raise against this
  position? What tradeoff am I not acknowledging?" I did not ask it to write or
  improve the arguments — only to attack them.
  - For Comment 4, it correctly called out that "`CollectionEntry` has no
    `public` field" is an absence of a control, not evidence of a deliberate
    "public by default" decision — I was using an unverified assumption about
    another feature to justify this one, so I dropped that plank of the
    argument. It also surfaced a reversibility asymmetry I hadn't stated
    explicitly: shipping `public=True` now and tightening later can't undo
    exposure of entries already shown to other users, while the reverse
    (starting private, opening up later) has no equivalent harm. I rewrote the
    response to name this asymmetry directly instead of presenting the choice
    as a symmetric tradeoff.
  - For Comment 5, it pointed out that "matches the maintainer's preference"
    is an appeal to authority, not a design reason, and that my two-option
    framing (alphabetical vs. recency) missed a third option — a watchlist is
    a queue of intent, so manual/priority ordering may address the "long list"
    problem better than either fixed sort. I revised the response to separate
    the actual design reason (consistency with `get_collection`) from the
    authority appeal, and to name the follow-up scope (search/filter/manual
    reorder) explicitly rather than leaving "add it later" unstated.
- **Verifying commit format (Milestone 4):** Before finalizing history, I gave
  an independent AI reviewer the `git log --oneline` output and asked whether
  the messages followed Conventional Commits and whether any bundled multiple
  logical changes. It flagged two real issues, which I then verified myself
  against the diffs before acting: (1) `fix: restore WatchlistEntry model
  after main rebase, migrate to UUID film_id, and wire Film relationship` was
  bundling the model restoration with an unrelated, pre-existing relationship
  bug (see Comment 6 above) — I split it into `fix: restore WatchlistEntry
  model with UUID film_id after main rebase` and a separate `fix: add missing
  Film relationship for WatchlistEntry`; (2) `fix: update watchlist docstrings
  and test fixture for UUID film IDs` mixed a docs-only change with a test
  change — I split it into `docs: update watchlist docstrings for UUID film
  IDs` and `test: update watchlist test fixture to use UUID film ID`. It also
  suggested the rename commit (Comment 1) should be typed `refactor:` rather
  than `fix:` under strict Conventional Commits rules; I kept `fix:` because
  CineLog's own contribution standard for this project scopes commit types to
  `feat:`/`fix:`/`test:`/`docs:` only (no `refactor:`), and the assignment's
  own example acceptable-history explicitly uses `fix: rename
  save_to_watchlist to add_to_watchlist per naming convention` verbatim — so
  I followed the project's stated standard over the stricter external spec.

## Comment 1 — Rename `save_to_watchlist` to `add_to_watchlist`

Renamed the function in `services/watchlist_service.py` and updated its docstring
("Save a film..." → "Add a film...") to match.

To find all call sites, I ran `grep -rn "save_to_watchlist" --include="*.py" .`
across the repo (excluding `.venv`) before making any changes, which surfaced
exactly two references outside the definition itself:
`routes/watchlist/watchlist.py:8` (the import) and
`routes/watchlist/watchlist.py:32` (the call inside `add_film`). I updated both,
then re-ran the same grep after editing to confirm zero remaining references to
the old name anywhere in the codebase (the second pass initially caught a
call site I'd missed on the first edit — the import alone isn't enough,
the call itself has to change too).

Ran `pytest tests/ -v` after the rename; all 4 existing tests still passed,
confirming the rename didn't break the collection tests (which don't touch
this code) or silently leave a dangling reference that Python wouldn't catch
until the route was actually hit.

## Comment 2 — Deduplication

Modeled the fix directly on `add_to_collection()` in `services/collection_service.py`:
before inserting, query for an existing `WatchlistEntry` matching
`(user_id, film_id)`, and if one exists, raise a new `AlreadyInWatchlistError`
instead of silently inserting a duplicate.

I added `AlreadyInWatchlistError` as its own exception class in
`watchlist_service.py`, mirroring how `AlreadyInCollectionError` lives in
`collection_service.py` rather than being shared — the two features have
independent failure semantics even though the check is structurally identical.
I also updated the `/watchlist/<user_id>/add` route to catch this exception and
return `409`, matching the collection route's `except AlreadyInCollectionError`
handling, so a duplicate request gets a clean error response instead of an
unhandled exception turning into a 500.

I verified the logic manually by reasoning through the two call paths (first
call: no existing entry found, insert proceeds; second call with the same
`user_id`/`film_id`: query returns the row from the first call, exception
raised before any insert) and by running the full test suite
(`pytest tests/ -v`) to confirm the change didn't regress the collection
behavior it was copied from. I did not add a dedicated test for this path in
this commit — Comment 3 scoped the test ask specifically to the nonexistent-film
case, so a duplicate-entry test isn't included yet.

One deliberate difference from `CollectionEntry`: I did not add a matching
`db.UniqueConstraint` to the `WatchlistEntry` model. `CollectionEntry` enforces
uniqueness at both the service layer and the DB layer; adding the DB constraint
here would touch the schema/migration surface, which felt out of scope for a
comment specifically about the service function's behavior. Flagging this as a
possible follow-up rather than silently deciding it for good.

## Comment 3 — Missing test for nonexistent film_id

Used `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py`
as the model. New file `tests/test_watchlist.py` copies its `app` and `sample_user`
fixtures verbatim (function-scoped, in-memory SQLite, `app.app_context()` wrapping),
and `test_add_to_watchlist_nonexistent_film_raises` follows the same shape:
call the service function with a `film_id` that doesn't exist, assert
`FilmNotFoundError` is raised via `pytest.raises`.

At the time this test was first written (before the Comment 6 rebase), `Film.id`
was still an `Integer` column on this branch, while `test_collection.py`'s fake
`film_id` was already a UUID-shaped string — a mismatch that happened to work
because SQLite doesn't strictly enforce column types. I originally used a fake
integer (`999999`) here to match the schema as it existed at the time. After
rebasing onto `main` (Comment 6), `Film.id` became a UUID string across the
board, so I updated this fixture to the same UUID-shaped fake ID
`test_collection.py` uses — see the Comment 6 section below for the full
rebase writeup.

Ran `pytest tests/test_watchlist.py -v` (passed in isolation), then
`pytest tests/ -v` (all 5 tests passed) to confirm no regressions in the
collection suite.

## Comment 4 — Default visibility (`public=True`)

Decision: keep `public=True` as the default.

The reasoning I'm optimizing for: a social film-logging app's core value comes
from friends seeing what you're watching and want to watch — that's what
drives recommendations, follows, and "watch this with me" coordination. A
`public` field that defaults to `False` mostly goes unused, since most users
never proactively open a settings screen for a toggle they didn't know
existed — defaulting closed would quietly defeat the purpose of having built
per-entry visibility at all.

I initially also argued this was consistent with the collection feature, since
`CollectionEntry` has no `public` field and is implicitly always visible. On
reflection (and after having a second pass poke at this argument) I'm dropping
that as real support: the *absence* of a privacy control on `CollectionEntry`
isn't evidence anyone made a deliberate "collections are public" decision —
it may just be a feature that hasn't had access control considered yet. I
don't want to lean on an unverified assumption about another feature to
justify this one.

The tradeoff I'm not dismissing, and the one that actually matters here:
watchlists are a more revealing signal than a completed-viewing log — genre
curiosity, mood, or interests a user might not be ready to broadcast — and the
two defaults aren't symmetric risks. If `public=True` ships and CineLog later
decides private-by-default is right, that only protects *new* entries going
forward; watchlist entries already exposed to other users can't be
retroactively un-shown to whoever already saw them. The reverse isn't true —
shipping `public=False` and loosening it later has no equivalent harm. I'm
still choosing `public=True` because the feature is close to useless without
it and this is the standard default for comparable products (Letterboxd,
Goodreads), but I want that asymmetry on record rather than treated as a
simple two-sided tradeoff: this is an engagement-over-consent call, made
explicitly, not a free consistency win.

## Comment 5 — Sort order (date-added vs. alphabetical)

Decision: sort by `date_added` descending (most recent first). Implemented in
`services/watchlist_service.py` by changing `get_watchlist()`'s `order_by`
from `Film.title.asc()` to `WatchlistEntry.date_added.desc()` (and dropping
the now-unnecessary `.join(Film)`, since ordering no longer depends on the
`Film` table).

The substantive reason, separate from "the maintainer prefers it": this
matches a pattern already in the codebase. `get_collection()` in
`collection_service.py` sorts by `CollectionEntry.date_added.desc()` — newest
activity first. A watchlist is functionally the same shape of data as a
collection (a list of films tied to a user with a timestamp), so having one
sorted alphabetically and the other by recency is an inconsistency a user
would have to relearn between the two features, not a deliberate choice
either one is better served by.

Counterargument I considered: alphabetical sort is more useful once a
watchlist gets long — "did I already add Dune?" is a faster lookup
alphabetically than scrolling a recency feed. But on reflection, alphabetical
isn't even the best fix for that problem either — a watchlist is a queue of
intent, not a log of past events, so the ask underneath "I want to find things
in a long list" is closer to search/filter, or even user-controlled manual
ordering (letting someone prioritize what's next), than to any fixed sort key.
I'm not implementing search or manual ordering here since neither was asked
for and both are real scope additions, not sort-order tweaks — but I want to
flag that the actual choice isn't "alphabetical vs. recency," it's "recency
now, with a follow-up ticket for list-management features (search/filter/manual
reorder) once watchlists are long enough for lookup to matter." Punting that
without a tracked follow-up would just be deferral dressed up as a decision, so
I'm naming it here explicitly rather than letting "add it later" stand on its
own.

## Comment 6 — Rebase onto main

Ran `git fetch origin` then `git rebase origin/main`. The rebase completed with
**zero textual conflicts** — all 9 commits replayed cleanly. That was the
misleading part: a clean rebase isn't the same as a correct one.

`main`'s `refactor: migrate film IDs from integer to UUID` commit changed
`Film.id` and `CollectionEntry.film_id` from `Integer` to `String(36)`, and, in
the same commit, deleted the `WatchlistEntry` class from `models.py` entirely
(it wasn't needed on `main` yet, since the watchlist feature only existed on
this branch). Meanwhile, `WatchlistEntry` had been present in `models.py`
since the very first commit on this branch's history (`014ae54`) — none of my
branch's own commits ever modified `models.py` to add it, since it was already
there. That combination meant git's per-file 3-way merge had nothing to
reconcile: no commit on `feature/watchlist` touched `models.py`, so the
rebase simply took `origin/main`'s version of the file as-is — silently
carrying over the deletion of `WatchlistEntry` with no conflict marker
anywhere.

I caught this by not trusting "no conflicts" as "nothing to check": I ran
`pytest tests/ -v` immediately after the rebase completed, which failed
importing `tests/test_watchlist.py` with `ImportError: cannot import name
'WatchlistEntry' from 'models'`. That's the actual signal that the rebase had
broken something the merge algorithm couldn't see.

To resolve it, I:
1. Restored the `WatchlistEntry` class in `models.py`, with `film_id` typed as
   `db.String(36)` (matching the post-refactor `Film.id`) instead of the old
   `db.Integer` — the UUID migration applies to every foreign key pointing at
   `Film.id`, not just `CollectionEntry.film_id`.
2. Updated the now-stale `int`/"pre-refactor" references in
   `services/watchlist_service.py`'s docstring, `routes/watchlist/watchlist.py`'s
   request-body docs, and `tests/test_watchlist.py`'s fake film ID, all of
   which still assumed integer film IDs.
3. Ran the full pytest suite again — 5/5 passing — and then went further than
   the tests to check the actual HTTP layer: I used Flask's test client to
   drive real `POST /watchlist/<user_id>/add` (success, duplicate, nonexistent
   film) and `GET /watchlist/<user_id>` requests end-to-end against an
   in-memory DB, since the existing tests only exercise the service layer
   directly and wouldn't have caught a routing/serialization problem.
4. That end-to-end check surfaced a second, unrelated latent bug: `Film` never
   declared a `db.relationship` back to `WatchlistEntry` (only to
   `CollectionEntry`), so `entry.film` in `get_watchlist()` would raise
   `AttributeError: 'WatchlistEntry' object has no attribute 'film'` the first
   time anyone actually called `GET /watchlist/<user_id>` with data in it. This
   bug predates the rebase (it's been present since the model's original
   commit) and isn't one of the six review comments, but it made the watchlist
   read endpoint completely unusable, so I fixed it rather than shipping a
   rebase I knew was still broken. Added the missing `watchlist_entries =
   db.relationship("WatchlistEntry", backref="film", lazy=True)` line to
   `Film`, as its own commit separate from the model restoration — they're
   different root causes (one is a direct rebase side-effect, the other
   predates it) even though both touch `models.py`.

I confirmed the conflict was fully resolved by: full pytest suite green (5/5),
manual end-to-end verification of all four watchlist HTTP flows (add, duplicate,
nonexistent-film, list) via Flask's test client, a spot-check that the
collection endpoints still work unchanged post-rebase, and `git log --merges
--oneline main..feature/watchlist` returning empty (no merge commits — a true
rebase, not a merge).

## PR Description

**What this PR does**

Adds a watchlist feature so users can save films they want to watch, separate
from their collection of films already watched. Introduces:
- `WatchlistEntry` model (`models.py`) — a film tied to a user, with a
  `date_added` timestamp and a `public` visibility flag.
- Service layer (`services/watchlist_service.py`) — `add_to_watchlist()` and
  `get_watchlist()`, following the same `verb_to_noun` naming and
  exception-based error handling (`FilmNotFoundError`, `AlreadyInWatchlistError`)
  as the existing collection feature.
- REST endpoints (`routes/watchlist/watchlist.py`) — `GET /watchlist/<user_id>`
  and `POST /watchlist/<user_id>/add`.

**Design decisions**

- **Default visibility (`public=True`):** Watchlists default to public. This
  optimizes for the social/discovery use case a film-logging app depends on —
  friends seeing what you want to watch drives recommendations and
  coordination, and a default-off toggle would likely go unused. This is an
  explicit engagement-over-consent tradeoff, not a free win: public-by-default
  exposure can't be retroactively undone for entries already seen by other
  users, unlike the reverse. See Comment 4 above for the full reasoning and
  the counterargument I considered.
- **Sort order (date-added, descending):** `get_watchlist()` returns the most
  recently added films first, matching `get_collection()`'s existing
  convention, rather than sorting alphabetically. See Comment 5 above for the
  full reasoning, including why I don't think alphabetical is actually the
  right fallback for the "long list" problem it's meant to solve.

**How to manually test**

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py   # runs at http://127.0.0.1:5000
```

The app has no seed data or admin endpoint for creating films/users, so create
a user and film directly via a Python shell first:

```python
from app import create_app, db
from models import User, Film

app = create_app()
with app.app_context():
    db.create_all()
    user = User(username="alice", email="alice@example.com")
    film = Film(title="Paddington 2", year=2017, genre="Comedy")
    db.session.add_all([user, film])
    db.session.commit()
    print(user.id, film.id)
```

Then, with the app running, using the printed `user_id`/`film_id`:

```bash
# Add a film to the watchlist
curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_id>"}'
# -> 201, returns the new entry

# Adding the same film again should be rejected
curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_id>"}'
# -> 409 AlreadyInWatchlistError

# Adding a nonexistent film should 404
curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "00000000-0000-0000-0000-000000000000"}'
# -> 404 FilmNotFoundError

# View the watchlist (newest-added first)
curl http://127.0.0.1:5000/watchlist/<user_id>
# -> 200, list of films with date_added and public fields
```

Or skip the manual curl steps and run the automated suite, which covers the
nonexistent-film case directly and (via the collection tests, which follow
the same pattern) the shape of coverage the watchlist tests are modeled on:

```bash
pytest tests/ -v
```
