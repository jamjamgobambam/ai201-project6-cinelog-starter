# PR Response Doc — CineLog Watchlist Feature

Thanks for the review, @dev-lead. Below is my response to each of the six
comments — what I changed and why, the two design calls (Comments 4 and 5),
and how I rebased onto the updated `main`. I addressed the comments in the
order 1 → 2 → 3, then wrote up 4 and 5, and did the rebase (6) last so it
happened on top of stable code.

## AI Usage

I used AI for orientation (summarizing `models.py` and
`collection_service.py` to learn the existing patterns, which I verified
against the code), to check my commit messages against conventional-commit
format, and as a devil's advocate on Comments 4 and 5 after I'd written my own
positions. The design decisions and reasoning are my own; I didn't use AI to
write the dedup logic, the tests, or the arguments.

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in
`services/watchlist_service.py` to match the project's `verb_to_noun` naming
convention (`add_to_collection`, `remove_from_collection`). I updated the one
call site in `routes/watchlist/watchlist.py` — both the import and the call
inside `add_film()`.

**How I verified:** Ran a project-wide search for `save_to_watchlist` and
confirmed zero remaining references after the change (the only three were the
definition, the import, and the call). Full suite stayed green.

## Comment 2 — Deduplication

**What I did:** `add_to_watchlist()` was blindly creating a new
`WatchlistEntry` every call, so the same film could be added to a watchlist
twice. I followed the exact pattern `add_to_collection()` uses:

1. Added an `AlreadyInWatchlistError` exception (mirrors
   `AlreadyInCollectionError`).
2. Before inserting, I query for an existing `(user_id, film_id)` entry with
   `WatchlistEntry.query.filter_by(...).first()` and raise
   `AlreadyInWatchlistError` if one exists.
3. Added a matching DB-level `UniqueConstraint("user_id", "film_id")` to the
   `WatchlistEntry` model, the same belt-and-suspenders `CollectionEntry`
   already has, so a duplicate can't slip in even if the service check is
   bypassed.
4. Wired the route to catch it and return `409 Conflict`, matching how the
   collection route surfaces `AlreadyInCollectionError`. (The watchlist route
   wasn't catching service errors at all before, so I also added the `404` for
   `FilmNotFoundError`.)

**How I verified:** Added `test_add_to_watchlist_duplicate_raises` (see
Comment 3), which adds the same film twice, asserts `AlreadyInWatchlistError`,
and confirms only one row exists.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py`. I read
`tests/test_collection.py` first and reused the same fixture structure
(`app` with an in-memory DB, `sample_user`, `sample_film`). The specific test
you asked for is `test_add_to_watchlist_nonexistent_film_raises`, the direct
equivalent of `test_add_to_collection_nonexistent_film_raises` — it calls
`add_to_watchlist` with a film_id that isn't in the DB and asserts
`FilmNotFoundError` (not a raw integrity error). I also added
`test_add_to_watchlist_creates_entry` and the dedup test above so the two
suites stay symmetrical.

**How I verified:** `pytest tests/test_watchlist.py -v` → 3 passed, and the
full `pytest tests/ -v` → 7 passed.

## Comment 4 — Default visibility (`public=True`)

**My position:** Keep `public=True` as the default.

**Reasoning:** CineLog is a *community* film-tracking app, and the whole point
of a watchlist here — versus a private notes app — is that other people can
see what you're planning to watch. Recommendations, "oh you've got that on
your list too," friends nudging you to finally watch something: none of that
works if watchlists are private by default. The reality with defaults is that
the large majority of users never open a settings screen, so whatever we
default to is effectively what the product *is* for most people. Defaulting to
private would quietly turn off the social layer for almost everyone and leave
the "community" features looking empty. `get_watchlist()` already returns the
`public` flag on every entry, so the data model is clearly built with sharing
in mind. So I'm optimizing for **discovery and the social loop** that makes a
community app worth using.

**Tradeoff acknowledged:** The cost is privacy. A watchlist can be personal —
someone might be saving films they'd rather not broadcast, and a public
default means a user who never touches settings is exposed without ever
choosing to be. That's a real downside and it's the strongest argument for
flipping the default to private (opt-in to public). The reason I'm still
comfortable defaulting public is that the fix for the privacy case is
per-entry granularity, not a global default flip: expose a `public` parameter
on `add_to_watchlist()` (the visibility-toggle stretch) so a
privacy-conscious user can mark individual films private while everyone else
gets the social experience by default. If we later see users are surprised by
the exposure, flipping the default is a one-line change — but I'd want that
driven by evidence rather than assuming the worst case up front.

## Comment 5 — Sort order

**My position:** I'd like to push back and keep the watchlist sorted
**alphabetically by title** (`Film.title.asc()`), rather than switching it to
`date_added` like the collection.

**Engagement with your point:** Your reasoning — as I read it — is
consistency: `get_collection()` sorts `date_added` descending, so the
watchlist should too, and a just-added film is top-of-mind so it makes sense
at the top. Both of those are fair, and consistency across the app genuinely
matters, so I don't want to wave it away.

Here's where I land differently. The collection and the watchlist look similar
in the schema but they answer different user questions, and I think the sort
should follow the *question*, not the table shape:

- The **collection** is a log of what you've already watched. It's essentially
  a timeline, and the natural query is "what did I watch recently?" —
  `date_added` descending is exactly right there.
- The **watchlist** is a reference list of intentions you come back to. The
  queries I actually have against my own watchlist are "do I already have
  *Dune* on here?" and "let me scan the list and pick something." For
  *look-up* and *scan* behavior, alphabetical wins: you can jump to a title
  instantly, and the ordering is stable so the list doesn't reshuffle every
  time you add something. `date_added` optimizes for "what did I just add,"
  which for a save-for-later list is the thing I care about *least* — I added
  it precisely because I'm *not* watching it right now.

So my worry with "consistency" is that it's consistency of *implementation*
(same `ORDER BY`) at the expense of consistency of *user intent* (two lists
that are used differently getting forced into the same view).

**That said** — I don't think this is a hill worth dying on, and the honest
answer is that "the one true sort" is the wrong framing. Different users will
want different things, and even I'd want date-added right after a big
add-session. The correct long-term fix is to make it configurable: a
`?sort=title|date_added` query param on `GET /watchlist/<user_id>`, defaulting
to `title`. I've deliberately kept that **out of this PR** to avoid scope
creep on a change that's supposed to be about the watchlist basics, but I'm
happy to open a follow-up issue for it. If you feel strongly that it should
match the collection *today*, it's a one-line change to the `order_by` and I'll
make it — I just wanted to make the case for treating them as different views
first.

## Comment 6 — Rebase

**What conflicted:** While this PR was open, `main` merged
`refactor: migrate film IDs from integer to UUID`, which changed `Film.id` and
`CollectionEntry.film_id` from `Integer` to `String(36)`. My branch was built
on the pre-refactor `main`, so when I ran `git rebase origin/main` the replay
hit a content conflict in `models.py`: `main` had no `WatchlistEntry`, and my
branch was adding one whose `film_id` was still an `Integer` foreign key
pointing at what is now a UUID `Film.id`. That's an incompatible foreign key.

**How I resolved it:** I resolved the textual conflict by keeping my
`WatchlistEntry` block alongside `main`'s UUID versions of `Film` and
`CollectionEntry`, then made the actual UUID migration its own dedicated
commit (`fix: update WatchlistEntry film_id to UUID after main branch
refactor`): I changed `WatchlistEntry.film_id` from `db.Column(db.Integer, …)`
to `db.Column(db.String(36), …)` and updated the now-wrong docstrings in the
service (`film_id (int)` → `film_id (str): UUID`) and the route body example
(`<int>` → `"<uuid>"`). I kept it as a separate commit so the history tells
the real story: the feature was built with integer IDs, then migrated to UUID
after the refactor landed.

**How I verified no conflict remains:** `git log --merges origin/main..HEAD`
returns nothing (no merge commits — it's a clean rebase, not a merge), the
branch replays cleanly on top of `origin/main`, and the full suite passes at
the final state (`pytest tests/ -v` → 7 passed) with the watchlist tests now
exercising real UUID film IDs from the `sample_film` fixture.

---

## PR Description

### What this feature does

Adds a **watchlist** to CineLog: films a user wants to watch later, separate
from their collection (films already watched). It ships:

- A `WatchlistEntry` model (`user_id`, `film_id`, `date_added`, `public`) with
  a unique `(user_id, film_id)` constraint so a film can't be double-added.
- `services/watchlist_service.py`:
  - `add_to_watchlist(user_id, film_id)` — validates the film exists
    (`FilmNotFoundError`), rejects duplicates (`AlreadyInWatchlistError`),
    otherwise creates the entry.
  - `get_watchlist(user_id)` — returns the user's films with `date_added` and
    `public` attached, sorted alphabetically by title.
- REST endpoints under `/watchlist`:
  - `GET  /watchlist/<user_id>` — view a watchlist.
  - `POST /watchlist/<user_id>/add` — body `{ "film_id": "<uuid>" }`; returns
    `201`, or `404` if the film doesn't exist, or `409` if it's already on the
    list.
- Tests in `tests/test_watchlist.py` mirroring the collection suite.

### Design decisions made

- **Default visibility:** watchlist entries default to `public=True`,
  optimizing for CineLog's community/discovery experience. Privacy is handled
  per-entry (see the visibility-toggle follow-up) rather than by flipping the
  global default. (Comment 4.)
- **Sort order:** the watchlist sorts alphabetically by title, not by
  date-added, because a save-for-later list is used for look-up and scanning
  rather than as a timeline. A configurable `?sort=` param is proposed as a
  follow-up. (Comment 5.)

### How to test it manually

1. Set up and run the app:
   ```bash
   python -m venv .venv
   source .venv/Scripts/activate      # Windows Git Bash
   pip install -r requirements.txt
   python app.py                      # serves http://127.0.0.1:5000
   ```
2. Seed a user and a film (there's no create endpoint for these — they're
   seeded data), and grab their IDs:
   ```bash
   python - <<'PY'
   from app import create_app, db
   from models import User, Film
   app = create_app()
   with app.app_context():
       u = User(username="ada", email="ada@example.com")
       f = Film(title="Arrival", year=2016, genre="Sci-Fi")
       db.session.add_all([u, f]); db.session.commit()
       print("USER_ID =", u.id)
       print("FILM_ID =", f.id)
   PY
   ```
3. Add the film to the watchlist (expect `201`):
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" -d '{"film_id": "<FILM_ID>"}'
   ```
4. View the watchlist (expect the film, with `date_added` and `public: true`):
   ```bash
   curl http://127.0.0.1:5000/watchlist/<USER_ID>
   ```
5. Add the same film again (expect `409` — deduplication):
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" -d '{"film_id": "<FILM_ID>"}'
   ```
6. Add a film_id that doesn't exist (expect `404`):
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "00000000-0000-0000-0000-000000000000"}'
   ```

Or just run the test suite: `pytest tests/ -v` (7 passing).

## Rewritten commit history

`git log --oneline` on `feature/watchlist` after the interactive rebase — five
conventional commits, one logical change each, no merge commits (the sixth
commit is this doc):

![git log --oneline on feature/watchlist](git-log-screenshot.png)

```
c0195cd fix: update WatchlistEntry film_id to UUID after main branch refactor
1f9446c test: add tests for add_to_watchlist including nonexistent film
0eada79 fix: add deduplication check to prevent duplicate watchlist entries
08ff832 fix: rename save_to_watchlist to add_to_watchlist per naming convention
f15b4d5 feat: add watchlist model, service, and endpoint
```
