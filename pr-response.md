# PR Response Doc — CineLog Watchlist Feature

This document responds to the six review comments left by @dev-lead on the
watchlist PR. For each comment it records what I changed (or decided), why, and
how I verified the result. It also covers a stretch addition
(`remove_from_watchlist`) and closes with the PR description and my final
commit history.

All service functions follow CineLog's `verb_to_noun` naming convention
(`add_to_collection`, `remove_from_collection`, `get_collection`), and the
branch is rebased on `main` with a linear, Conventional-Commits history and no
merge commits, per `CONTRIBUTING.md`.

---

## AI Usage

I used Claude Code (Anthropic) as an orientation and review aid. Specifically:

- **Codebase orientation.** Before reading the review comments, I had it
  summarize `models.py`, `services/collection_service.py`, and
  `tests/test_collection.py` — what each file is responsible for, the
  `verb_to_noun` naming pattern, and how deduplication is expressed. I verified
  every summary against the actual code (e.g., I confirmed by reading the source
  that `add_to_collection` raises `AlreadyInCollectionError` on a duplicate
  rather than returning silently).
- **Understanding the dedup pattern (Comment 2).** I asked what
  `add_to_collection` returns when a duplicate is detected, then wrote my own
  `add_to_watchlist` check by hand modeled on it — I did not have AI generate
  the dedup code.
- **Stress-testing the design arguments (Comments 4 and 5).** After drafting my
  positions, I asked the AI to argue the *opposing* side ("what counterargument
  would a careful reviewer raise; what tradeoff am I not acknowledging?"). See
  the Comment 4 and Comment 5 sections for what it surfaced and how I responded.
- **Commit-format check.** I asked it to sanity-check my `git log --oneline`
  against the Conventional Commits spec and flag any commit bundling more than
  one logical change, then verified against `CONTRIBUTING.md` myself.

The reasoning in the design-decision sections is my own; AI was used to pressure
-test it, not to write it.

---

## Comment 1 — Rename `save_to_watchlist()` → `add_to_watchlist()`

**What I did:**
Renamed the service function `save_to_watchlist` to `add_to_watchlist` in
`services/watchlist_service.py` and updated all call sites. To find every
reference I ran a project-wide search (`grep -rn "save_to_watchlist" --include=*.py .`),
which surfaced three occurrences: the definition in the service, and both the
`import` line and the call inside `routes/watchlist/watchlist.py`. I updated all
three, then re-ran the same search to confirm zero remaining references.

**Why:** `CONTRIBUTING.md` documents a `verb_to_noun` naming convention, and the
sibling service already uses `add_to_collection` / `remove_from_collection` /
`get_collection`. `save_to_watchlist` broke that pattern; `add_to_watchlist`
restores consistency and makes the watchlist and collection services read the
same way.

**How I verified:** `grep -rn "save_to_watchlist"` returns nothing after the
change, and the full test suite passes (`pytest tests/ -v`, 10/10).

**Commit:** `fix: rename save_to_watchlist to add_to_watchlist per naming convention`

---

## Comment 2 — Deduplication

**What I did:**
Added a deduplication check to `add_to_watchlist()`, following the exact pattern
in `add_to_collection()`. I introduced an `AlreadyInWatchlistError` exception
(mirroring `AlreadyInCollectionError`) and, after confirming the film exists,
query for an existing `WatchlistEntry` with the same `user_id` + `film_id`; if
one exists I raise `AlreadyInWatchlistError` instead of committing a second row.
I also wired the route to return HTTP `409 Conflict` for that error, matching how
the collection route handles `AlreadyInCollectionError`.

**Why / how I verified the logic:** I traced `add_to_collection` first — it does
`CollectionEntry.query.filter_by(user_id=..., film_id=...).first()` and raises if
truthy, so a duplicate add raises rather than silently creating a second entry. I
reproduced the same shape for the watchlist. I verified it with a dedicated test
(`test_add_to_watchlist_duplicate_raises`) that adds the same film twice, asserts
`AlreadyInWatchlistError` is raised, and asserts exactly one row exists. I also
verified end-to-end through the route: a second `POST /watchlist/<uid>/add` for
the same film returns `409`.

> Note: I intentionally kept the dedup at the service layer (like the collection
> service) rather than relying solely on a DB unique constraint, so the API can
> return a clean `409` with a helpful message instead of surfacing an
> `IntegrityError`.

**Commit:** `fix: add deduplication check to prevent duplicate watchlist entries`

---

## Comment 3 — Missing test

**What I did:**
Created `tests/test_watchlist.py`, modeled on `tests/test_collection.py`. The
comment specifically asked for the equivalent of
`test_add_to_collection_nonexistent_film_raises`, which I wrote as
`test_add_to_watchlist_nonexistent_film_raises`: using the same `app` /
`sample_user` fixtures, it calls `add_to_watchlist` with a `film_id` that is not
in the database and asserts `FilmNotFoundError` is raised (not a raw DB error).
Because the film ID is now a UUID after the main-branch refactor (see Comment 6),
the fake ID is the UUID string `"00000000-0000-0000-0000-000000000000"` — exactly
as `test_collection.py` does.

I followed CONTRIBUTING.md's "new service function" testing checklist and added
the happy path and duplicate/conflict tests as well, plus a sort-order test for
Comment 5 and remove tests for the stretch feature.

**How I verified:** `pytest tests/test_watchlist.py -v` passes, and the full
suite is 10/10.

**Commit:** `test: add watchlist service tests for add, dedup, sort, and remove`

---

## Comment 4 — Default visibility (`public=True`)

**My position:** Keep the `public=True` default. (Design decision — no code
change.)

**Reasoning:** CineLog is a *social* film-logging platform, not a private
notes app. A watchlist is aspirational and taste-signaling ("films I want to
watch"), which is exactly the kind of low-sensitivity content that drives the
social loop: friends discover what you plan to watch, suggest titles, and
coordinate watch-alongs. Defaulting to public optimizes for the behavior we most
want to encourage — sharing — by making the common case require *zero* extra
action. Because `public` is a per-entry field, a user can still mark any single
film private without hunting through account settings, so the default doesn't
lock anyone in.

**Tradeoff acknowledged:** The other option — `public=False`, privacy by default
— is genuinely safer. A watchlist can reveal something personal (a documentary
about an illness, a guilty-pleasure genre), and with `public=True` a
privacy-sensitive user can expose intent-to-watch before they realize the list
is public. Privacy-by-default also matches the "least-surprising, least-harmful"
principle many modern platforms follow. I'm accepting that risk in exchange for
discovery, and I'd want two mitigations in the product: (1) the add-to-watchlist
UI should show the visibility state at the point of adding, and (2) a one-tap
"make my whole watchlist private" toggle. If user research showed CineLog
watchlists skew private/sensitive, I would flip the default without hesitation —
this is a product bet, not a hill.

**Stress-test (AI as devil's advocate):** The counterargument it raised was the
GDPR/"privacy by design and by default" angle — that regulators and many users
now expect opt-in sharing, so a public default is a defensible *product* choice
but a weaker *default-safety* choice. That's a fair point I hadn't framed
explicitly, so I added the two mitigations above and the explicit "I'd flip it
given contrary user data" concession rather than pretending the default is
costless.

---

## Comment 5 — Sort order

**My position:** Implement the maintainer's preference — sort by `date_added`
descending (newest first). (Code change.)

**Engagement with the reviewer's point:** The maintainer's argument is
consistency: `get_collection` returns entries ordered by `date_added.desc()`, and
having the two list endpoints sort differently forces every API consumer to
special-case per endpoint and is surprising for anyone reading both. I think
that's correct and it's the deciding factor — a public API's two "list my films"
endpoints should behave the same unless there's a strong reason to diverge, and I
don't see one here.

**Reasoning (beyond just agreeing):** A watchlist is functionally a *queue of
intent* — the dominant access pattern is "what did I just add / what's top of
mind," which newest-first serves directly. The case for the previous alphabetical
sort (`Film.title.asc()`) is find-a-specific-title in a large list, but that need
is better met by client-side search/sort than by the default server order, and
the collection already chose recency for the same "browse my recent activity"
reason. So alphabetical would make the watchlist the lone inconsistent endpoint
while optimizing for the rarer access pattern.

**What I changed:** In `get_watchlist()` I replaced
`.join(Film).order_by(Film.title.asc())` with
`.order_by(WatchlistEntry.date_added.desc())` (dropping the now-unnecessary join),
matching `get_collection()`. Verified by `test_get_watchlist_returns_newest_first`
and by an end-to-end `GET /watchlist/<uid>` returning the most recently added film
first.

**Stress-test (AI as devil's advocate):** It argued that as a watchlist grows,
recency ordering makes older-but-still-wanted films hard to find, so alphabetical
(or a client-selectable sort) scales better. I agree that's the real limitation,
but the fix is to add optional `?sort=` query params later rather than to make the
*default* diverge from the collection now; I noted that as a follow-up rather than
changing my position.

**Commit:** `fix: sort watchlist by date added to match collection ordering`

---

## Comment 6 — Rebase on updated `main` (integer → UUID film IDs)

**What conflicted:**
I ran `git fetch origin` and `git rebase origin/main`. Notably, git reported **no
textual merge conflict** and the rebase "succeeded" — but that was misleading, and
this was the crux of the exercise. The `main` refactor
(`refactor: migrate film IDs from integer to UUID`) did two things to `models.py`:
1. changed `Film.id` and `CollectionEntry.film_id` from `Integer` to `String(36)`
   (UUID), and
2. **removed the `WatchlistEntry` class entirely** (watchlist was not yet on
   `main`).

My feature commits never modified `models.py`, so after the rebase `models.py`
was simply `main`'s version — with **no `WatchlistEntry` at all** — while
`services/watchlist_service.py` still did `from models import Film,
WatchlistEntry`. That's a *semantic* conflict git can't detect: a clean rebase but
a broken app (import error, no watchlist table). And any `WatchlistEntry` I
re-added still carried the pre-refactor `film_id = db.Column(db.Integer, ...)`,
which points a foreign key at `Film.id` that is now a `String(36)` UUID — a type
mismatch.

**How I resolved it:**
I re-added `WatchlistEntry` to `models.py` and typed its `film_id` as
`db.String(36)` (with a `db.ForeignKey("film.id")`) so it matches the refactored
`Film.id` and the sibling `CollectionEntry.film_id`. I updated the docstrings in
`watchlist_service.py` (film_id is now `str`/UUID, not `int`) and made the
nonexistent-film test use a UUID string rather than an integer. In the rewritten
history this resolution is the commit
`fix: update WatchlistEntry film_id to UUID after main branch refactor`.

**How I verified no conflict remains:**
- `git log --oneline origin/main..HEAD` shows only my feature commits.
- `git log --merges origin/main..HEAD` is empty — no merge commits; the branch is
  linear on top of `main`.
- `grep -n "db.Integer" models.py` shows no integer film IDs (only `year` and
  `rating`, which are correctly integers).
- Full `pytest tests/ -v` passes 10/10, including the UUID-based
  nonexistent-film test, and an end-to-end run through the routes (add / duplicate
  / nonexistent / sort / remove) behaves correctly.

---

## Stretch — `remove_from_watchlist(user_id, film_id)`

**What I did:** Added `remove_from_watchlist(user_id, film_id)` to
`services/watchlist_service.py`, following `remove_from_collection` exactly: it
looks up the `WatchlistEntry` by `user_id` + `film_id`, raises a new
`NotInWatchlistError` if there is nothing to remove, otherwise deletes the row and
returns `True`. I exposed it as `DELETE /watchlist/<user_id>/remove` (returning
`404` on `NotInWatchlistError`, matching the collection route), and added two
tests: `test_remove_from_watchlist_removes_entry` (happy path) and
`test_remove_from_watchlist_not_present_raises` (removing something that isn't
there raises rather than silently succeeding).

**How I verified:** Covered by the two tests above and by the end-to-end route
run (`DELETE` returns `200` then `404` on a repeat).

**Commit:** `feat: add remove_from_watchlist to remove films from a watchlist`

---

## PR Description

*(This section is duplicated into the GitHub PR description.)*

### What the feature does
Adds a **watchlist** to CineLog: films a user wants to watch later, kept separate
from their collection (films already watched). It introduces the `WatchlistEntry`
model and three service functions — `add_to_watchlist`, `remove_from_watchlist`,
and `get_watchlist` — exposed via a REST blueprint:

- `GET  /watchlist/<user_id>` — list the user's watchlist (newest first)
- `POST /watchlist/<user_id>/add` — add a film (`{ "film_id": "<uuid>" }`)
- `DELETE /watchlist/<user_id>/remove` — remove a film (`{ "film_id": "<uuid>" }`)

Adds are deduplicated (a repeat add returns `409`), unknown films return `404`,
and entries carry a per-entry `public` visibility flag.

### Design decisions
1. **Visibility default (`public=True`).** Watchlists are public by default to
   optimize for social discovery on a social platform; visibility is per-entry so
   users can privatize individual films. Tradeoff: privacy-by-default would be
   safer for sensitive lists — see Comment 4 above.
2. **Sort order (`date_added` descending).** `get_watchlist` sorts newest-first to
   stay consistent with `get_collection` and to match a watchlist's "queue of
   intent" access pattern, rather than the previous alphabetical order — see
   Comment 5 above.

### How to test it manually
1. Set up and start the app:
   ```bash
   python -m venv .venv
   source .venv/Scripts/activate      # Windows Git Bash; use .venv\Scripts\activate.bat on cmd
   pip install -r requirements.txt
   python app.py                      # serves http://127.0.0.1:5000
   ```
   (Browsing to `/` returns 404 — expected; this is a JSON API.)
2. Films and users are seeded (there is no create endpoint), so seed one of each
   and grab their IDs with a quick shell:
   ```bash
   python - <<'PY'
   from app import create_app, db
   from models import User, Film
   app = create_app()
   with app.app_context():
       u = User(username="ana", email="ana@example.com")
       f = Film(title="Arrival", year=2016, genre="Sci-Fi")
       db.session.add_all([u, f]); db.session.commit()
       print("USER_ID =", u.id)
       print("FILM_ID =", f.id)
   PY
   ```
3. Exercise the endpoints (substitute the printed IDs):
   ```bash
   # add a film -> 201
   curl -X POST http://127.0.0.1:5000/watchlist/USER_ID/add \
        -H "Content-Type: application/json" -d '{"film_id": "FILM_ID"}'

   # add the same film again -> 409 (deduplication)
   curl -X POST http://127.0.0.1:5000/watchlist/USER_ID/add \
        -H "Content-Type: application/json" -d '{"film_id": "FILM_ID"}'

   # add a nonexistent film -> 404
   curl -X POST http://127.0.0.1:5000/watchlist/USER_ID/add \
        -H "Content-Type: application/json" \
        -d '{"film_id": "00000000-0000-0000-0000-000000000000"}'

   # list the watchlist (newest first) -> 200
   curl http://127.0.0.1:5000/watchlist/USER_ID

   # remove the film -> 200, then again -> 404
   curl -X DELETE http://127.0.0.1:5000/watchlist/USER_ID/remove \
        -H "Content-Type: application/json" -d '{"film_id": "FILM_ID"}'
   ```
4. Or just run the automated suite: `pytest tests/ -v` (10 passing).

---

## Final commit history

Rebased on `origin/main`, linear, Conventional Commits, no merge commits.

Screenshot of `git log --oneline origin/main..HEAD` on the `feature/watchlist`
branch:

![git log --oneline on feature/watchlist showing 8 conventional commits and no merge commits](docs/git-log.png)

```
$ git log --oneline origin/main..HEAD
49746a5 docs: add pr-response.md documenting review responses and design decisions
886024a test: add watchlist service tests for add, dedup, sort, and remove
64ce422 feat: add remove_from_watchlist to remove films from a watchlist
97b9311 fix: sort watchlist by date added to match collection ordering
fa6868e fix: update WatchlistEntry film_id to UUID after main branch refactor
05341e6 fix: add deduplication check to prevent duplicate watchlist entries
c063a8f fix: rename save_to_watchlist to add_to_watchlist per naming convention
cb05e60 feat: add watchlist model, service, and endpoints
```

8 commits, all Conventional Commits, each a single logical change.
`git log --merges origin/main..HEAD` is empty — **no merge commits in this
branch's work**. (A plain `git log --oneline` will also show
`bbe206c Merge pull request #2 …` below these — that merge commit belongs to
`main` itself, created upstream before this branch existed. It is the shared base
the branch is rebased onto, not part of the watchlist work, and must not be
removed.)

> Note: the abbreviated hash of the `docs:` commit shown above is from just
> before this file was finalized (a commit cannot contain its own final hash).
> The live `git log --oneline` in the terminal is the source of truth for the
> submission screenshot.
