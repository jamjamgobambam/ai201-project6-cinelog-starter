# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used AI to help understand the codebase better before I started working on the comments. I asked Claude to explain the purpose of the models.py file and what it did. I also asked Claude to walk through the add_to_collection funciton in services/collection_services.py so that I could understand it better.

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` and updated the one call site in `routes/watchlist/watchlist.py` (both the `from services.watchlist_service import ...` line and the call inside the `add_film` handler). This aligns the watchlist service with the project's `verb_to_noun` naming convention and mirrors the existing `add_to_collection()` in the collection service, so the two "add an item for this user" operations now read consistently.

**How I verified:** Ran a project-wide search (`grep -rn "save_to_watchlist"`, excluding `.venv`) and confirmed zero remaining references to the old name; the only occurrences are now the definition and the two call sites under the new name `add_to_watchlist`. Also imported both `routes.watchlist.watchlist` and `services.watchlist_service` in the interpreter to confirm the rename didn't break the import chain (no `ImportError`).

## Comment 2 — Deduplication

**What I did:** Added deduplication to `add_to_watchlist()` following the exact pattern used by `add_to_collection()` in `services/collection_service.py`. Concretely: (1) introduced an `AlreadyInWatchlistError` exception mirroring `AlreadyInCollectionError`; (2) before inserting, the service now checks for an existing `WatchlistEntry` with the same `(user_id, film_id)` and raises `AlreadyInWatchlistError` instead of silently creating a second row; (3) updated the `add_film` handler in `routes/watchlist/watchlist.py` to catch that error and return **409 Conflict**, matching how the collection route responds. While wiring the handler I also caught the already-imported `FilmNotFoundError` and returned **404** — the handler previously imported it but never caught it, so an invalid `film_id` would have surfaced as a 500. The endpoint's error contract now matches the collection endpoint's.

Note: unlike `CollectionEntry`, the `WatchlistEntry` model has no DB-level `UniqueConstraint`. I deliberately kept the fix at the service layer to mirror `add_to_collection` (which also relies on the service-level check) and to avoid touching `models.py`, which is the file affected by the incoming UUID rebase (Comment 6). Adding a DB constraint would be a reasonable follow-up but is out of scope for a behavior-matching dedup fix.

**How I verified:** Drove the endpoint end-to-end with the Flask test client against an in-memory DB: seeded a user and a film, then POSTed to `/watchlist/<user_id>/add` three times — first add returned **201**, an identical second add returned **409** with the "already on this user's watchlist" message, and a POST with a nonexistent `film_id` returned **404**. This confirms both the dedup guard and the corrected error responses.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py` and added `test_add_to_watchlist_nonexistent_film_raises`, the watchlist equivalent of `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py`. It reuses the same fixture structure — an `app` fixture backed by an in-memory SQLite DB and a `sample_user` fixture — and the same assertion structure: call `add_to_watchlist` with a `film_id` that isn't in the DB and assert it raises `FilmNotFoundError` (rather than surfacing a raw database error). I used the same fake UUID sentinel (`00000000-0000-0000-0000-000000000000`) the collection test uses, so the test already matches the post-rebase UUID world (Comment 6).

**How I verified:** Ran `pytest tests/test_watchlist.py -v` — the new test passes. Also ran the full suite (`pytest tests/`) to confirm nothing else regressed: 5 passed.

## Comment 4 — Default visibility

**My position:** Keep `public=True` as the default for `WatchlistEntry`, but make it a _documented, intentional_ default rather than an inherited one. The default stays, but the reasoning below is now the record of why.

**Reasoning:** CineLog is, by its own README, "a community film tracking app." The product's core value is social: seeing what other people are watching and want to watch, discovering films through other users, and the network effects that come from a large pool of visible activity. A watchlist is the most natural surface for that discovery — it's a forward-looking signal ("here's what I'm excited to see") that is genuinely useful to others, arguably more so than a backward-looking collection. If watchlists defaulted to private, the community/discovery features would start life empty: almost no one flips a default, so a private default effectively means "discovery is off unless users go out of their way to turn it on." That guts the feature we're actually building. So the behavior I'm optimizing for is **frictionless community discovery** — a new user's watchlist contributes to the shared experience immediately, without requiring them to find and toggle a setting first.

**Tradeoff acknowledged:** The real cost of a public default is that a "want to watch" list is _intent_ data, and some users won't expect their intent to be visible — the classic principle-of-least-astonishment concern. A wrong-public default is also asymmetric: it discloses data that's awkward to un-disclose, whereas a wrong-private default only costs a little discovery reach. I'm accepting that tradeoff deliberately, on the condition that it's mitigated rather than ignored: (1) the field is per-entry, so a user can mark any individual film private; (2) the default must be surfaced honestly at the moment of first use (onboarding copy / an inline note on the add screen), so "public" is a disclosed choice, not a surprise; and (3) I'd support adding a one-time account-level "make my watchlist private by default" preference as a fast follow. If we later find that users are consistently surprised by visibility — or if we add features (e.g., private notes) that raise the stakes of disclosure — I'd revisit and flip the default to private. For now, given the community-first product goal and the mitigations above, an intentional public default is the right call.

## Comment 5 — Sort order

**My position:** I agree with the maintainer. Changed `get_watchlist()` to order by `WatchlistEntry.date_added.desc()` (newest first) instead of `Film.title.asc()` (alphabetical).

**Reasoning:** A watchlist is intent data — the reason a user opens it is usually "what did I just decide I want to watch?" Recency-first surfaces exactly that at the top, so the most relevant rows require no scrolling. It also makes the watchlist consistent with `get_collection()`, which already returns newest-first; two "list of a user's films" endpoints ordering differently would be a needless surprise for API consumers and for anyone reading the two services side by side. As a bonus, ordering by `date_added` let me drop the `.join(Film)` the alphabetical version needed, so the query is simpler.

**Engagement with reviewer's point:** The maintainer's argument — "most users want to see what they added recently" — is the right one, and I'm not just deferring to it: recency beats alphabetical here specifically because a watchlist is short-lived, action-oriented intent, unlike a reference catalog where alphabetical aids lookup. The one place alphabetical wins is findability on a very long list ("where's _Amelie_?"), but that's better served by search/filter than by making it the default sort, and no such long-list use case exists yet. If it emerges, the right answer is an optional `?sort=title` parameter layered on top of the recency default — not flipping the default. So: recency as the default, with a clear, non-breaking path to add alphabetical as an option later.

**Bug found while verifying this change (flagging for your awareness):** Exercising `get_watchlist()` end-to-end revealed it was already broken independent of sort order — it called `entry.film.to_dict()`, but `WatchlistEntry` has no `film` relationship (only `CollectionEntry` gets a `film` backref from `Film.collection_entries`), so the endpoint raised `AttributeError` on any non-empty watchlist. Since an ordering change to a function that always crashes isn't verifiable, I fixed the retrieval in the same edit by resolving the film with `db.session.get(Film, entry.film_id)` — the same lookup `add_to_watchlist()` already uses. This keeps the fix inside `watchlist_service.py` and touches no models. (An arguably cleaner alternative is to add a `watchlist_entries` relationship on `Film` so `entry.film` works like it does for collections; I avoided that to keep the change out of `models.py`, which the UUID rebase in Comment 6 already touches.)

**How I verified:** Seeded a user with two watchlist entries added on different dates and confirmed `get_watchlist()` returns the more recently added film first (not alphabetical), that each row now contains real film data instead of raising, and that an empty watchlist returns `[]`. Full suite: 5 passed.

## Comment 6 — Rebase

**What conflicted:** Interestingly, `git rebase origin/main` reported **no textual merge conflict** — it "Successfully rebased" on the first try. That is itself the trap. The refactor on main (`refactor: migrate film IDs from integer to UUID`) changed **only `models.py`**, and my feature branch never modified `models.py` (the `WatchlistEntry` model happened to live in the initial commit, not in a feature commit). Because git had no competing change to flag, it silently adopted main's entire `models.py` — which is the _pre-watchlist_ version and therefore **does not contain `WatchlistEntry` at all**. So the rebase left the branch in a state that imports cleanly at the git level but is broken at runtime: `WatchlistEntry` had vanished, and the whole app failed to import (`ImportError: cannot import name 'WatchlistEntry' from 'models'`), taking down every test with it. On top of that, main's refactor changed `Film.id` and the foreign keys from `Integer` to `String(36)` UUIDs, while my watchlist code still documented `film_id` as an integer.

**How I resolved it:**

1. **Re-added the `WatchlistEntry` model to `models.py`**, adapted to the new schema: `film_id` is now `db.String(36)` with a `ForeignKey("film.id")` (UUID), matching `Film.id` and `CollectionEntry.film_id` post-refactor — not the old `db.Integer`. The rest of the model (UUID primary key, `user_id`, `date_added`, `public=True`) was restored as it was in the PR.
2. **Updated the stale integer references** the refactor invalidated: the `add_to_watchlist` docstring (`film_id (int): … pre-refactor` → `film_id (str): UUID of the film.`) and the route's body doc (`{ "film_id": <int> }` → `{ "film_id": "<uuid>" }`). No executable code needed changing — the service passes `film_id` straight through to `db.session.get(Film, film_id)` and `filter_by`, so it works with UUID strings as-is.

The rebase produced a **linear history with no merge commits** — the only merge commit in view (`bbe206c`) belongs to `main`, not to my branch's commits.

**How I verified no conflict remains:**

- `git log --oneline --graph` shows my 7 commits replayed linearly on top of `origin/main`, no merge commit among them.
- App now imports cleanly (`create_app()` succeeds — the previous `ImportError` is gone).
- Full test suite: **5 passed**.
- End-to-end against the UUID schema via the test client: created a `Film` whose `id` is a 36-char UUID string, then `POST /watchlist/<user_id>/add` returned **201** with the UUID echoed back, a duplicate returned **409**, a nonexistent film id returned **404**, and `GET /watchlist/<user_id>` returned **200** with the added film. Confirms UUID film IDs flow correctly through add, dedup, and retrieval.

## PR Description

### What this feature does

Adds a **watchlist** to CineLog so users can save films they want to watch later, separate from the collection of films they've already watched. It introduces a `WatchlistEntry` model and two service functions — `add_to_watchlist()` and `get_watchlist()` — exposed through a new blueprint with `POST /watchlist/<user_id>/add` (save a film) and `GET /watchlist/<user_id>` (list a user's watchlist, newest first). The endpoints reject duplicates and unknown films with proper HTTP status codes, mirroring the existing collection feature.

Two deliberate design decisions were made in this feature:

**Decision 1 — Default visibility: watchlists default to public (`public=True`).**
This is an intentional, community-first choice: CineLog's core value is discovery, and a watchlist is forward-looking "what I want to watch" data that is useful to other users. A private default would leave discovery empty, since users rarely flip defaults. The accepted tradeoff is that a "want to watch" list is intent data some users won't expect to be visible; this is mitigated because visibility is per-entry (any film can be marked private) and the default should be disclosed at first use. If users are consistently surprised, the default should be revisited.

**Decision 2 — Sort order: watchlists are returned newest-first (`date_added` descending), not alphabetically.**
Recency matches how people use a watchlist — they act on what they most recently decided to watch — and it keeps the endpoint consistent with `GET /collection`, which is also newest-first. Alphabetical ordering aids findability on very long lists, but that's better served by search/filter than by making it the default; a future `?sort=title` option could be layered on top of the recency default without a breaking change.

*(Implementation note: deduplication is enforced at the service layer — `add_to_watchlist()` raises `AlreadyInWatchlistError` → HTTP 409 — mirroring `add_to_collection()`, rather than via a DB constraint.)*

### How to manually test end to end

There is no admin endpoint for creating users/films, so seed one of each in a shell, then exercise the API:

```bash
# 1. Start the app
python app.py

# 2. In a second shell, seed a user and a film, printing their UUIDs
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

# 3. Add the film to the watchlist (expect 201)
curl -s -X POST localhost:5000/watchlist/<USER_ID>/add \
  -H 'Content-Type: application/json' -d '{"film_id": "<FILM_ID>"}'

# 4. Add the same film again (expect 409 — duplicate rejected)
curl -s -X POST localhost:5000/watchlist/<USER_ID>/add \
  -H 'Content-Type: application/json' -d '{"film_id": "<FILM_ID>"}'

# 5. Add a nonexistent film (expect 404)
curl -s -X POST localhost:5000/watchlist/<USER_ID>/add \
  -H 'Content-Type: application/json' -d '{"film_id": "00000000-0000-0000-0000-000000000000"}'

# 6. View the watchlist, newest first (expect 200 with Arrival)
curl -s localhost:5000/watchlist/<USER_ID>
```

Automated coverage lives in `tests/test_watchlist.py`; run the full suite with `pytest tests/`.

### git log --oneline Screen shot

![git log --oneline of the rewritten feature/watchlist history](git_log_oneline_screenshot.png)
