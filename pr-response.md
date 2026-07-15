# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used Claude throughout this project, mainly in three ways:

1. **Orientation before touching the review comments.** Before reading any of @dev-lead's comments, I had Claude walk me through `models.py`, `services/collection_service.py`, and `tests/test_collection.py` so I understood the existing patterns — the `verb_to_noun` naming convention, the custom exception style (`FilmNotFoundError`, `AlreadyInCollectionError`), the `UniqueConstraint` used for dedup at the DB level, and the fixture structure the tests use. This is also how I caught a bug that wasn't called out in the review: `get_watchlist()` calls `entry.film`, but `Film` had no relationship back to `WatchlistEntry`, so that line would throw `AttributeError` the moment the endpoint was hit with real data. I confirmed it myself by running a short script that added a watchlist entry and called `get_watchlist()` — it crashed exactly as predicted — before I fixed it.
2. **Stress-testing my Comment 4 and 5 arguments.** After I drafted my own positions, I asked Claude what a careful reviewer would push back on. For Comment 4, it pointed out that my draft acknowledged the privacy tradeoff of `public=True` but didn't do anything about it — that's what led me to add the explicit `public` parameter as a concrete mitigation instead of just noting the risk and moving on. For Comment 5, it raised the counterargument that alphabetical order is better for scanning a long list to find one specific title. My final response engages with that directly (see below) instead of ignoring it.
3. **Sanity-checking my commit messages** before finalizing, by giving Claude my `git log --oneline` output and asking whether every message followed conventional-commit format and whether any commit bundled more than one logical change. It flagged the one inherited commit with the message "added watchlist model and endpoint fixed a bug more changes," which I reworded during my interactive rebase.

I did not ask AI to write the Comment 4 or 5 arguments themselves — I wrote my own reasoning first, grounded in what I actually found reading this codebase, and only used AI afterward to poke holes in it. Every code change was verified by running the actual test suite and, for the rebase and the endpoints, by manually exercising them — I didn't take an AI explanation as correct until I'd seen the code (or the terminal) confirm it.

---

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`, and updated both call sites in `routes/watchlist/watchlist.py` (the import line and the call inside `add_film()`). This brings the watchlist service in line with `CONTRIBUTING.md`'s documented `verb_to_noun` pattern, which lists `add_to_collection()` as the model to follow.

**How I verified:** I searched the whole project for `save_to_watchlist` before making the change to find every call site, then searched again afterward to confirm zero references remained. Ran the full test suite after — all passing, no regressions.

## Comment 2 — Deduplication

**What I did:** Followed `add_to_collection()`'s pattern at every layer it uses, not just the service function:
- Added an `AlreadyOnWatchlistError` exception (named to match `AlreadyInCollectionError`).
- Added a query-then-raise check inside `add_to_watchlist()` before inserting a new entry.
- Added a `UniqueConstraint("user_id", "film_id", name="unique_user_film_watchlist")` to `WatchlistEntry` in `models.py`, mirroring `CollectionEntry`'s `unique_user_film_collection` constraint, so the database itself enforces this even if some future code path skips the service layer.
- Wrapped the route's call to `add_to_watchlist()` in a `try/except` returning 409 for duplicates and 404 for a missing film. The route previously had no exception handling at all — even the pre-existing `FilmNotFoundError` case would have surfaced as an unhandled 500. Following the collection route's pattern fixed both problems in the same change.

**How I verified:** Called `add_to_watchlist()` twice with the same user/film in a quick script and confirmed the second call raised `AlreadyOnWatchlistError`. Full suite passed after.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py`, using the exact fixture structure from `tests/test_collection.py` (`app`, `sample_user`, `sample_film`), and wrote `test_add_to_watchlist_nonexistent_film_raises`, modeled directly on `test_add_to_collection_nonexistent_film_raises` — asserting `pytest.raises(FilmNotFoundError)` for a fake ID rather than a raw database error.

**How I verified:** Ran `pytest tests/test_watchlist.py -v` on its own first, then the full suite, to confirm the new file didn't break anything already passing.

---

## Bug found during orientation (not part of the review)

While reading the code before touching any comments, I noticed `get_watchlist()` accesses `entry.film`, but `WatchlistEntry` had no relationship declared to `Film` anywhere — `CollectionEntry` gets that access via `Film.collection_entries`, and there was no equivalent line for the watchlist. I confirmed this was a real bug (not just a misread) by running a short script: creating a user and film, adding a watchlist entry, then calling `get_watchlist()` — it threw `AttributeError: 'WatchlistEntry' object has no attribute 'film'`. I fixed it by adding `watchlist_entries = db.relationship("WatchlistEntry", backref="film", lazy=True)` to the `Film` class, mirroring the existing `collection_entries` relationship, and re-ran the same script to confirm it now returned the expected film dict.

## Comment 4 — Default visibility

**My position:** Keep `public=True` as the default, but make it a documented, deliberate choice — and pair it with an explicit `public` parameter on the add endpoint so nobody has to rely on the default silently.

**Reasoning:** I looked at how the rest of the app already treats user data before deciding this. `CollectionEntry` — a record of what someone has actually watched and rated — has no privacy flag at all, and it's implicitly visible: `GET /collection/<user_id>` takes any user ID with no ownership check. So the app's existing behavior already treats user activity as social by default. Against that backdrop, a watchlist is honestly the least sensitive list on the platform — it's just an intent to watch something, not a record of what someone watched or how they rated it. If I made the least sensitive list private by default while the more revealing collection stays open, that would be inconsistent for no real reason. There's also a practical argument: most people never touch default settings, so if watchlists defaulted to private, the community-discovery angle of the app — the whole reason a "community film tracker" is more useful than a personal notes app — would quietly turn off for almost everyone.

**Tradeoff acknowledged:** The real cost here is that someone might assume "my list" means "private by default" and be surprised their watchlist is visible. That's a legitimate concern and I didn't want to just wave it off. So instead of only writing this justification down, I actually built a mitigation into the PR: `add_to_watchlist()` now takes an explicit `public` parameter, and the `POST /watchlist/<user_id>/add` endpoint accepts an optional `"public"` field in the request body. That means a client can offer a visibility toggle at the moment someone adds a film, rather than making them dig through account settings after the fact to notice their list was public the whole time.

## Comment 5 — Sort order

**My position:** I agree with the maintainer — I implemented date-added order, newest first.

**Reasoning:** Two things convinced me. First, consistency: `get_collection()` already returns entries ordered by `date_added.desc()`, and there's an existing test (`test_get_collection_returns_newest_first`) locking that behavior in. If I left the watchlist sorted alphabetically, the app's two main lists would order themselves by completely different rules, which is the kind of small inconsistency that's annoying to notice and easy to avoid. Second, usage: a watchlist is a queue of things you intend to watch, and the item you're most likely to care about is the one you just added — not wherever it happens to fall alphabetically.

**Engagement with the reviewer's point:** The maintainer's stated reason — "most users want to see what they added recently" — matches both of the points above, so I'm not just deferring to seniority here, I checked it against how the rest of the app already behaves and it holds up. The honest counterargument, which I think about as the "long list" problem: if someone has 60 films on their watchlist and is trying to find one specific title, alphabetical is easier to scan than recency order. But I think that's a filtering problem, not a default-sort problem — `routes/films.py` already supports `?genre=` and `?year=` query params for exactly this kind of lookup, so a future `?sort=title` param on the watchlist endpoint would solve the findability case without giving up the recency default for everyone else. I also wrote `test_get_watchlist_returns_newest_first`, which mirrors `test_get_collection_returns_newest_first`, so this decision is pinned by a test the same way the collection's is.

## Comment 6 — Rebase

**What conflicted:** After running `git fetch origin` and `git rebase origin/main`, the rebase stopped on my deduplication commit with a conflict in `models.py`. The reason: main's UUID refactor rewrote `models.py` so `Film.id` and `CollectionEntry.film_id` are UUID strings, and main's version of the file has no `WatchlistEntry` class at all (that class only ever existed on my branch). My commit had modified the `WatchlistEntry` block, so git couldn't reconcile "this class doesn't exist here" with "this class was edited there," and presented the conflict with an empty side and my full class as the incoming side.

**How I resolved it:** I kept my `WatchlistEntry` class as-is for the conflict resolution itself (removing the `<<<<<<<`/`=======`/`>>>>>>>` markers), without touching its `film_id` column type yet — I wanted the actual UUID migration to be its own separate, visible commit rather than something buried inside a conflict resolution. Once the rebase finished, I made a dedicated follow-up commit that changed `WatchlistEntry.film_id` from `db.Integer` to `db.String(36)` to match `CollectionEntry`, updated the docstring in `add_to_watchlist()` from `film_id (int)` to `film_id (str): UUID of the film`, and updated my test's fake ID from an integer (`999999`) to a fake UUID string, matching the style `test_collection.py` uses for its nonexistent-film test.

**How I verified no conflict remains:** I searched `models.py` for conflict markers after resolving (`<<<<<<<`, `=======`, `>>>>>>>`) and got zero hits. I also searched for any remaining `db.Integer` columns tied to `film_id` and found only the unrelated `year` and `rating` fields, which are correctly integers. I ran `git log --merges --oneline origin/main..HEAD`, which returned nothing — confirming a fully linear history with no merge commits, satisfying `CONTRIBUTING.md`'s requirement. And I ran the full test suite after the rebase and after the UUID fix — all passing both times.

---

## Stretch feature 1 — `remove_from_watchlist()`

I implemented `remove_from_watchlist(user_id, film_id)` following `remove_from_collection()`'s shape exactly: a new `NotOnWatchlistError` exception (mirroring `NotInCollectionError`), a lookup-then-raise-if-missing check, and delete-and-commit returning `True` on success. I added a matching `DELETE /watchlist/<user_id>/remove` route with the same error-handling shape as the collection route (400 for a missing `film_id`, 404 if the film isn't on the list, 200 on success), plus two tests: one confirming the entry is actually gone from the database after removal, one confirming `NotOnWatchlistError` is raised when there's nothing to remove.

## Stretch feature 2 — Second test

I added `test_get_watchlist_returns_newest_first` as my extra test (covered in detail under Comment 5). I picked this case specifically because it does two things at once: it locks in the Comment 5 sort-order decision so it can't silently regress later, and it's the only test in the suite that exercises `get_watchlist()`'s full serialization path through `entry.film.to_dict()` — meaning it also would have caught the missing-relationship bug I found during orientation, if that fix hadn't already landed.

## Stretch feature 3 — Explicit `public` parameter

I added a `public` keyword argument (default `True`) to `add_to_watchlist()`, and updated the add endpoint to read an optional `"public"` field from the request body via `data.get("public", True)`. This is the concrete mitigation I mentioned in my Comment 4 response — callers aren't stuck with the default, they can set visibility explicitly at add-time. I added a test confirming that passing `public=False` is respected on the resulting entry.

---

## PR Description

### What this feature does

Adds a watchlist to CineLog. Users can save films they intend to watch, view their watchlist sorted newest-first, and remove films from it. The service layer (`services/watchlist_service.py`) exposes `add_to_watchlist()`, `get_watchlist()`, and `remove_from_watchlist()`, following the same naming, exception, and deduplication conventions as the existing collection service. Endpoints: `POST /watchlist/<user_id>/add`, `GET /watchlist/<user_id>`, `DELETE /watchlist/<user_id>/remove`.

### Design decisions

1. **Default visibility — `public=True`.** The rest of the app already treats user activity as social (collections have no privacy flag and are openly readable), and a watchlist is the least sensitive list on the platform — it's intent, not history. Defaulting it to private while the more revealing collection stays open would be inconsistent, and a private default would quietly cut off discovery for the majority of users who never touch settings. I mitigated the real privacy tradeoff with an explicit `public` parameter on the add endpoint. Full reasoning under Comment 4 above.
2. **Sort order — newest first by `date_added`.** This matches `get_collection()`'s existing behavior and fits how people actually use a watchlist — as a queue, not an alphabetized reference list. The ordering is pinned by a test. Full reasoning under Comment 5 above.

### How to manually test

1. Set up the environment: `python -m venv .venv`, activate it, `pip install -r requirements.txt`.
2. Start the app with `python app.py`.
3. Seed a user and a film (I did this with a short Python snippet using `create_app()` and the `User`/`Film` models directly — grab the printed UUIDs).
4. Add a film to the watchlist:
   `POST /watchlist/<user_id>/add` with body `{"film_id": "<film_uuid>"}` → expect **201** with `"public": true` in the response.
5. Try adding the same film again → expect **409**, "already on this user's watchlist."
6. Try adding a made-up film ID → expect **404**.
7. View the watchlist: `GET /watchlist/<user_id>` → expect **200** with the film listed.
8. Remove it: `DELETE /watchlist/<user_id>/remove` with `{"film_id": "<film_uuid>"}` → expect **200**. Repeating the same call → expect **404**.
9. Add again with `{"film_id": "<film_uuid>", "public": false}` → expect **201** with `"public": false`.
10. Run the full suite: `pytest tests/ -v` → all 9 tests should pass.

---

## Final commit history

Screenshot of `git log --oneline` on `feature/watchlist`, taken after my interactive rebase to clean up commit messages:

![git log screenshot](screenshots/git-log.png)