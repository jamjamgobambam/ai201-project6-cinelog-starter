# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:** Renamed save_to_watchlist() to add_to_watchlist() in services/watchlist_service.py to match the project's verb_to_noun naming convention. Before changing anything, I looked at CONTRIBUTING.md (which lists add_to_collection(), remove_from_collection(), and get_collection() as the pattern to follow) and confirmed the watchlist function was the outlier. I then searched the entire project for call sites with grep -rn "save_to_watchlist" --include="*.py" . — that turned up exactly two hits: the function definition in services/watchlist_service.py and two references in routes/watchlist/watchlist.py (the import on line 8 and the call inside add_film() on line 32). There were no references in tests, app.py, or other service files. I updated all three locations and changed the docstring from "Save a film…" to "Add a film…" so the naming is consistent inside the function too.
**How I verified:** Searched the codebase for `save_to_watchlist` to confirm no remaining references; confirmed the route still imports and calls `add_to_watchlist`.

## Comment 2 — Deduplication
**What I did:** Opened services/collection_service.py first and studied how add_to_collection() handles duplicates — it runs CollectionEntry.query.filter_by(user_id=user_id, film_id=film_id).first() before inserting, and raises AlreadyInCollectionError if a row already exists instead of letting a duplicate through or surfacing a raw database error. I mirrored that exact pattern in add_to_watchlist(): after confirming the film exists via db.session.get(Film, film_id), I added a WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first() check that raises before any insert happens. I reused AlreadyInCollectionError from collection_service (imported on line 9 of watchlist_service.py) so the watchlist follows the same error-handling shape as the collection, with a watchlist-specific message in the exception string.
**How I verified:** Compared my implementation line-by-line against add_to_collection() in services/collection_service.py (lines 47–53) to confirm the query shape and raise-before-insert order match. Ran pytest tests/ -v — all 5 tests pass (4 collection + 1 watchlist), confirming the new import and dedup check do not break existing behavior.

## Comment 3 — Missing test
**What I did:** Created tests/test_watchlist.py following the structure in tests/test_collection.py. I copied the three shared fixtures (app, sample_user, sample_film) directly from test_collection.py (lines 22–53) — same in-memory SQLite setup (sqlite:///:memory:), same create_app config with TESTING: True, and same teardown with db.session.remove() and db.drop_all(). For the first test, I modeled test_add_to_watchlist_nonexistent_film_raises directly on test_add_to_collection_nonexistent_film_raises in test_collection.py (lines 98–107): same docstring pattern, same with app.app_context(): wrapper, same fake ID literal ("00000000-0000-0000-0000-000000000000"), and same with pytest.raises(FilmNotFoundError): assertion. I imported add_to_watchlist from services/watchlist_service and FilmNotFoundError from services.collection_service (where the exception is defined), matching how the service itself imports it.
**How I verified:** Ran pytest tests/test_watchlist.py -v — 1 test collected and passed. Ran pytest tests/ -v for the full suite — all 5 tests pass (4 collection + 1 watchlist).

## Comment 4 — Default visibility
**My position:**  I think keeping watchlist entries public by default (public=True on WatchlistEntry in models.py, line 80) is the right choice for CineLog.
**Reasoning:** CineLog is a social film-tracking app — users log films they've watched, rate them, and share collections. There is no privacy toggle on collection entries today, so the app already treats film activity as visible by default. A watchlist is the natural extension of that: it shows friends what you plan to watch next, which supports recommendations and shared discovery. If the default were private, most users would never change it — opt-in defaults rarely get toggled — so public=False would effectively hide watchlists from the social features the app is built around.
**Tradeoff acknowledged:**  A watchlist reveals intent, not history — someone might save an embarrassing genre or use the list as a private scratchpad. A private default would protect those users better. That's why the public column exists on WatchlistEntry: it gives us a path to let users (or a future settings screen) mark specific entries private without removing the social discovery benefit for everyone else. If the product team decides privacy should win, changing the default to False is a one-line change in models.py.



## Comment 5 — Sort order
**My position:** I agree with the reviewer — the watchlist should sort by most recently added first (date_added descending), matching how get_collection() works.
**Reasoning:** get_collection() in services/collection_service.py sorts by CollectionEntry.date_added.desc() (line 102) because users want to see what they just logged at the top. A watchlist is the same kind of timeline — "I want to watch this" rather than "I watched this" — so recency is a better signal of what's currently on someone's mind than alphabetical order. Right now get_watchlist() sorts by Film.title.asc() (line 58 of watchlist_service.py), which is inconsistent with the collection endpoint and works against how people actually use a running list of intentions.
**Engagement with reviewer's point:** The maintainer's argument — users want to see what they added most recently — is the same logic already baked into the collection sort order. There is no strong product reason for the watchlist to behave differently by default. If watchlists grow very large someday, alphabetical lookup could be useful — but that is a power-user case better served by a sort toggle, not by changing the default away from recency.

**Implementation:** Updated `get_watchlist()` to sort by `WatchlistEntry.date_added.desc()`, matching `get_collection()`.

## Comment 6 — Rebase
**What conflicted:** While rebasing onto `origin/main`, two issues came up. First, an untracked local `.gitignore` blocked the rebase (`git rebase origin/main` refused to checkout because it would overwrite the file) — I committed it, then rebased; Git dropped that commit as duplicate since `.gitignore` was already upstream. Second, after the rebase, `main`'s UUID refactor (`07ca580`) had removed `WatchlistEntry` from `models.py` and changed `Film.id` from integer to `String(36)`. My watchlist code still referenced integer IDs in docstrings and imported a model class that no longer existed, causing `ImportError: cannot import name 'WatchlistEntry' from 'models'`.

**How I resolved it:** Re-added `WatchlistEntry` to `models.py` with `film_id = db.Column(db.String(36), db.ForeignKey("film.id"), nullable=False)` to match the migrated schema (same type as `CollectionEntry.film_id`). Added a `watchlist_entries` relationship on `Film` so `entry.film` works in `get_watchlist()`. Added a DB-level `UniqueConstraint` on `(user_id, film_id)` mirroring the collection model. Updated stale integer-ID references in `services/watchlist_service.py` (docstring: `film_id (str): UUID of the film`) and `routes/watchlist/watchlist.py` (request body doc: `"film_id": "<uuid>"`). Tests already used a UUID fake ID, so `tests/test_watchlist.py` required no logic changes.

**How I verified no conflict remains:** Ran `pytest tests/ -v` — all 5 tests pass with UUID `Film.id` end-to-end. Confirmed `git log --merges origin/main..HEAD` returns empty (no merge commits on the feature branch). Confirmed `git log --oneline origin/main..HEAD` shows a clean linear history of 6 commits on top of `main`.

The approach was **not** a normal `git rebase -i` where you edit messages one-by-one. It was a **full history rebuild**: reset to `main`, then recreate 7 clean commits in the right order.

# Rebase journey 
## Step 1: Understand what we had

First I looked at the existing 7 commits and what each one changed:

| Old commit | Problem |
|---|---|
| `fd23a1b` | Bad message ("added watchlist… fixed a bug more changes") |
| `82971be` | Already good (`fix: use db.session.get…`) |
| `74fdbae` | Comment 1 rename — OK logic, bad message |
| `11685b1` + `c303910` | Comment 2 split across **two** commits (dedup + import fix) |
| `13f75af` | Comment 3 test — OK logic, informal message |
| `ff6ab3e` | **Bundled** model UUID fix + docstring updates + `pr-response.md` |

There was also a **stuck rebase** in progress, so the first action was:

```bash
git rebase --abort
```

---

## Step 2: Choose the rebuild strategy

Two options:

**Option A — `git rebase -i HEAD~7`**  
Edit/reword/squash existing commits in place.

**Option B — `git reset --soft origin/main` + recommit**  
Flatten everything to one staged diff, then create fresh commits.

I chose **Option B** because:
- Several commits needed **splitting** (`ff6ab3e`)
- Two commits needed **squashing** (Comment 2)
- The **order** of logical changes was clearer to rebuild from scratch
- Starting from `origin/main` guarantees UUID schema is the base

---

## Step 3: Soft reset to main

```bash
git reset --soft origin/main   # moves branch pointer, keeps all changes staged
git reset HEAD                 # unstages everything — files still modified on disk
```

At this point the working tree had **all final code**, but git history was back at `main`.

---

## Step 4: Back up final files

Before resetting files to intermediate states, I copied the final versions to `/tmp/cinelog-rewrite/` so nothing was lost.

Then I restored a clean starting point:

```bash
git checkout origin/main -- app.py models.py services/collection_service.py
rm services/watchlist_service.py routes/watchlist/ tests/test_watchlist.py pr-response.md
```

Now the repo matched `main` exactly — a blank slate to build on.

---

## Step 5: Create commits one at a time

Each commit = **one logical change**, staged and committed separately.

### Commit 1 — `feat: add WatchlistEntry model with UUID film_id`
- Added `WatchlistEntry` to `models.py` with UUID `film_id`
- Added `Film.watchlist_entries` relationship
- **Comment 6 (UUID)** is handled here — model uses UUID from the start on rebased `main`

### Commit 2 — `feat: add watchlist service and API endpoints`
- Created `services/watchlist_service.py` with `save_to_watchlist` (original name)
- Created `routes/watchlist/watchlist.py`
- Registered blueprint in `app.py`
- Used `Film.query.get` intentionally — fixed in the next commit

### Commit 3 — `fix: use db.session.get…`
- One-line fix in `collection_service.py` and `watchlist_service.py`
- Matches the old `82971be` commit, kept as its own logical unit

### Commit 4 — `refactor: rename… (Comment 1)`
- Renamed `save_to_watchlist` → `add_to_watchlist`
- Updated import and call in routes

### Commit 5 — `fix: prevent duplicate… (Comment 2)`
- Added dedup query + `AlreadyInCollectionError` import
- Squashed what were **two** old commits into one

### Commit 6 — `test: add watchlist… (Comment 3)`
- Copied `tests/test_watchlist.py` from backup

### Commit 7 — `docs: add PR response doc…`
- Copied `pr-response.md` from backup
- Separated docs from code (old `ff6ab3e` had bundled both)

Each step:

```bash
# edit/create the files for THIS commit only
git add <those files>
git commit -m "type: description (Comment N if applicable)"
```

---

## Step 6: Verify nothing broke

After rebuilding:

```bash
git log --oneline origin/main..HEAD    # 7 clean commits
git log --merges origin/main..HEAD     # empty = no merge commits
pytest tests/ -v                       # all 5 tests pass
git diff ff6ab3e..HEAD --stat          # compare to old final state
```

The diff vs old HEAD was essentially empty (one docstring path fix), meaning the **final code is the same** — only history changed.

---

## Visual summary

```
Before (messy):                    After (clean):
main                               main
  └─ fd23a1b (bad msg)               └─ c54b877 feat: model (UUID)
  └─ 82971be fix                       └─ 827659b feat: service + routes
  └─ 74fdbae rename                    └─ 6ccb85e fix: db.session.get
  └─ 11685b1 dedup                     └─ 38dfc3d refactor: rename (C1)
  └─ c303910 import (split!)           └─ fd4dab3 fix: dedup (C2)
  └─ 13f75af test                      └─ 243d674 test: (C3)
  └─ ff6ab3e bundled (C6+docs)         └─ 6f79922 docs: pr-response
```

---

## Why not just `reword` in the editor?

`reword` only changes messages — it can't easily:
- Split one commit into two (`ff6ab3e` → model fix + docs)
- Squash non-adjacent commits cleanly
- Reorder commits if needed

The soft-reset approach is more work upfront but gives **full control** over what each commit contains.



## AI Usage

I asked AI to help me understand the individuals files, how they connected to each other, and how each functions work. It also help me discover very important mistake, for example, in the first commit for Comment 2, I forgot to call an import so the test failed. After getting the feedback, I created another commit for Comment 2 with this specific code change (add `AlreadyInCollectionError`): 
 `from services.collection_service import FilmNotFoundError, AlreadyInCollectionError`

## PR Description

This PR adds a **watchlist** to CineLog — a separate list from a user's collection where they can save films they plan to watch later. Users can add a film (`POST /watchlist/<user_id>/add`), view their watchlist (`GET /watchlist/<user_id>`), and each entry stores when it was saved and whether it is public. Duplicate adds are rejected at the service layer, and invalid film IDs return a clear error instead of a database failure.

### Design decisions

**1. Default visibility — `public=True`**

New watchlist entries default to public (`public=True` on `WatchlistEntry` in `models.py`). CineLog already treats logged films in a user's collection as visible social activity with no privacy toggle, so a public watchlist default keeps behavior consistent and supports friend discovery ("what do you plan to watch next?"). The tradeoff is that watchlists reveal intent, not history — users who want privacy can set `public=False` on individual entries (or via a future settings screen).

**2. Sort order — newest added first (`date_added` descending)**

`GET /watchlist/<user_id>` returns entries sorted by `date_added` descending, matching `get_collection()`. A watchlist is a running timeline of recent intentions, so the film you saved most recently appears first — not alphabetical by title. This keeps list endpoints consistent across the app.

### Manual testing

1. **Start the app**
   ```bash
   pip install -r requirements.txt
   python app.py
   ```
   Server runs at `http://127.0.0.1:5000`.

2. **Get a user ID and film ID** — use existing rows in `cinelog.db`, or create them via the API / Flask shell. You need UUID strings for both.

3. **Add a film to the watchlist**
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "<film_uuid>"}'
   ```
   Expect **201** with JSON including `"public": true` and the new entry's `id`.

4. **View the watchlist**
   ```bash
   curl http://127.0.0.1:5000/watchlist/<user_id>
   ```
   Expect **200** with a JSON array of films. Each item includes film fields plus `date_added` and `public`. If you add a second film, it should appear **before** the first (newest first).

5. **Try adding the same film again**
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "<same_film_uuid>"}'
   ```
   Expect **409** or an error response indicating the film is already on the watchlist (duplicate rejected).

6. **Try a nonexistent film ID**
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "00000000-0000-0000-0000-000000000000"}'
   ```
   Expect **404** or an error indicating the film was not found.

7. **Run automated tests**
   ```bash
   pytest tests/ -v
   ```
   Expect all tests to pass (collection + watchlist).