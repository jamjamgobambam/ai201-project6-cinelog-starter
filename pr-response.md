# PR Response Doc — CineLog Watchlist Feature

> Response to @dev-lead's review of the watchlist feature
> (`feature/watchlist` → `main`).

## AI Usage

I used AI (Claude Code) in three bounded ways, all verified against the
actual code:

1. **Orientation.** Before reading the review, I had AI summarize
   `models.py`, `services/collection_service.py`, and
   `tests/test_collection.py` so I understood the existing
   `add_to_collection()` deduplication pattern and the fixture layout in
   the test file. I confirmed each summary against the source (e.g. that
   `add_to_collection` raises `AlreadyInCollectionError` *before* the
   insert, rather than relying on the DB constraint alone).

2. **Hygiene.** I asked AI to check my `git log --oneline` output against
   the Conventional Commits spec and to flag any commit that bundled more
   than one logical change.

3. **Stress-testing the design arguments (Comments 4 and 5).** After
   drafting my own positions, I asked AI to act as a devil's advocate:
   "What counterargument would a careful reviewer raise, and what tradeoff
   am I not acknowledging?" What it surfaced and what I changed is noted
   inline in each of those comments below.

AI did **not** make the design decisions in Comments 4 and 5 — the
positions and the CineLog-specific reasoning are mine; AI was only used to
pressure-test them.

---

## Comment 1 — Rename

**What I did:**
Renamed `save_to_watchlist()` → `add_to_watchlist()` in
`services/watchlist_service.py` (function name + docstring), matching the
project's `verb_to_noun` convention already established by
`add_to_collection()` in `services/collection_service.py`. Updated the one
call site in `routes/watchlist/watchlist.py` (both the `import` and the
call inside `add_film`).

**How I verified:**
Ran a project-wide search for `save_to_watchlist` after the change — zero
matches remain (`grep -rn save_to_watchlist .`). The full suite
(`pytest tests/ -v`) stays green, confirming no import broke. Commit:
`fix: rename save_to_watchlist to add_to_watchlist per naming convention`.

---

## Comment 2 — Deduplication

**What I did:**
Followed the exact pattern in `add_to_collection()`. That function does a
pre-insert lookup —
`CollectionEntry.query.filter_by(user_id=..., film_id=...).first()` — and
raises `AlreadyInCollectionError` if a row exists, rather than letting the
insert fail. I mirrored it in `add_to_watchlist()`:

- Added an `AlreadyInWatchlistError` exception class in
  `watchlist_service.py` (collection defines its own
  `AlreadyInCollectionError`, so the watchlist owning its error type keeps
  the modules parallel).
- Added the same `filter_by(...).first()` check; on a hit it raises
  `AlreadyInWatchlistError` before creating the entry.
- Added a defense-in-depth `UniqueConstraint("user_id", "film_id",
  name="unique_user_film_watchlist")` to `WatchlistEntry` in `models.py`,
  matching `CollectionEntry`'s `unique_user_film_collection`. The
  application check gives a clean 409; the DB constraint guarantees
  correctness under a race.
- Wired the error through the route as HTTP **409** (and the pre-existing
  `FilmNotFoundError` as **404**), matching how `routes/collection.py`
  handles `add_to_collection`. The watchlist route previously had no error
  handling and would have returned a 500.

**How I verified:**
Read `add_to_collection()` end to end first (what it returns on the happy
path, what it raises on a duplicate — it raises, it does not return a
sentinel). Added `test_add_to_watchlist_duplicate_raises`, which asserts
`AlreadyInWatchlistError` is raised on the second add *and* that only one
row exists afterward. `pytest tests/ -v` green. Commit: `fix: add
deduplication check to add_to_watchlist`.

*(Related fix, committed separately: `get_watchlist()` reads
`entry.film.to_dict()`, but `WatchlistEntry` had no relationship to `Film`,
so it raised `AttributeError`. I added a `watchlist_entries` relationship
on `Film` with `backref="film"`, mirroring `collection_entries`. Without
this the feature could not return a watchlist at all.)*

---

## Comment 3 — Missing test

**What I did:**
Created `tests/test_watchlist.py`, reusing the fixture structure from
`tests/test_collection.py` (`app` with an in-memory SQLite DB,
`sample_user`, `sample_film`). Using
`test_add_to_collection_nonexistent_film_raises` as my model, I wrote the
equivalent `test_add_to_watchlist_nonexistent_film_raises`, which asserts
that adding a film_id with no matching row raises `FilmNotFoundError`
(not a raw DB integrity error). I also added a happy-path test and a
duplicate-rejection test so the watchlist suite matches the collection
suite's coverage.

**How I verified:**
`pytest tests/test_watchlist.py -v` — all pass; `pytest tests/ -v` — 8
passed. Commit: `test: add watchlist service tests`.

**Stretch — a second, unrequested test:**
`test_add_to_watchlist_same_film_two_users_allowed`. I chose the
**per-user uniqueness** edge case: deduplication is scoped to the
*(user_id, film_id)* pair, not to `film_id` alone. A naive implementation
that deduped on `film_id` would wrongly block the second user from
watchlisting a popular film — and no other test exercises the two-user
path. The test adds the same film for two distinct users, asserts both
succeed, and asserts two rows exist. This matters specifically for CineLog
because it's a *community* app: the common case is many users saving the
same films, so the per-user scoping is load-bearing, not incidental.

---

## Comment 4 — Default visibility (`public=True`)

**My position:**
Keep `public=True` as the default, on the explicit condition that we ship a
user-facing visibility control as the immediate follow-up. A public default
with no way to opt out would be indefensible; a public default paired with
an obvious toggle is the right call for this product.

**Reasoning (CineLog-specific):**
- CineLog is a **community** film-tracking app. Its reason to exist over a
  private notes app is social discovery — browsing what other people plan
  to watch, surfacing what's trending, feeding the community signal. If
  watchlists defaulted to private, the community surface would be empty on
  day one and stay empty: opt-in visibility rates are historically low, so
  most entries would never become public. Public-by-default is what makes
  the "community" in the product real rather than aspirational.
- A watchlist entry is a **lower-sensitivity signal than a collection
  entry.** A `CollectionEntry` records what you actually watched *and*
  carries a 1–5 `rating` — a stated opinion. A `WatchlistEntry` only says
  "I might watch this." Defaulting the softer signal to public is a smaller
  ask than defaulting ratings would be, and notably the collection model
  has no `public` column at all — visibility is a concept the schema only
  introduces for the watchlist, which tells me the feature was conceived as
  the social/shareable one.
- Precedent: Letterboxd — the closest analog and where many CineLog users'
  mental models come from — makes watchlists public by default. Matching
  that expectation reduces surprise for incoming users.

**Tradeoff acknowledged:**
Public-by-default means a user can expose their viewing *intentions*
without a deliberate choice — the classic "privacy surprise," and
intentions can be more revealing than history. So this position is only
defensible if two things are true: (1) the `public` flag is
user-controllable (a visibility parameter on add, plus an edit path), and
(2) the default is shown at add time in the UI, not buried. I'd treat that
control as a launch requirement for the feature, not a nice-to-have. If we
could not ship it, I would flip the default to `public=False`, because a
public default with no escape hatch trades user trust for engagement — a
bad trade for a community product that depends on trust.

> **Devil's-advocate pass (AI):** the counterargument raised was that
> privacy-by-default is the safer engineering default and that "we'll add
> the toggle later" is how privacy-surprise incidents happen. That's fair,
> and it's why I moved the toggle from "recommended follow-up" to an
> explicit *condition* on keeping the default — the position is not "public
> and forget," it's "public *and* controllable."

---

## Comment 5 — Sort order

**My position:**
Push back on switching the watchlist to date-added. Keep the current
title-alphabetical default. The right long-term answer is a
caller-selectable sort, but if we must hard-code one order, it should be
chosen from the watchlist's job — not copied from the collection.

**Reasoning:**
- `get_watchlist()` currently sorts `Film.title.asc()`;
  `get_collection()` sorts `date_added.desc()`.

**Engagement with the reviewer's point:**
The reviewer's argument is consistency: the collection sorts newest-first,
so the watchlist should too. I agree consistency has real value —
predictable APIs, a shared mental model, less code to reason about. But
consistency is a means, not an end: it pays off when two things do the same
*job*, and here they don't.

- The **collection is a history / activity log** — "what have I watched and
  rated, most recently." Recency is the natural primary axis, so
  `date_added.desc()` fits.
- The **watchlist is a backlog / queue** — a reference list you scan to
  answer "what should I watch tonight?" The date you saved a film barely
  bears on that: a film added six months ago is exactly as watchable as one
  added yesterday. What actually helps is *locating* a title quickly in a
  long list, and alphabetical supports that. Sorting a backlog by insertion
  time optimizes for the wrong task.
- So matching the collection's order would be **superficial consistency** —
  it makes the two endpoints look alike while making the watchlist worse at
  its real job.

The reviewer is right about one thing: a "what did I just add" view is a
genuine use case. But that argues for *offering* date-added as an option,
not for making it the only order. My recommendation is therefore to keep
alphabetical as the default and add a `?sort=` query param
(`title` | `date_added`) as a follow-up so both tasks are served. If the
team wants a single hard-coded order now, I'd still keep `title`, because
scanning a backlog is the dominant watchlist task.

**Tradeoff acknowledged:** alphabetical ignores recency entirely and can
bury a freshly-added film deep in a long list, and having two different
sort orders on sibling endpoints is a small cost new contributors must
learn. I accept that in exchange for ordering that matches how each list is
actually used. (No code change was made for this comment — the current
`Film.title.asc()` ordering already reflects this position.)

> **Devil's-advocate pass (AI):** the counterargument raised was that
> "different jobs" can be used to justify almost any inconsistency, and
> that a user with a 12-item watchlist gains nothing from alphabetical
> while losing the recency cue. I accept the small-list case is a wash —
> which is exactly why my primary recommendation is a `?sort=` param rather
> than dogmatically defending one order; the disagreement is really about
> the *default*, and for the large-backlog case that default should favor
> findability.

---

## Comment 6 — Rebase

**What conflicted:**
`models.py`, specifically the `WatchlistEntry` model. While this PR was
open, `main` merged `refactor: migrate film IDs from integer to UUID`,
which (a) changed `Film.id` and `CollectionEntry.film_id` from `Integer`
to `String(36)` UUIDs and (b) removed the premature `WatchlistEntry` stub
that had been sitting in the repo's initial commit. My branch still
declared `WatchlistEntry.film_id` as `db.Column(db.Integer,
db.ForeignKey("film.id"))`. When I ran `git rebase main`, my commit
touching the watchlist model replayed onto a `models.py` that no longer
contained `WatchlistEntry` at all, so Git raised a content conflict: my
side re-introduced the whole `WatchlistEntry` class with an **integer**
`film_id`, while main's side had deleted it during the UUID migration.

**How I resolved it:**
An integer foreign key can no longer point at a UUID primary key, so I kept
the `WatchlistEntry` class but migrated its `film_id` to match the refactor:
`db.Column(db.Integer, db.ForeignKey("film.id"))` →
`db.Column(db.String(36), db.ForeignKey("film.id"))` — exactly the change
the refactor made to `CollectionEntry.film_id`. (`id` and `user_id` were
already `String(36)`, so they needed no change.) I also swept the watchlist
code for other integer-era assumptions and updated them: the
`add_to_watchlist` docstring (`film_id (int)` → `(str)` UUID) and the route
body example (`{ "film_id": <int> }` → `{ "film_id": "<uuid>" }`). Then
`git add models.py` and `git rebase --continue`.

*(Note on history: in the final cleaned-up commit history (Milestone 4),
the model is introduced already using UUIDs in the `feat:` commit, so the
resolution is reflected there rather than as a standalone "fix film_id to
UUID" commit — which is how a rebase folds a conflict resolution back into
the commit being replayed.)*

**How I verified no conflict remains:**
- The rebase completed with "Successfully rebased and updated
  refs/heads/feature/watchlist" and `git status` showed no unmerged paths.
- No conflict markers remain: searching the tree for `<<<<<<<` /
  `>>>>>>>` returns nothing.
- No integer-era references remain in watchlist code: `grep` for `Integer`
  in `models.py` shows only legitimate integer columns (`Film.year`,
  `CollectionEntry.rating`), and no `<int>` / "pre-refactor" strings remain
  in the watchlist service or route.
- `pytest tests/ -v` passes (8 tests), including watchlist tests that
  insert and read back UUID `film_id`s end to end.
- `git log --oneline main..HEAD` is linear with **no merge commits**, and
  `git merge-base --is-ancestor main HEAD` confirms the branch sits
  directly on top of the updated (UUID) main.

---

## Commit history (Milestone 4)

Rewrote the original two messy commits (`added watchlist model and endpoint
fixed a bug more changes`, plus a generic fix commit) into atomic,
conventional commits, each representing one logical change and each
building on its own:

```
73711ab docs: add pr-response.md documenting review responses and design decisions
7468d6a test: add watchlist service tests
45819e3 fix: add deduplication check to add_to_watchlist
0f64b20 fix: rename save_to_watchlist to add_to_watchlist per naming convention
a12d9e3 feat: add watchlist model, service, and endpoints
```

No merge commits; the branch is rebased on `main`. (The `docs:` commit's
short hash shifts when this screenshot is committed into it; the four
commits below it are stable.)

_Screenshot of `git log --oneline` on `feature/watchlist`:_

![git log --oneline of the feature/watchlist branch](docs/git-log.png)

---

## PR Description

### What the watchlist feature does
Adds a **watchlist** to CineLog — a list of films a user wants to watch
later, kept separate from their collection (films they've already watched
and rated). It mirrors the collection feature's structure:

- **Model:** `WatchlistEntry` (`user_id`, `film_id` UUID, `date_added`, and
  a `public` visibility flag), with a `UniqueConstraint(user_id, film_id)`
  so a user can't add the same film twice.
- **Service:** `add_to_watchlist(user_id, film_id)` (validates the film
  exists, rejects duplicates) and `get_watchlist(user_id)` (returns the
  user's films with watchlist metadata).
- **Endpoints:**
  - `GET /watchlist/<user_id>` — return the user's watchlist.
  - `POST /watchlist/<user_id>/add` with body `{ "film_id": "<uuid>" }` —
    add a film. Returns `201` on success, `404` if the film doesn't exist,
    `409` if it's already on the watchlist.

### Design decisions made
1. **Default visibility (`public=True`).** Watchlist entries default to
   public because CineLog is a community discovery app and a watchlist is a
   lower-sensitivity signal than a rated collection entry. This is
   contingent on shipping a user-facing visibility control; see Comment 4
   for the full reasoning and the privacy tradeoff.
2. **Sort order (title, A–Z).** `get_watchlist()` sorts alphabetically by
   title rather than matching the collection's newest-first order, because a
   watchlist is a backlog you scan to find a title, not a history you read
   by recency. See Comment 5 for the argument and the proposed `?sort=`
   follow-up.

### How to manually test the feature
The app has no HTTP endpoint for creating users or films (film data is
seeded), so seed one of each first, then exercise the endpoints.

```bash
# 1. Set up and run the app (from the repo root)
python -m venv .venv
source .venv/Scripts/activate     # Windows Git Bash; use the right line for your shell
pip install -r requirements.txt
python app.py                      # serves http://127.0.0.1:5000

# 2. In a second terminal, seed a user and a film in the same DB the app uses,
#    and capture their UUIDs:
python -c "
from app import create_app, db
from models import User, Film
app = create_app()
with app.app_context():
    u = User(username='ada', email='ada@example.com')
    f = Film(title='Arrival', year=2016, genre='Sci-Fi')
    db.session.add_all([u, f]); db.session.commit()
    print('USER_ID', u.id); print('FILM_ID', f.id)
"

# 3. Add the film to the user's watchlist -> expect HTTP 201 and JSON with "public": true
curl -i -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "<FILM_ID>"}'

# 4. View the watchlist -> expect a JSON list containing "Arrival"
curl http://127.0.0.1:5000/watchlist/<USER_ID>

# 5. Add the SAME film again -> expect HTTP 409 "already on this user's watchlist"
curl -i -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "<FILM_ID>"}'

# 6. Add a film_id that doesn't exist -> expect HTTP 404 "No film found"
curl -i -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "00000000-0000-0000-0000-000000000000"}'
```

Automated coverage: `pytest tests/test_watchlist.py -v`.
