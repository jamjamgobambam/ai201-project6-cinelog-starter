# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used AI (Claude Code) at several points, all in ways the project brief allows — orientation,
implementation help under my direction, hygiene checks, and stress-testing my design arguments.
The two design decisions (Comments 4 and 5) were mine; AI was used to pressure-test them, not to
make them.

- **Codebase orientation.** Before writing anything, I had AI summarize how `add_to_collection()`
  handles deduplication and how `tests/test_collection.py` is structured, so my watchlist code
  would follow the same patterns instead of inventing new ones.
- **Implementation.** I used AI to apply the mechanical changes (the rename and its call sites,
  the dedup guard, the test file, the UUID migration), running `pytest` after each to confirm
  nothing broke.
- **Comment 4 stress-test.** After I decided on private-by-default, I asked AI what counterargument
  a careful reviewer would raise. It surfaced the Letterboxd comparison (watchlists are public
  there and it's fine) and a consistency jab (the collection stores ratings but isn't private).
  That's why my final Comment 4 explicitly acknowledges the community/discovery tradeoff rather
  than pretending private-by-default is free — the counterargument made me state the cost.
- **Comment 5.** I made the date-added call myself on the grounds of consistency with
  `get_collection()`; AI helped me phrase the engagement with the reviewer's "most users want
  recent" point.
- **Commit hygiene.** I gave AI my `git log --oneline` and asked whether the messages were
  conventional and whether any bundled multiple changes. It confirmed all commits were
  conventional and flagged one borderline case (the `db.session.get` change spanning two service
  files), which I judged to be a single logical change and kept.

## Comment 1 — Rename `save_to_watchlist` → `add_to_watchlist`
**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`
to follow the project's `verb_to_noun` naming convention (matching `add_to_collection()`).
Updated the two call sites in `routes/watchlist/watchlist.py`: the `import` on line 8 and
the call inside `add_film()`.

**How I verified:**
Ran a project-wide search (`grep -rn save_to_watchlist --include=*.py`) after the change and
confirmed zero remaining references to the old name, and that `add_to_watchlist` appears at the
definition, import, and call site. `pytest tests/ -v` still passes (5 passed).

## Comment 2 — Deduplication
**What I did:**
Added a duplicate guard to `add_to_watchlist()`, mirroring the pattern in `add_to_collection()`:
after confirming the film exists, query for an existing `WatchlistEntry` with the same
`(user_id, film_id)` and raise a new `AlreadyInWatchlistError` if one is found, instead of
silently inserting a second row. I also wired the route to translate that exception into a
`409 Conflict` (the collection route does the same for `AlreadyInCollectionError`), so the API
behaves consistently across features rather than returning a 500.

**How I verified:**
Confirmed the new exception is raised on a second add and that the error class parallels
`AlreadyInCollectionError`. `pytest tests/ -v` passes. (A duplicate-add test is a candidate for
the "second test" stretch feature.)

## Comment 3 — Missing test
**What I did:**
Created `tests/test_watchlist.py` and wrote `test_add_to_watchlist_nonexistent_film_raises`,
the direct equivalent of `test_add_to_collection_nonexistent_film_raises`. Reused the same
`app` / `sample_user` / `sample_film` fixture structure from `tests/test_collection.py` so the
watchlist tests match the codebase's existing style.

**How I verified:**
`pytest tests/test_watchlist.py -v` → 1 passed; full suite `pytest tests/ -v` → 5 passed.

## Comment 4 — Default visibility
**My position:**
I changed the default from `public=True` to `public=False` — watchlist entries are now private
by default. I agree with @jamjamgobambam that the original default was inherited rather than
chosen, and once I looked at it deliberately I don't think public is the right default.

**Reasoning:**
A watchlist is a list of films someone *wants* to watch, and not everyone wants that broadcast —
people have films on there they'd rather not announce (guilty pleasures, something tied to a
personal reason). Making it public by default means a user's intent is exposed before they've
made any decision to share it, and an opt-out default puts the burden on the user to *discover*
they were public and turn it off. I'd rather the safe choice be automatic and sharing be a
deliberate action. Concretely I'm optimizing for a new user being able to add films without
worrying that they've accidentally made something visible to the whole community.

**Tradeoff acknowledged:**
The real cost is to CineLog's community/discovery side. CineLog is a *community* film tracker,
and public watchlists are exactly the kind of signal that powers discovery — seeing what films
people are excited about. A private default means most watchlists start invisible, so that
social value only materializes for users who actively opt in, and adoption of sharing will be
lower than if it were on by default. I think that's an acceptable price for not exposing
people's viewing intentions without consent — and it pairs naturally with the visibility-toggle
idea (a `public` parameter on the add endpoint) so users can opt a specific entry into sharing
when they *do* want the community to see it.

## Comment 5 — Sort order
**My position:**
I adopted the maintainer's preference: watchlists now sort by date added, newest first. I changed
`get_watchlist()` from `.order_by(Film.title.asc())` to
`.order_by(WatchlistEntry.date_added.desc())`.

**Reasoning:**
Two things pushed me toward date-added rather than defending alphabetical. First, `get_collection()`
already sorts newest-first (`CollectionEntry.date_added.desc()`), so keeping the watchlist
alphabetical would mean the two most similar features in the app behave differently for no real
reason — that inconsistency is a papercut every time a user moves between their collection and
their watchlist. Second, a watchlist is a queue of intent: the thing you added last is usually the
thing you're still thinking about, so surfacing recent additions matches how the list actually gets
used. Alphabetical order optimizes for looking up one known title, but you rarely need to *scan* a
watchlist that way — that's more of a collection/library behavior.

**Engagement with reviewer's point:**
@jamjamgobambam argued "most users want to see what they added recently," and I think that's right
for this feature specifically — not as a blanket rule, but because a watchlist is forward-looking
(what's next) rather than a reference archive. If the list grows very long and finding a specific
title becomes painful, the right fix isn't alphabetical-by-default — it's an optional `sort`
parameter on the endpoint, which I noted as possible follow-up rather than building now to keep the
change scoped.

## Comment 6 — Rebase
**What conflicted:**
A refactor had merged to `main` (`refactor: migrate film IDs from integer to UUID`) that changed
`Film.id` and `CollectionEntry.film_id` from `Integer` to `String(36)` UUIDs. My branch predated
that and still modeled everything with integer IDs — including the new `WatchlistEntry.film_id`,
which I had added as `db.Integer`. When I ran `git rebase origin/main`, the conflict surfaced in
`models.py`: `main`'s UUID definitions vs. my integer-era definitions, in the region around the
`WatchlistEntry` model.

**How I resolved it:**
I rebased `feature/watchlist` onto `origin/main` (no merge). In `models.py` I took `main`'s UUID
definitions for `Film` and `CollectionEntry`, kept my `WatchlistEntry` model, and finished the
rebase. Then, in a dedicated follow-up commit
(`fix: migrate WatchlistEntry film_id to UUID after main branch refactor`), I changed
`WatchlistEntry.film_id` from `db.Integer` to `db.String(36)` so it matches the now-UUID `film.id`
foreign key, and updated the `int`-era docstrings in `services/watchlist_service.py` and
`routes/watchlist/watchlist.py` to say UUID. While verifying the endpoint I also found and fixed a
pre-existing crash unrelated to the type change: `WatchlistEntry` had no `film` relationship, so
`get_watchlist()` raised `AttributeError` on `entry.film`. I added
`Film.watchlist_entries = db.relationship("WatchlistEntry", backref="film", ...)`, mirroring the
existing `collection_entries` relationship, in its own commit.

**How I verified no conflict remains:**
`git log --oneline origin/main..HEAD` shows a linear history with no merge commits. `pytest tests/`
passes (5 tests). I ran a live in-memory check that adds three films and calls `get_watchlist()`:
it returns them newest-first, every `public` flag is `False`, and the `film_id` values are 36-char
UUID strings — confirming the migration works end to end and no integer IDs remain in the watchlist
path.

## Commit History
`git log --oneline` on `feature/watchlist` after the rebase and history rewrite — 10 conventional
commits on top of `origin/main`, no merge commits:

![git log --oneline showing the rewritten conventional commit history](results.png)

## PR Description
### What this feature does
Adds a **watchlist** to CineLog so a user can save films they want to watch later (distinct from
the existing collection, which is films they've already watched). It introduces:

- A `WatchlistEntry` model (`user_id`, `film_id`, `date_added`, `public`).
- `add_to_watchlist(user_id, film_id)` and `get_watchlist(user_id)` in
  `services/watchlist_service.py`, following the same naming and error-handling patterns as the
  collection service (including an `AlreadyInWatchlistError` for duplicates).
- Two REST endpoints:
  - `POST /watchlist/<user_id>/add` — body `{ "film_id": "<uuid>" }`; returns `201` with the new
    entry, `404` if the film doesn't exist, `409` if it's already on the watchlist.
  - `GET /watchlist/<user_id>` — returns the user's watchlist as film dicts, newest-added first.

### Design decisions
1. **Default visibility: private (`public=False`).** New watchlist entries are private by default.
   A "want to watch" list can reveal personal intent, so I opted for privacy-by-default and made
   sharing an explicit, opt-in action. The tradeoff is reduced community discovery, which I judged
   acceptable (full reasoning in Comment 4 above).
2. **Sort order: date added, newest first.** `get_watchlist()` sorts by `date_added` descending,
   matching `get_collection()` and surfacing what the user most recently added. I adopted the
   maintainer's preference over the original alphabetical sort (full reasoning in Comment 5 above).

### How to manually test
The app has no film-creation endpoint and ships no seed data, so first seed one user and one film,
then exercise the endpoints.

1. **Start the app** (from the repo root, with the virtualenv active):
   ```bash
   python app.py        # serves http://127.0.0.1:5000
   ```
2. **Seed a user and a film** (in a second terminal, repo root) and note the printed UUIDs:
   ```bash
   python -c "from app import create_app, db; from models import User, Film; \
   app=create_app(); \
   ctx=app.app_context(); ctx.push(); \
   u=User(username='alice', email='alice@example.com'); \
   f=Film(title='Dune', year=2021, genre='Sci-Fi'); \
   db.session.add_all([u,f]); db.session.commit(); \
   print('USER_ID=', u.id); print('FILM_ID=', f.id)"
   ```
3. **Add the film to the watchlist** (use Git Bash for `curl`; substitute the UUIDs from step 2):
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" -d '{"film_id": "<FILM_ID>"}'
   ```
   Expect `201` and a body with `"public": false` (confirms the private-by-default decision).
4. **View the watchlist:**
   ```bash
   curl http://127.0.0.1:5000/watchlist/<USER_ID>
   ```
   Expect the film with a `date_added` timestamp and `"public": false`.
5. **Duplicate is rejected:** repeat step 3 with the same `film_id` → expect `409 Conflict`
   ("already on this user's watchlist").
6. **Nonexistent film is rejected:**
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" -d '{"film_id": "00000000-0000-0000-0000-000000000000"}'
   ```
   Expect `404 Not Found`.
7. **Sort order:** seed a second film, add it, then re-run step 4 — the most recently added film
   should appear first.

You can also run the automated tests: `pytest tests/ -v` → 5 passed.