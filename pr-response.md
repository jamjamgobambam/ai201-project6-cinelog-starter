# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` and updated every reference I could find. Before editing, I ran a project-wide search for `save_to_watchlist` across the entire repo. That turned up exactly three occurrences in two files:
- `services/watchlist_service.py` — the function definition
- `routes/watchlist/watchlist.py` — the import on line 8 and the call site on line 32

I updated all three, then ran the same search again to confirm zero remaining matches. No other files (tests, docs, or other routes) referenced the old name.

**How I verified:**
After the rename, a second project-wide search for `save_to_watchlist` returned no results. I then ran the full test suite (`pytest tests/ -v`) — all 4 existing collection tests still passed, confirming the rename did not break anything. Committed separately as `afdc715`.

## Comment 2 — Deduplication
**What I did:**
Read `add_to_collection()` in `services/collection_service.py` and followed the same pattern in `add_to_watchlist()`:
1. Added an `AlreadyInWatchlistError` exception class (mirroring `AlreadyInCollectionError`)
2. Before creating a new entry, queried for an existing `WatchlistEntry` with the same `user_id` and `film_id` via `WatchlistEntry.query.filter_by(...).first()`
3. Raised `AlreadyInWatchlistError` with a descriptive message if a duplicate was found
4. Updated the function docstring to document the new exception

The check sits between the film-existence validation and the `db.session.add()` call — the same placement as in `add_to_collection()`.

**How I verified:**
I compared my implementation side-by-side with `add_to_collection()` to confirm the structure matched: custom exception class, `filter_by` query, early raise, then create-and-commit. After committing (`e1a197b`), I ran `pytest tests/ -v` — all tests still passed with no regressions. The collection equivalent `test_add_to_collection_duplicate_raises` in `tests/test_collection.py` is the behavioral model for this logic (add once, attempt again, assert the error is raised and only one entry exists). A dedicated watchlist duplicate test was not requested in this comment but could be added following that same test as a template.

## Comment 3 — Missing test
**What I did:**
Created `tests/test_watchlist.py` using `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py` as the model. I copied the same fixture structure (`app`, `sample_user`, `sample_film`) and the same test shape: enter an app context, use a fake `film_id` that does not exist in the database, and assert that `pytest.raises(FilmNotFoundError)` fires. The one adaptation: watchlist `film_id` is an integer on this branch (per `models.py`), so I used `fake_film_id = 99999` instead of the UUID string the collection test uses.

**How I verified:**
Ran the new test in isolation:
```
pytest tests/test_watchlist.py -v
```
Result: `test_add_to_watchlist_nonexistent_film_raises PASSED`. Then ran the full suite (`pytest tests/ -v`) — 5 tests passed (4 collection + 1 watchlist). Committed as `0eba3af`.

## Comment 4 — Default visibility
**My position:**
I am keeping `public=True` as the default on `WatchlistEntry`. New watchlist entries should be visible to other users unless the owner explicitly marks them private.

**Reasoning:**
CineLog is described as a community film tracking app — its core value is not just personal logging, but sharing taste and discovery with other people. A watchlist is a forward-looking signal ("I want to see this"), which is exactly the kind of information that fuels community interaction: friends can recommend related films, notice overlapping interests, or coordinate a group viewing. Defaulting to public optimizes for that social discovery loop on day one, without requiring users to hunt for a privacy toggle before their list becomes useful to anyone else.

This choice is also consistent with how the rest of the app already treats user film data. `GET /collection/<user_id>` returns a user's full collection with no per-entry privacy field — watched films are assumed shareable. Adding a `public` flag on watchlist entries introduces a granularity collections do not have, which already gives watchlist *more* privacy control than collections, not less. Defaulting watchlist entries to public means the new field is doing meaningful work (allowing opt-out) rather than gating basic community functionality behind an opt-in.

From a product behavior standpoint, `public=True` reduces friction for the most likely first-time flow: a user adds a few films they are excited about and another user browsing their profile can immediately see what is coming up. If the default were private, most new users would produce invisible watchlists until they discovered and changed the setting — weakening the community features the app is built around.

**Tradeoff acknowledged:**
The alternative — `public=False` by default — follows the privacy-by-default principle that many users (and reviewers) rightly expect. Watchlist intent can feel more personal than a completed log: it may include films someone is merely curious about, guilty pleasures, or titles they are not ready to broadcast. A user who does not read schema defaults or UI copy could be surprised to learn their planned viewing is exposed. Defaulting private would protect those users out of the box and shift the burden to explicit opt-in sharing, which is the safer default when visibility has real social consequences.

I accept that tradeoff consciously. I am choosing discoverability over caution because CineLog's positioning is community-first and the `public` column already provides an escape hatch for users who want a private queue. If we later add a user-level "default watchlist visibility" preference, that would address the strongest privacy concern without abandoning the social default for users who want it.

## Comment 5 — Sort order
**My position:**
Change `get_watchlist()` to sort by `date_added` descending (newest first), matching `get_collection()`. I would update `.order_by(Film.title.asc())` to `.order_by(WatchlistEntry.date_added.desc())` in `services/watchlist_service.py`.

**Reasoning:**
A user's watchlist and collection are sibling features — both are personal, time-ordered lists tied to a `user_id`, both expose `date_added` in every returned item, and both are fetched through parallel `GET /<user_id>` endpoints. When two endpoints share that shape, diverging sort orders forces API consumers to remember an arbitrary rule: "collection is recency-ordered, watchlist is alphabetical." That inconsistency has no user-facing benefit and makes client code harder to write (different sort assumptions for otherwise similar list views).

Newest-first also matches how people actually use a watchlist in practice. It is a living queue: the film you added five minutes ago is more immediately relevant than one you bookmarked six months ago. Surfacing recent additions at the top answers the natural question "what did I just save?" — the same question `get_collection()` answers for "what did I just log?" Alphabetical order optimizes for lookup ("where is *Dune* in my list?"), which is a valid concern, but search and filtering are better solved at the client or with a dedicated query parameter than by making recency-based browsing the secondary experience on a personal list endpoint.

I also looked at where alphabetical sorting already exists in the codebase: `GET /films/` in `routes/films.py` sorts the full film catalog by title. That is a different context — browsing a shared, static catalog where scanability across hundreds of unrelated titles matters. A personal watchlist is not a catalog browse; it is a user-curated timeline of intent. The films endpoint's alphabetical default should not dictate watchlist behavior.

**Engagement with reviewer's point:**
The maintainer is right to flag this. I originally chose alphabetical order without articulating a distinct user story, and on reflection the stronger argument is consistency with `get_collection()` plus recency-based relevance. The reviewer's point that `date_added` is already stored and returned — so we ought to sort by it — is particularly convincing: returning a timestamp users are meant to care about while ordering by something else (title) sends a mixed signal about what the field means.

That said, I do not think alphabetical order is meaningless. For users with long watchlists, title order makes scanning a printed or scrollable list easier, and it produces deterministic output that does not shift every time an old entry is touched. Those are real advantages. But they are outweighed here by API consistency and the queue-like semantics of a watchlist. If alphabetical browsing becomes a concrete user need, a `?sort=title` query parameter on the watchlist endpoint would preserve the default the maintainer wants while offering the lookup behavior as an opt-in — rather than baking alphabetical order in as the silent default and breaking parity with collection.

## Comment 6 — Rebase
**What conflicted:**

I started by fetching the latest `main` and rebasing the feature branch on top of it:

```
git fetch origin
git rebase origin/main
```

The first rebase attempt was blocked before it could start: an untracked local `.gitignore` would have been overwritten by checkout. I removed the untracked copy (the tracked version from `origin/main` includes `.pytest_cache/` and was brought in by the rebase) and re-ran the rebase. All 5 feature commits replayed cleanly with no `<<<<<<<` conflict markers in any file.

The conflict was not textual — it was a schema mismatch between branches. While `feature/watchlist` was in flight, `main` landed commit `07ca580` ("refactor: migrate film IDs from integer to UUID"), which changed `Film.id` and `CollectionEntry.film_id` from `db.Integer` to `db.String(36)`. The watchlist branch still assumed integer film IDs in three places:

- `services/watchlist_service.py` — docstring said `film_id (int)`
- `routes/watchlist/watchlist.py` — endpoint doc said `Body: { "film_id": <int> }`
- `tests/test_watchlist.py` — used `fake_film_id = 99999`

There was a second, less obvious problem: `WatchlistEntry` was present in `models.py` on the pre-rebase branch (with `film_id = db.Column(db.Integer, ...)`), but it was never part of any watchlist feature commit. The initial watchlist commit (`20d3643`) only added `app.py`, `routes/watchlist/watchlist.py`, and `services/watchlist_service.py`. After rebase, `models.py` came entirely from `main` and `WatchlistEntry` was gone — meaning `from models import WatchlistEntry` in the service would fail at import time.

**How I resolved it:**

I treated this the same way I would a manual merge conflict: bring watchlist code in line with `main`'s UUID schema and restore the missing model.

1. **Re-added `WatchlistEntry` to `models.py`** with UUID `film_id`, matching `CollectionEntry`:
   ```python
   film_id = db.Column(db.String(36), db.ForeignKey("film.id"), nullable=False)
   ```
2. **Updated `services/watchlist_service.py`** — changed the docstring from `film_id (int)` to `film_id (str): UUID of the film`. No logic changes needed; `db.session.get(Film, film_id)` already works with UUID strings.
3. **Updated `routes/watchlist/watchlist.py`** — changed the request body doc from `<int>` to `"<uuid>"`, matching `routes/collection.py`.
4. **Updated `tests/test_watchlist.py`** — changed `fake_film_id` from `99999` to `"00000000-0000-0000-0000-000000000000"`, identical to `test_add_to_collection_nonexistent_film_raises`.

Committed the UUID migration as `632f9d0` ("fix: migrate watchlist film IDs to UUID after rebase") on top of the rebased branch.

**How I verified no conflict remains:**

- **Tests:** Ran `pytest tests/ -v` — all 5 tests passed (4 collection + 1 watchlist), confirming the model, service, and test all work with UUID film IDs.
- **Codebase search:** Grepped watchlist files for leftover integer references (`99999`, `<int>`, `film_id (int)`) — none remain. Only `models.py` header comments mention the old integer migration for historical context.
- **Linear history:** Ran `git log origin/main..feature/watchlist --merges` — returned empty, confirming this branch introduced no merge commits. The 6 feature commits sit linearly on top of `origin/main`:
  ```
  632f9d0 fix: migrate watchlist film IDs to UUID after rebase
  065fe20 test: add watchlist test for nonexistent film
  a0ab718 fix: prevent duplicate films on watchlist
  012c780 refactor: rename save_to_watchlist to add_to_watchlist
  322fd1b fix: update film retrieval method to use db.session.get
  20d3643 added watchlist model and endpoint fixed a bug more changes
  ```
- **Import sanity:** Confirmed `WatchlistEntry` is importable from `models` and referenced correctly in `services/watchlist_service.py` — the missing-model issue that rebase exposed is fully resolved.

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->
