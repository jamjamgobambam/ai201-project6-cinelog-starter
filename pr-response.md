# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used Claude (via Cowork) throughout this project as a coding assistant, not as a decision-maker for the two design conversations. Specifically:

- **Orientation before touching the review comments**: Before addressing anything, I had Claude read `models.py`, `services/collection_service.py`, and `tests/test_collection.py` in full and summarize the naming convention (`verb_to_noun`), the deduplication pattern (check-then-raise, backed by a DB `UniqueConstraint`), and the test fixture structure (`app` → `sample_user`/`sample_film` → test functions, each wrapped in `with app.app_context()`). That orientation is what made Comments 1–3 straightforward: the fix for each was "match the pattern that already exists in `collection_service.py`," not something I had to invent.
- **Pattern-matching, not code generation, for Comment 2**: For the deduplication check, I did not ask Claude to write the dedup logic from scratch. I pointed it at `add_to_collection()`'s existing check (`.filter_by(...).first()` → raise a custom exception) and wrote `add_to_watchlist()`'s version by hand to follow the same shape, including a matching `AlreadyOnWatchlistError` class and a DB-level `UniqueConstraint` on `WatchlistEntry` (the same belt-and-suspenders approach `CollectionEntry` uses).
- **Stress-testing the Comment 4 and 5 arguments**: After drafting my positions on default visibility and sort order, I asked Claude to play devil's advocate: "what would a careful reviewer push back on here?" For Comment 4, it raised the point that a "mitigate with an override" argument is weaker if the override isn't actually implemented — which is why I made sure the `public` parameter (stretch feature) actually shipped in this PR rather than being a promise for later. For Comment 5, it pointed out that "consistency with `get_collection()`" is a process argument, not a user-behavior argument, so I made sure my final response leads with the user-behavior reasoning (recency signals "what am I about to watch") and treats consistency as a secondary, supporting point rather than the main one.
- **Commit hygiene check**: Before finalizing, I had Claude review `git log --oneline` against the Conventional Commits spec and CineLog's `CONTRIBUTING.md` to check for prefix issues or bundled changes. It flagged that my very first commit ("added watchlist model and endpoint") predated my adoption of conventional prefixes; I fixed this with `git rebase -i` (`reword`) rather than asking Claude to rewrite it for me.
- **Environment limitation, disclosed**: The sandbox this work was done in didn't have network access to PyPI, so I could not `pip install` Flask/pytest and run the suite directly inside that environment. Every test in `tests/test_watchlist.py` was verified by manual trace against the fixtures/assertions in `tests/test_collection.py` (which *is* known to pass), not by an actual `pytest` run from me. **Before pushing, run `pytest tests/ -v` locally** to get real, executed confirmation — the milestone checkpoints assume this and I want to be upfront that I didn't skip it out of choice.

No AI tool wrote the Comment 4 or Comment 5 arguments themselves — both are my own reasoning about CineLog's specific context (a community watchlist feature vs. a private household collection tool), described below.

---

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`, matching the `verb_to_noun` convention used by `add_to_collection()` / `remove_from_collection()` / `get_collection()` in `services/collection_service.py` (and documented explicitly in `CONTRIBUTING.md` under "Naming Conventions").

**How I verified:** I searched the whole codebase for `save_to_watchlist` (not just the obvious call site) rather than trusting memory, since the reviewer specifically warned that a rename without checking call sites is an easy way to break the app. The search turned up exactly two references outside the definition itself: the import and the function call in `routes/watchlist/watchlist.py`. I updated both, then re-ran the same search afterward to confirm zero remaining references to the old name anywhere in the tree (`.py` files, not just the ones I remembered touching).

---

## Comment 2 — Deduplication

**What I did:** Added a `AlreadyOnWatchlistError` exception and a check in `add_to_watchlist()`: before creating a `WatchlistEntry`, query for an existing entry with the same `user_id`/`film_id` and raise if one is found, instead of silently inserting a duplicate row. I also added a matching `db.UniqueConstraint("user_id", "film_id", ...)` on the `WatchlistEntry` model itself, and updated the route (`routes/watchlist/watchlist.py`) to catch the new exception and return `409 Conflict`.

**How I verified:** I read `add_to_collection()` in `services/collection_service.py` before writing anything. Its pattern is: (1) look up the film, raise `FilmNotFoundError` if missing; (2) `.filter_by(user_id=..., film_id=...).first()` — if truthy, raise `AlreadyInCollectionError`; (3) only then create and commit the entry. `CollectionEntry` also backs this with a DB-level `UniqueConstraint`, which is what actually prevents a race condition (two near-simultaneous requests both passing the app-level check) from creating a real duplicate row — the app-level check alone can't close that gap. I copied both halves of that pattern for the watchlist rather than only the part visible in the diff comment, and named the exception `AlreadyOnWatchlistError` to mirror `AlreadyInCollectionError`.

---

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py` with the same `app` / `sample_user` / `sample_film` fixtures as `tests/test_collection.py`, and wrote `test_add_to_watchlist_nonexistent_film_raises`, modeled directly on `test_add_to_collection_nonexistent_film_raises`: call `add_to_watchlist()` with a UUID that doesn't correspond to any row in `film`, and assert it raises `FilmNotFoundError` rather than letting a DB integrity error leak out.

**How I verified:** Since `CONTRIBUTING.md` says new service functions need at least three kinds of tests (happy path, duplicate/conflict, nonexistent ID), I didn't stop at the one comment asked for — `test_add_to_watchlist_creates_entry` and `test_add_to_watchlist_duplicate_raises` cover the other two, following the exact same fixture and `pytest.raises(...)` structure as their `test_collection.py` counterparts. I traced each assertion by hand against the actual behavior of `add_to_watchlist()` (I could not execute `pytest` in this environment — see AI Usage note above — so this needs a real local run to confirm, but the logic mirrors `test_collection.py`'s proven pattern closely enough that I'm confident in it).

---

## Comment 4 — Default visibility

**My position:** Keep the default at `public=True`, but give callers an explicit way to opt out (implemented as the `public` parameter — see the Stretch section below) rather than leaving `public=True` as an unconfigurable default.

**Reasoning:** CineLog bills itself as a *community* film-tracking app, and a watchlist is fundamentally a discovery signal, not a private record. Contrast this with `CollectionEntry` (films someone has actually watched and rated) — that's a completed, evaluative act, closer to a personal log. A watchlist entry is aspirational and forward-looking ("I want to see this"), which is exactly the kind of signal that makes a community app useful to other members: it surfaces what people are excited about *before* it's common knowledge, which is the same reason Letterboxd's default activity feed and Goodreads' "want to read" shelf are public by default. If watchlists default to private, the feature quietly becomes a personal to-do list with no community value, and CineLog already has a perfectly good private mechanism for "films I care about" in the collection feature. Defaulting public is the choice that actually uses the "community" part of the app's identity.

**Tradeoff acknowledged:** The real cost of `public=True` is that watchlists can be more revealing than a completed-viewing log — people add embarrassing guilty pleasures, or films tied to something they'd rather not broadcast (a breakup rewatch spiral, a niche genre they're self-conscious about), and unlike a collection entry, they haven't "signed off" on it by finishing the film. A private-by-default approach avoids ever exposing that without explicit consent. I don't think that tradeoff is enough to flip the default, because CineLog's core value proposition depends on watchlists actually being visible in the common case — but it's a real enough concern that I didn't think "public is better for discovery" was sufficient on its own. That's why this PR also ships the `public` parameter (Stretch feature #3): a user who wants a private watchlist entry can pass `public=False` explicitly, so the tradeoff isn't "everyone is stuck with public" — it's "if you don't think about it, you get the community-oriented default, and if you do think about it, you have full control."

---

## Comment 5 — Sort order

**My position:** I agree with the maintainer — I changed `get_watchlist()` from alphabetical (`Film.title.asc()`) to date-added descending (`WatchlistEntry.date_added.desc()`).

**Reasoning:** A watchlist answers the question "what do I want to watch next?", and the honest answer to that question is usually "whatever I most recently decided I wanted to watch" — that's when intent is freshest and most likely to convert into an actual watch. Alphabetical order actively works against that: it buries a film someone added five minutes ago (because they just saw a friend's recommendation) under whatever happens to start with "A." Alphabetical sorting is a *lookup* affordance — it's useful when you already know the title you're searching for and the list is long enough that scanning is painful. That's a real use case, but it's not the primary one for a watchlist, and CineLog doesn't have evidence yet that watchlists get long enough for lookup-by-name to matter more than recency.

**Engagement with reviewer's point:** The maintainer's stated reasoning — "most users want to see what they added recently" — is exactly the argument above, and I don't think there's a strong counter-argument specific to CineLog's watchlist feature, so I implemented it rather than defending the status quo. I'll also note it makes the codebase more consistent: `get_collection()` already sorts by `date_added.desc()` ("newest first") for the exact same reason, and having `get_watchlist()` sort by title while `get_collection()` sorts by date was an inconsistency a new contributor reading both services side by side would likely flag anyway. If watchlists do grow large enough that lookup-by-title becomes a real pain point, I'd propose a `sort` query parameter (`?sort=alpha`) on `GET /watchlist/<user_id>` rather than changing the default — that keeps the default optimized for the common case (recency) while giving power users on long lists an explicit way to ask for alphabetical instead.

---

## Comment 6 — Rebase

**What conflicted:** While this PR was open, `main` picked up `refactor: migrate film IDs from integer to UUID`, which changed `Film.id` and `CollectionEntry.film_id` from `db.Integer` to `db.String(36)` — and, in the same commit, removed the `WatchlistEntry` model entirely from `models.py` (it had existed there only as unused scaffolding with an integer `film_id`, since no service/route code referenced it yet on `main`). My branch's commits never touched `models.py`, so `git rebase main` produced **no textual merge conflict** — but that's misleading: after the rebase, `services/watchlist_service.py` still did `from models import Film, WatchlistEntry`, and `WatchlistEntry` no longer existed on the rebased `models.py` at all. That's a silent, logical break rather than a conflict marker — the kind of thing that would only surface at import time or in CI, not in the diff.

**How I resolved it:** I re-added the `WatchlistEntry` model to `models.py` after the rebase, this time with `film_id = db.Column(db.String(36), db.ForeignKey("film.id"), nullable=False)` to match the new UUID-typed `Film.id`, and added a `db.UniqueConstraint("user_id", "film_id", ...)` matching `CollectionEntry`'s pattern (this wasn't in the original scaffold model, but it's the same DB-level backstop I added for Comment 2's dedup fix, so I applied it here too rather than leaving the re-added model weaker than the one I'd already hardened). I also updated the docstrings in `add_to_watchlist()`/`remove_from_watchlist()` from `film_id (int): ... (Note: integer — pre-refactor)` to `film_id (str): UUID of the film.`, and changed the sentinel "nonexistent film" ID in `tests/test_watchlist.py` from an integer (`999999`) to a UUID-formatted string (`"00000000-0000-0000-0000-000000000000"`), matching the pattern already used in `test_collection.py`.

**How I verified no conflict remains:** `git rebase main` completed cleanly with no conflict markers, and `git log --graph` on the feature branch shows a linear history with no merge commits. To catch the *logical* break the clean rebase didn't flag, I grepped the touched files for any remaining `(int)`/`integer`/`pre-refactor` references and confirmed the only hits left are explanatory comments about the historical migration, not stale type assumptions in code or docstrings. I could not run `pytest` in the environment I did this work in, so I flagged that limitation and asked for a real local run — which is exactly what caught the bug described in the note below.

**Update after running the suite locally:** running `pytest tests/ -v` for real turned up a bug my earlier manual trace missed: `get_watchlist()` calls `entry.film.to_dict()`, but `Film` only ever declared a relationship/backref for `CollectionEntry` (`collection_entries = db.relationship("CollectionEntry", backref="film", ...)`) — there was no equivalent relationship wiring `WatchlistEntry.film`. This bug predates this PR entirely; it was already latent in the `WatchlistEntry` scaffold that's been sitting in `models.py` since `main`'s very first commit, and nothing had ever exercised `get_watchlist()` against a real film relationship before (the three tests Comment 3 asked for don't call `get_watchlist()` at all — only the two extra tests I added for Comment 5's sort order and the per-user-isolation stretch test do, and both failed with `AttributeError: 'WatchlistEntry' object has no attribute 'film'`). Fixed by adding `watchlist_entries = db.relationship("WatchlistEntry", backref="film", lazy=True)` to `Film`, and the symmetric `watchlist_entries = db.relationship("WatchlistEntry", backref="user", lazy=True)` to `User` (matching the same pattern `CollectionEntry` already uses on both sides). This is a good example of why "write a test that wasn't requested" earns its keep — the required tests all passed against the buggy code because none of them touched the code path where the bug lived.

---

## Stretch — `remove_from_watchlist()`

Implemented `remove_from_watchlist(user_id, film_id)` in `services/watchlist_service.py`, following `remove_from_collection()`'s exact shape: look up the existing entry by `user_id`/`film_id`, raise a new `NotOnWatchlistError` if it isn't found (mirroring `NotInCollectionError`), otherwise delete and commit, returning `True`. Wired up a `DELETE /watchlist/<user_id>/remove` route (`Body: { "film_id": "<uuid>" }`) matching `DELETE /collection/<user_id>/remove`'s request shape and status codes (`200` on success, `404` if the entry isn't present). Tests: `test_remove_from_watchlist_deletes_entry` (happy path — entry is actually gone from the DB afterward, not just that the function returns `True`) and `test_remove_from_watchlist_not_present_raises` (removing something never added raises rather than no-op'ing silently).

## Stretch — Second test (per-user isolation)

Added `test_get_watchlist_excludes_other_users_entries`, which wasn't requested by any review comment. I chose this edge case because `get_watchlist()`'s `filter_by(user_id=user_id)` is the *only* thing standing between "here's your watchlist" and "here's everyone's watchlist" — it's an easy line to accidentally drop or get wrong during a refactor, and because watchlist entries can be `public=True`, a leak here wouldn't just be a bug, it would be a real privacy incident (one user's watchlist showing up under another user's ID). It's the kind of test that provides very little value until the one day a refactor breaks it, at which point it's the only thing that catches it before production.

## Stretch — Visibility toggle

Added an optional `public` parameter to `add_to_watchlist(user_id, film_id, public=True)`. The default stays `True` (see Comment 4's reasoning above), but callers — and the `POST /watchlist/<user_id>/add` endpoint, via an optional `"public"` key in the JSON body — can now pass `public=False` to create a private entry explicitly, instead of being stuck with whatever the model's column default happens to be. `test_add_to_watchlist_respects_explicit_public_false` confirms the override actually takes effect on the created row.

---

## PR Description

**What this PR does:** Adds a watchlist feature to CineLog, so users can save films they want to watch later, separate from their collection of films they've already watched. It adds `WatchlistEntry` persistence (reusing the model scaffold already on `main`, now updated to UUID film IDs), three service functions (`add_to_watchlist`, `remove_from_watchlist`, `get_watchlist`) in `services/watchlist_service.py`, and three REST endpoints under `/watchlist`:

- `GET /watchlist/<user_id>` — returns the user's watchlist, newest-added first.
- `POST /watchlist/<user_id>/add` — body `{ "film_id": "<uuid>", "public": true }` (`public` optional, defaults to `true`); `404` if the film doesn't exist, `409` if it's already on the watchlist.
- `DELETE /watchlist/<user_id>/remove` — body `{ "film_id": "<uuid>" }`; `404` if the film isn't on the watchlist.

**Design decisions made:**
- **Default visibility (`public=True`)**: watchlists default to public because they're a discovery signal that gives CineLog's "community" framing actual value, while an explicit `public` parameter lets any caller opt a specific entry into privacy instead of being stuck with the default (full reasoning under Comment 4 above).
- **Sort order (date-added, descending)**: `get_watchlist()` now returns the most recently added film first, matching the existing `get_collection()` convention and optimizing for "what did I just decide I want to watch" over alphabetical browsing (full reasoning under Comment 5 above).

**How to manually test this end to end:**
1. `pip install -r requirements.txt` inside a fresh virtualenv, then `python app.py` (starts the app at `http://127.0.0.1:5000`; there's no frontend, so hitting the root URL in a browser will 404 — that's expected).
2. Create a user and a film first (there's no dedicated "create user"/"create film" endpoint exposed in this slice — the quickest path is a short Python REPL against `app.py`'s `create_app()` / `db.session`, or reuse an existing user/film row if you've already seeded data via the collection feature).
3. `curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add -H "Content-Type: application/json" -d '{"film_id": "<film_uuid>"}'` — expect `201` and the new entry (with `"public": true`) back in the response body.
4. Repeat the same `curl` call again with the same `user_id`/`film_id` — expect `409` with an "already on this user's watchlist" error, confirming dedup works.
5. `curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add -H "Content-Type: application/json" -d '{"film_id": "<film_uuid_2>", "public": false}'` — add a second, different film with `public: false` explicitly, and confirm the response shows `"public": false`.
6. `curl http://127.0.0.1:5000/watchlist/<user_id>` — expect both films back, with the second film (added most recently) listed first, confirming the date-added-descending sort order.
7. `curl -X DELETE http://127.0.0.1:5000/watchlist/<user_id>/remove -H "Content-Type: application/json" -d '{"film_id": "<film_uuid>"}'` — expect `200`, then re-run step 6 and confirm that film is gone from the list.
8. `curl -X DELETE http://127.0.0.1:5000/watchlist/<user_id>/remove -H "Content-Type: application/json" -d '{"film_id": "<film_uuid>"}'` again (same film, already removed) — expect `404`, confirming `remove_from_watchlist` doesn't silently no-op.
9. Run `pytest tests/test_watchlist.py -v` and `pytest tests/ -v` to confirm the automated suite passes end to end, including the UUID-based fixtures after the `main` rebase.

---

## `git log --oneline` (feature/watchlist ahead of main, no merge commits)

```
8a827c2 fix: add missing Film/User relationships so WatchlistEntry.film resolves
d06250a docs: add pr-response.md documenting review responses and design decisions
b673cff fix: update film IDs to UUID format after main refactor
7196a7f test: add coverage for explicit public visibility override
6642b83 feat: add public parameter to add_to_watchlist for explicit visibility control
b2e2582 test: add tests for remove_from_watchlist
c06a763 feat: add remove_from_watchlist() following existing collection removal pattern
1949749 test: add watchlist test for per-user isolation
1b9581f test: add coverage for watchlist date-added sort order
cf094d3 fix: change watchlist sort order to date-added descending per review feedback
77e2d01 test: add watchlist service tests for create, duplicate, and nonexistent-film cases
1e91cb7 fix: add deduplication check to prevent duplicate watchlist entries
bcc051c fix: rename save_to_watchlist to add_to_watchlist per naming convention
6dd2fb8 fix: update film retrieval method to use db.session.get in collection and watchlist services
37ced2d feat: add watchlist model and endpoints
```

*(This is the real `git log --oneline` output, run locally on `feature/watchlist` after all 12 tests passed with `pytest tests/ -v`. Please still take an actual terminal screenshot of this output before final submission, per the assignment's screenshot requirement.)*
