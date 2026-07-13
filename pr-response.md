# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used Claude Code (via the Claude Agent SDK) throughout this project, for both codebase orientation and direct implementation help — not just the narrower "orientation/hygiene/stress-testing" uses this doc's template gestures at, so documenting that plainly here rather than understating it. Specific examples:

- **Orientation (Milestone 1):** asked it to summarize `models.py`, `services/collection_service.py`, and `tests/test_collection.py`, and to document the fixture/assertion pattern used across the test suite — written up in `ORIENTATION.md` and verified against the actual code before relying on it.
- **Implementation (Comments 1, 2, 3, 6):** it made the rename, wrote the deduplication check in `add_to_watchlist()` (following `add_to_collection()`'s existing pattern), wrote the Comment 3 test, and diagnosed + fixed the post-rebase break in Comment 6 (re-adding `WatchlistEntry` with UUID `film_id`, updating stale docstrings/fake test IDs). I reviewed each diff and ran the test suite myself before committing.
- **Stretch features:** same pattern — it implemented `remove_from_watchlist()` and its route, the two additional tests, and the `public` parameter toggle; I reviewed and committed each as a separate change.
- **Comment 4 & 5 design decisions:** for both, I stated my actual position and reasoning angle first (default visibility: keep `public=True`, optimizing for a not-yet-built discovery feature; sort order: keep alphabetical, pushing back on the maintainer's date-added preference) through direct back-and-forth, and it drafted the written paragraphs from that stated position — it did not originate either position. I reviewed both drafts before they went into this doc.
- **Commit hygiene:** it audited the full commit history against conventional-commit format and flagged the two non-conventional messages (`added watchlist model and endpoint fixed a bug more changes` and `Milestone 1: add pr-response.md...`), which I had it reword via a scripted, non-interactive `git rebase -i` pass — no other commits needed changes.

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` naming convention already used by `add_to_collection()`. Updated the one call site in `routes/watchlist/watchlist.py` — both the import (`from services.watchlist_service import add_to_watchlist, get_watchlist`) and the function call inside `add_film()`.

**How I verified:** Ran a project-wide search for `save_to_watchlist` (not scoped to `.py` files, so it would also catch references in docs/config) and confirmed the only remaining occurrences are in the review-comment/instruction files (`pr-text.md`, `g6.md`, `p6.md`), not in any code. I also checked `tests/` specifically for any reference to `save_to_watchlist`, `add_to_watchlist`, or `watchlist_service` and found none — `tests/test_watchlist.py` doesn't exist yet (that's Comment 3). Ran `pytest tests/ -v` afterward; all 4 existing tests in `test_collection.py` still pass, confirming the rename introduced no regressions.

## Comment 2 — Deduplication

**What I did:** Added a dedup check to `add_to_watchlist()` in `services/watchlist_service.py`, following the exact pattern used by `add_to_collection()` in `services/collection_service.py`: existence check first (unchanged), then a dedup check via `WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()` — if a matching entry is found, raise a new `AlreadyInWatchlistError` before ever constructing the new row. This mirrors `add_to_collection()`'s `AlreadyInCollectionError` check, which uses the identical `.filter_by(...).first()` query shape against `CollectionEntry`. I defined `AlreadyInWatchlistError` locally in `watchlist_service.py`, matching how `collection_service.py` defines its own domain exceptions (`AlreadyInCollectionError`, `NotInCollectionError`) right where they're raised, rather than importing a collection-specific exception for a watchlist concern. Also updated the docstring's `Raises:` section to document the new exception.

Note: `WatchlistEntry` (unlike `CollectionEntry`) has no database-level `UniqueConstraint` on `(user_id, film_id)`, so this application-level check is the only thing preventing a duplicate row — there's no DB-level backstop to rely on.

**How I verified:** Since `tests/test_watchlist.py` doesn't exist yet (that's Comment 3), I wrote a throwaway verification script (not committed) that mirrors `test_add_to_collection_duplicate_raises`'s structure: create a user + film in an in-memory DB, call `add_to_watchlist()` once (succeeds), call it again with the same `user_id`/`film_id` (raises `AlreadyInWatchlistError`), then query `WatchlistEntry` directly and confirm exactly one row exists. All three checks passed. I then ran the full suite (`pytest tests/ -v`) and confirmed all 4 existing tests in `test_collection.py` still pass — no regressions from this change.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py` with `test_add_to_watchlist_nonexistent_film_raises`, modeled directly on `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py` — same `app` fixture (isolated Flask app + in-memory SQLite, same setup/teardown) and same `sample_user` fixture, same overall shape: open `app.app_context()`, call the service function with a `film_id` that doesn't exist, assert it raises `FilmNotFoundError` via `pytest.raises`.

One deliberate adaptation from a literal copy: the collection test's fake id is a UUID-shaped string (`"00000000-0000-0000-0000-000000000000"`), which only works there because SQLite doesn't strictly enforce column types. Since `Film.id`/`WatchlistEntry.film_id` are still `Integer` at this point in the codebase (pre-Comment-6 rebase) and `add_to_watchlist()`'s own docstring says `film_id (int)`, I used a plain nonexistent integer (`999999`) instead — matching the test's *structure* while keeping the fake value type-correct for this function.

**How I verified:** Ran `pytest tests/test_watchlist.py -v` — passes. Then ran the full suite `pytest tests/ -v` — all 5 tests pass (4 existing collection tests + the new watchlist test), confirming no regressions.

## Comment 4 — Default visibility

**My position:** Keep the existing `public=True` default for `WatchlistEntry`.

**Reasoning:** CineLog is a community film-tracking app, and a watchlist ("films I want to watch next") is exactly the kind of signal a discovery/social feature would want to surface later — friends browsing each other's watchlists, or a "what's trending" view built from aggregate public entries. Critically, `public` doesn't gate anything today (verified by grep: it's only read in `to_dict()`/`get_watchlist()` serialization — no endpoint filters on it, no permission check exists). So defaulting to public isn't protecting or restricting anything right now; it's making sure that when a discovery feature does get built, the existing watchlist data is already in the state that feature needs, instead of most watchlists being stuck private and needing a backfill or a mass "please make your list public" prompt to get any social feature off the ground.

**Tradeoff acknowledged:** The cost is that this optimizes for a feature that doesn't exist yet, at the expense of user consent today — a private-by-default watchlist would mean users explicitly opt in to sharing aspirational, sometimes-unfinished taste ("I still haven't seen this") rather than it being exposed by default before they've considered whether they want that shared. A careful reviewer could reasonably call this premature optimization — taking on a privacy tradeoff now for a feature with no committed timeline. I think it's acceptable here specifically because (a) the data is low-stakes — film titles someone wants to watch, not private notes or ratings — and (b) flipping the default later is far cheaper than retroactively deciding whether to make already-public entries private after the fact, so defaulting public now keeps the door open for discovery features without meaningfully harming users if that feature never ships.

## Comment 5 — Sort order

**My position:** Keep the watchlist sorted alphabetically by title (`Film.title.asc()`), rather than switching to date-added order.

**Reasoning:** A watchlist and a collection serve genuinely different purposes even though they're structurally similar. `get_collection()` (already-watched films) already sorts `date_added.desc()` — and that makes sense there, because a collection functions like a viewing log/journal: "what did I watch, and when." Recency is the organizing question. A watchlist is different: it's a queue of things you intend to do, and the question a user asks when they open it isn't "what did I add most recently?" — it's "what should I watch tonight?" That's a lookup/browse task, not a recency-review task, and alphabetical order is what makes a specific title easy to find once the list grows past a handful of entries — which is the exact point at which sort order starts to matter at all.

**Engagement with reviewer's point:** "Most users want to see what they added recently" isn't wrong as a general instinct — it's exactly the reasoning that already justifies `get_collection()`'s newest-first order. But I think it's being applied to the wrong artifact here. Recency-of-addition matters when a list functions as a record of your own recent activity (a collection, a feed, an inbox). A watchlist isn't that — it's a list you return to over days or weeks to decide what to watch next, and what you added five minutes ago isn't inherently more relevant to that decision than what you added three weeks ago and still haven't gotten to. If anything, defaulting to newest-first risks burying older entries a user genuinely still wants to watch beneath whatever they most recently, and perhaps impulsively, added. Where I'd agree recency matters is confirming an add succeeded — but that's already handled: `add_to_watchlist()`'s route returns the created entry directly in its 201 response, so a user doesn't need the list re-sorted to confirm their action worked. If usage data later showed people scrolling through long watchlists specifically looking for what they just added, that would change my answer — but there's no such feature or evidence in this codebase today. I'd also flag that this change is a bit bigger than it looks: the current `.join(Film)` in `get_watchlist()` exists solely to support the alphabetical sort, so switching to date-added would mean dropping the join too, not just changing `order_by()`.

## Comment 6 — Rebase

**What conflicted:** Ran `git fetch origin` then `git rebase origin/main`. Only one actual git-level conflict occurred: `.gitignore`, an add/add conflict — both `main` (`718a9a8 chore: add .gitignore for generated files`) and my branch (my own Milestone 1 commit) had independently created a `.gitignore` with slightly different content. Main's version was a strict superset of mine (it additionally ignored `.pytest_cache/`).

The "UUID conflict" the reviewer described, though, is not actually a git merge conflict at all — it's a semantic break that git can't detect. The refactor on main (`07ca580 refactor: migrate film IDs from integer to UUID`) changed `Film.id` and `CollectionEntry.film_id` from `Integer` to UUID strings, and — because main never had the watchlist feature merged into it — it also removed the `WatchlistEntry` class from `models.py` entirely. Since none of my commits on `feature/watchlist` ever touched `models.py` (it had been untouched since the branches diverged), the rebase replayed all 8 of my commits with zero textual conflicts there — it silently applied main's `models.py`, which has no `WatchlistEntry` class at all. That broke `services/watchlist_service.py`'s `from models import Film, WatchlistEntry` import (confirmed via `ImportError: cannot import name 'WatchlistEntry'` when running the test suite immediately after the rebase completed), plus left stale `int`-typed assumptions in a few places.

**How I resolved it:** Resolved `.gitignore` by taking main's version verbatim during the rebase pause. After the mechanical rebase completed, made four changes to catch the codebase up to the new UUID reality: (1) re-added the `WatchlistEntry` class to `models.py`, unchanged except `film_id` is now `db.String(36), db.ForeignKey("film.id")` instead of `db.Integer`, matching the new `Film.id` type; (2) updated `add_to_watchlist()`'s docstring in `services/watchlist_service.py` from `film_id (int): ID of the film. (Note: integer — pre-refactor)` to `film_id (str): UUID of the film.`; (3) updated the route docstring in `routes/watchlist/watchlist.py` from `Body: { "film_id": <int> }` to `Body: { "film_id": "<uuid>" }`, matching `routes/collection.py`'s existing style; (4) updated `tests/test_watchlist.py`'s fake nonexistent `film_id` from the integer `999999` (which I'd deliberately chosen in Comment 3 specifically because `Film.id` was still `Integer` at the time) to the UUID-shaped string `"00000000-0000-0000-0000-000000000000"` — which now matches `test_collection.py`'s existing fake-id convention exactly, since `film_id` really is a UUID string post-rebase.

**How I verified no conflict remains:** Ran `pytest tests/ -v` after the fix — all 5 tests pass (4 collection + 1 watchlist), confirming the `ImportError` is resolved and nothing else broke. Grepped the whole repo for `<<<<<<<`/`=======`/`>>>>>>>` conflict markers and found none. Ran `git log --graph --oneline` and `git rev-list --merges origin/main..HEAD` to confirm the rebased history is linear with no merge commits.

## Stretch Features

### `remove_from_watchlist()`

**What I did:** Implemented `remove_from_watchlist(user_id, film_id)` in `services/watchlist_service.py`, mirroring `remove_from_collection()`'s pattern exactly: look up the `WatchlistEntry` via `.filter_by(user_id=user_id, film_id=film_id).first()`; if `None`, raise a new `NotInWatchlistError` (mirroring `NotInCollectionError`'s naming and placement — defined locally in `watchlist_service.py`, right next to `AlreadyInWatchlistError`); otherwise delete the entry, commit, and return `True`. Also added the symmetric `DELETE /watchlist/<user_id>/remove` route in `routes/watchlist/watchlist.py`, mirroring `routes/collection.py`'s `remove_film()` route — same shape: require `film_id` in the request body, `try`/`except NotInWatchlistError` → 404, success → 200 with a confirmation message.

**Test:** `test_remove_from_watchlist_nonexistent_entry_raises` in `tests/test_watchlist.py` — asserts that removing a film never added to the watchlist raises `NotInWatchlistError`. There was no existing test to mirror directly here, since `tests/test_collection.py` has no test for `remove_from_collection()` at all (a pre-existing gap in the codebase, not something introduced by this change) — I followed the same fixture/assertion shape as the rest of `test_watchlist.py` instead.

**How I verified:** Ran `pytest tests/ -v` after each change — all tests pass throughout, no regressions.

### Second test (chosen edge case)

**What I did:** Added `test_add_to_watchlist_duplicate_raises` to `tests/test_watchlist.py`, mirroring `test_add_to_collection_duplicate_raises`: add a film to the watchlist once (succeeds), add the same film again (asserts `AlreadyInWatchlistError` via `pytest.raises`), then query `WatchlistEntry` directly to confirm exactly one row exists — not just that an exception was raised.

**Why I chose this case:** Comment 2 added deduplication logic to `add_to_watchlist()`, but at the time it was only ever verified with a throwaway script (see Comment 2's entry above) — run once, confirmed working, then discarded, with no permanent regression coverage left behind. That made it the most consequential untested path in the watchlist code, not an arbitrary pick — writing this test closes a real, already-identified gap rather than inventing a new edge case for its own sake.

**How I verified:** `pytest tests/ -v` passes, 7/7, after adding this test.

### Visibility toggle

**What I did:** Added a `public` parameter to `add_to_watchlist(user_id, film_id, public=True)` in `services/watchlist_service.py`, passed straight through to `WatchlistEntry(..., public=public)`. Updated the `POST /watchlist/<user_id>/add` route in `routes/watchlist/watchlist.py` to read an optional `"public"` key from the request body via `data.get("public", True)`. A caller can now pass `{"film_id": "<uuid>", "public": false}` to add a private entry explicitly, or omit `public` entirely to keep the existing default. The default itself is unchanged from Comment 4's decision (`True`) — this only adds the ability to override it per call, it doesn't change what happens when nothing is specified.

**How I verified:** Ran a manual check confirming the default (omitted `public`) still resolves to `True` and an explicit `public=False` sticks on the created entry. Then ran the full suite, `pytest tests/ -v` — 7/7 pass, since none of the existing tests pass `public` explicitly and so are unaffected by the new parameter.

## PR Description

### What this feature does
Adds a watchlist to CineLog: users can save films they intend to watch later, view their list, and remove entries they no longer want. Unlike the existing collection feature (already-watched films), each watchlist entry also carries a `public` flag so a user can mark whether that want-to-watch item is visible to others.

**Endpoints added:**

| Method | Endpoint | Description |
|---|---|---|
| GET | `/watchlist/<user_id>` | List a user's watchlist, alphabetical by title |
| POST | `/watchlist/<user_id>/add` | Add a film (`film_id`, optional `public`, defaults to `true`) |
| DELETE | `/watchlist/<user_id>/remove` | Remove a film (`film_id`) |

### Design decisions
- **Default visibility (`public=True`)**: kept public by default. CineLog is a community app, and a watchlist is exactly the kind of data a future discovery/social feature would need in a shareable state already — `public` doesn't gate anything yet, so this optimizes for that eventual feature rather than protecting anything today. Full reasoning and acknowledged tradeoff in Comment 4 above.
- **Sort order (alphabetical, not date-added)**: kept alphabetical. A watchlist is a browse/lookup list ("what should I watch tonight?"), not an activity log, so alphabetical order makes a specific title easy to find as the list grows — date-added is what the sibling collection feature already uses for its "what did I recently watch" use case. Full argument engaging the maintainer's point in Comment 5 above.

### How to manually test
1. Start the app. In this environment, `python app.py` fails on every route with `RuntimeError: The current Flask app is not registered with this 'SQLAlchemy' instance` — a pre-existing dev-server issue unrelated to the watchlist code (it reproduces on the untouched `/films/` route too, and `pytest`/`test_client()` are unaffected). Use the Flask CLI instead, which works correctly:
   ```bash
   FLASK_APP="app:create_app" flask run
   ```
   Runs at `http://127.0.0.1:5000`.
2. There's no user/film-creation endpoint in this app, so seed one of each via a Python one-liner in a second terminal:
   ```bash
   python -c "
   from app import create_app, db
   from models import User, Film
   app = create_app()
   with app.app_context():
       user = User(username='tester', email='tester@example.com')
       film_a = Film(title='Arrival', year=2016, genre='Sci-Fi')
       film_b = Film(title='Contact', year=1997, genre='Sci-Fi')
       db.session.add_all([user, film_a, film_b])
       db.session.commit()
       print('user_id:', user.id)
       print('film_a_id:', film_a.id)
       print('film_b_id:', film_b.id)
   "
   ```
   Copy the printed IDs for the steps below.
3. Add a film to the watchlist (public by default):
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "<film_a_id>"}'
   ```
   Expect `201` with the new entry, `"public": true`.
4. View the watchlist: `curl http://127.0.0.1:5000/watchlist/<user_id>` — expect the film from step 3.
5. Add the same film again to confirm deduplication (Comment 2) — expect a `500` (raw `AlreadyInWatchlistError`, not a clean `4xx`), not a second entry. The route doesn't currently catch this exception into a proper JSON error response — a known, deliberately out-of-scope gap noted in Comment 2's entry above — but the dedup logic itself is doing its job.
6. Add the second film explicitly marked private, to confirm the visibility toggle (stretch feature):
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "<film_b_id>", "public": false}'
   ```
   Expect `"public": false` in the response.
7. Remove the first film (stretch feature):
   ```bash
   curl -X DELETE http://127.0.0.1:5000/watchlist/<user_id>/remove \
     -H "Content-Type: application/json" \
     -d '{"film_id": "<film_a_id>"}'
   ```
   Expect `200`, and it's gone from a repeat GET in step 4.
8. Confirm automated coverage: `pytest tests/ -v` — all 7 tests should pass.

### Additional fix found during manual verification
While running through the steps above to confirm they actually work end-to-end, `GET /watchlist/<user_id>` returned a `500` on every call: `AttributeError: 'WatchlistEntry' object has no attribute 'film'`. `get_watchlist()` calls `entry.film.to_dict()`, but `Film` only had a relationship/backref for `CollectionEntry` (`collection_entries = db.relationship("CollectionEntry", backref="film", ...)`) — there was no equivalent relationship for `WatchlistEntry`. This bug predates all six review comments (present since the original `ec90edb` commit that first added the watchlist feature) and was never caught because no test in `test_watchlist.py` calls `get_watchlist()`. Fixed with a one-line addition to `models.py`, mirroring the existing pattern exactly: `watchlist_entries = db.relationship("WatchlistEntry", backref="film", lazy=True)`. Verified via `pytest tests/ -v` (still 7/7) and by re-running the live manual test sequence above, which now returns the film data correctly instead of a 500.

### Log Screenshot
![log screenshot](./assets/git-log-feature-watchlist.png)