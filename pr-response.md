# PR Response Doc — CineLog Watchlist Feature

This document responds to `@dev-lead`'s six review comments on the watchlist PR,
records the code changes and reasoning behind each, and includes the PR description and
an AI usage note.

---

## AI Usage

I used an AI assistant in three narrow, verify-everything ways:

- **Orientation.** Before reading the review, I had the AI summarize
  `services/collection_service.py` and `tests/test_collection.py` — specifically "how
  does `add_to_collection` detect a duplicate, and what does it raise?" and "what fixture
  structure does each collection test use?" I then read both files myself to confirm the
  summary. The dedup answer (query `filter_by(user_id, film_id).first()`, raise
  `AlreadyInCollectionError`) matched the code, so I modeled Comment 2 on it directly.
- **Stress-testing the design arguments (Comments 4 & 5).** After drafting my visibility
  and sort-order positions, I asked the AI: "what counterargument would a careful reviewer
  raise, and what tradeoff am I not acknowledging?" For Comment 4 it pushed the
  privacy-by-default angle harder than my draft did, so I strengthened the tradeoff
  paragraph and tied it to the `public` parameter I added as a mitigation. For Comment 5
  it noted the "lookup" use case for alphabetical order, which I now address explicitly
  instead of hand-waving. The positions and wording are my own; the AI only surfaced gaps.
- **Commit-format check.** I pasted my final `git log --oneline` and asked whether every
  message follows Conventional Commits and whether any commit bundled multiple logical
  changes. I then checked the result against `CONTRIBUTING.md` myself.

Where the AI was wrong / I overrode it: an early summary claimed `get_watchlist` used a
`WatchlistEntry.film` relationship — the model has no such relationship, and the original
code would have raised `AttributeError`. I trusted the code over the summary and load the
film explicitly with `db.session.get(Film, entry.film_id)`.

---

## Comment 1 — Rename `save_to_watchlist()` → `add_to_watchlist()`

**What I did:** Renamed the function in `services/watchlist_service.py` and updated its
one call site in `routes/watchlist/watchlist.py` (both the `import` and the invocation in
`add_film`).

**How I found the call sites:** I ran a project-wide search (`grep -rn "save_to_watchlist"
.`) rather than trusting memory. It returned exactly three hits: the definition, the import
in the route, and the call in the route. After renaming, I re-ran the same search and it
returned nothing, confirming no reference was missed. This matters because the route
imports the name explicitly, so a missed site would be an `ImportError` at startup, not a
silent bug.

**How I verified:** `python -c "from app import create_app; create_app(...)"` still imports
cleanly, and the full test suite passes. The new name matches the project's `verb_to_noun`
convention (`add_to_collection`, `remove_from_collection`).

---

## Comment 2 — Deduplication

**What I did:** Added an `AlreadyInWatchlistError` exception and a duplicate check to
`add_to_watchlist()`, and mapped it to HTTP 409 in the endpoint (plus 404 for
`FilmNotFoundError`, which the route wasn't catching before).

**The pattern I followed:** `add_to_collection()` in `services/collection_service.py`. It
checks `CollectionEntry.query.filter_by(user_id=user_id, film_id=film_id).first()` and, if
a row exists, raises `AlreadyInCollectionError` *before* inserting. I mirrored this exactly:
after confirming the film exists, I query for an existing `WatchlistEntry` with the same
`(user_id, film_id)` and raise `AlreadyInWatchlistError` if found, so no second row is
created.

**What the check does / what happens on a duplicate:** on the second add of the same film
for the same user, the query returns the existing entry, the function raises
`AlreadyInWatchlistError`, and no new row is inserted. The endpoint returns `409 Conflict`.

**How I verified:** a script that adds the same `(user, film)` twice — the second call
raises `AlreadyInWatchlistError` and `WatchlistEntry.query...count()` stays at 1. Also
covered by `test_add_to_watchlist_duplicate_raises`.

---

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py` and added
`test_add_to_watchlist_nonexistent_film_raises`, which asserts that adding a `film_id`
that doesn't exist raises `FilmNotFoundError`.

**Which test I modeled it after:** `test_add_to_collection_nonexistent_film_raises` in
`tests/test_collection.py`. I reused the same `app` / `sample_user` fixtures and the same
`with pytest.raises(FilmNotFoundError):` assertion structure, passing a fake UUID
(`"00000000-0000-0000-0000-000000000000"`) that isn't in the database.

**What the test checks:** that a nonexistent film is rejected with a clear domain error
rather than a database integrity error or a silent insert. I also added happy-path,
duplicate, remove, and sort-order tests in the same file (see Stretch section).

**How I verified:** `pytest tests/test_watchlist.py -v` — the nonexistent-film test passes,
and `pytest tests/ -v` shows 10 passed.

---

## Comment 4 — Default visibility (`public=True`)

**My position:** Keep `public=True` as the default.

**Reasoning (CineLog-specific):** CineLog is a *community* film-tracking app — its value
comes from members seeing what each other are into and turning that into recommendations
and conversation. A watchlist is an **aspirational, low-stakes** signal ("films I intend to
watch"), which is exactly the kind of thing that fuels discovery: a friend seeing "you
added *Perfect Days* too" is the app working as designed. It's also meaningfully less
sensitive than the *collection*, which pairs films with **ratings** — an opinion a user
might want to keep private. Because a watchlist reveals intent, not judgment, defaulting it
to public optimizes for the platform's core loop (social discovery) while asking the least
of the majority of users, who add a film and move on without wanting to think about a
visibility switch each time.

**Tradeoff acknowledged:** `public=True` optimizes discovery at the expense of
privacy-by-default. Some users genuinely treat a watchlist as private — guilty-pleasure
films, or researching a surprise for someone who's also on CineLog — and for them a public
default is a small but real leak of intent. The alternative default (`public=False`) would
optimize for consent and privacy-by-default norms, which is a defensible and arguably safer
stance. I'd switch the default if CineLog's own usage data showed watchlists are treated as
private. Absent that, I keep the discovery-first default **and** mitigate the tradeoff:
I added a `public` parameter to the add endpoint (see Stretch) so a privacy-conscious user
can mark a specific entry private at add-time rather than being stuck with the default.

---

## Comment 5 — Sort order

**My position:** I agree with the maintainer — switch the watchlist from alphabetical
(`Film.title`) to **date-added, newest first** (`WatchlistEntry.date_added.desc()`). I
implemented this in `get_watchlist()`.

**Reasoning (what user behavior it optimizes):** A watchlist is a *queue of intent*. The
film a user just added is the one freshest in their mind and the most likely next thing
they'll act on — someone who hears about a film and adds it wants to see it at the top, not
buried under unrelated titles that happen to start with earlier letters. Alphabetical order
optimizes for a case that rarely happens (scanning A→Z) and actively hides the most
recently relevant item as the list grows.

**Engagement with the maintainer's point:** The maintainer wrote "most users want to see
what they added recently," and I think that's right — but I can strengthen it with evidence
from *this codebase* rather than just agreeing. `get_collection()` already sorts by
`date_added.desc()` and ships with a test (`test_get_collection_returns_newest_first`) that
enforces newest-first. The collection and the watchlist are sibling features shown in the
same UI patterns; if the collection is chronological and the watchlist is alphabetical,
that's an inconsistent, surprising experience for the same user looking at two similar
lists. So date-added-descending isn't just a preference — it makes the watchlist consistent
with an ordering the project has already committed to.

**The one case for alphabetical, and why it doesn't change the default:** alphabetical
helps a "lookup" task — "is *Dune* already on my list?" — where the user knows the title and
scans for it. But that task is better served by the deduplication check I added (adding a
film already present returns a clear 409) and by search, than by forcing every user's
default view into A→Z. If a "sort by title" view is wanted later, it belongs as an explicit
user-selectable option, not the default. I implemented date-added-descending as the default
and added `test_get_watchlist_returns_newest_first` to lock it in.

---

## Comment 6 — Rebase onto updated `main`

**What conflicted:** While this PR was open, a refactor merged to `main` that migrated film
IDs from integer to UUID — `Film.id` and `CollectionEntry.film_id` became `db.String(36)`.
That `main` does not contain the watchlist feature. When I rebased `feature/watchlist` onto
the updated `main`, my watchlist code no longer lined up with the new data model: my
`WatchlistEntry.film_id` was still `db.Integer`, referencing a `Film.id` that is now a UUID
string. The mismatch is a foreign-key type conflict — the watchlist referenced integer film
IDs in a schema where every other film reference had become a UUID.

**How I resolved it:** I updated `WatchlistEntry.film_id` from `db.Integer` to
`db.String(36)` so it matches the refactored `Film.id`, and I corrected the
`watchlist_service.py` docstrings that still described `film_id` as a pre-refactor integer
(they now say UUID). No other watchlist code hard-coded integer IDs — the service and route
pass `film_id` straight through — so this was the only substantive change needed. The
resolution is isolated in its own commit (`fix: update watchlist film_id to UUID after main
branch refactor`).

**How I verified no conflict remains:** `grep` for `db.Integer, db.ForeignKey("film.id")`
and for `pre-refactor` across the model and service returns nothing; `pytest tests/` passes
(10 tests), including the nonexistent-film test that uses a UUID; and `git log --oneline`
shows a linear history with **no `Merge branch` commits** — I used `git rebase`, not a
merge, so the branch stays linear.

---

## PR Description

*(Also posted on the GitHub PR.)*

### What this feature does
Adds a **watchlist** to CineLog: a per-user list of films a member wants to watch later,
alongside the existing "collection" (films already watched). Users can add a film to their
watchlist, list their watchlist (most recently added first), and remove a film. Each entry
has a visibility flag so it can be shown to the community or kept private.

Endpoints:
- `POST /watchlist/<user_id>/add` — body `{ "film_id": "<uuid>", "public": <bool?> }`
  (`public` optional, defaults to `true`). Returns `201`; `404` if the film doesn't exist,
  `409` if it's already on the watchlist.
- `GET /watchlist/<user_id>` — returns the watchlist, newest-added first.
- `DELETE /watchlist/<user_id>/remove` — body `{ "film_id": "<uuid>" }`. Returns `200`, or
  `404` if the film isn't on the watchlist.

### Design decisions
- **Default visibility: public (`public=True`).** Watchlists are aspirational, low-stakes
  signals that power CineLog's community discovery, so they're public by default; a `public`
  parameter lets privacy-conscious users opt an entry private at add-time. (Comment 4.)
- **Sort order: date-added, newest first.** Matches how `get_collection()` already orders
  its list and surfaces the film a user most recently cared about. (Comment 5.)

### How to test it manually
1. Start the app: `python app.py` (serves on `http://127.0.0.1:5000`; there's no frontend,
   so browsing the root returns 404 — that's expected).
2. Create a user and a film to work with (no seed script ships, so use `flask shell`):
   ```python
   from app import db
   from models import User, Film
   u = User(username="ada", email="ada@example.com"); db.session.add(u)
   f = Film(title="Dune", year=2021); db.session.add(f); db.session.commit()
   print(u.id, f.id)   # copy these two UUIDs
   ```
3. Add the film to the watchlist (use the IDs from step 2):
   ```bash
   curl -s -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" -d '{"film_id": "<FILM_ID>"}'
   ```
   Expect `201` and the new entry JSON.
4. View the watchlist: `curl -s http://127.0.0.1:5000/watchlist/<USER_ID>` → the film,
   with `date_added` and `public`.
5. Add the same film again → `409` with an "already on this user's watchlist" error
   (deduplication).
6. Add with an unknown film id → `404` `No film found`.
7. Remove it:
   ```bash
   curl -s -X DELETE http://127.0.0.1:5000/watchlist/<USER_ID>/remove \
     -H "Content-Type: application/json" -d '{"film_id": "<FILM_ID>"}'
   ```
   Expect `200`; removing again → `404`.
8. Run the automated tests: `pytest tests/ -v` (10 passing).

---

## Stretch features implemented

- **`remove_from_watchlist(user_id, film_id)`** — follows the `remove_from_collection`
  pattern (deletes the matching `WatchlistEntry` or raises `NotInWatchlistError`), exposed
  as `DELETE /watchlist/<user_id>/remove`. Tested by
  `test_remove_from_watchlist_removes_entry` and `test_remove_from_watchlist_absent_raises`.
- **A second test beyond the review's request** — `test_add_to_watchlist_duplicate_raises`.
  I chose the duplicate edge case because deduplication (Comment 2) is the change most
  likely to regress silently: a future refactor could drop the pre-insert check and the
  happy-path test would still pass while the app quietly created duplicate rows. This test
  asserts both that the second add raises and that the row count stays at 1.
- **Visibility toggle** — a `public` parameter on `add_to_watchlist()` and the add endpoint,
  so callers set visibility explicitly instead of relying on the model default (see
  Comment 4).

---

## Commit history

```
<!-- see git-log.png -->
```

![git log --oneline on feature/watchlist](git-log.png)
