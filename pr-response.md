# PR Response Doc — CineLog Watchlist Feature

## AI Usage
- **Orientation (Milestone 1):** used an AI assistant to summarize `add_to_collection()` and the
  `test_collection.py` fixture pattern, then verified the summary against the actual code before
  relying on it.
- **Devil's-advocate on Comments 4 & 5:** after drafting each position, I asked the AI "what
  counterargument would a careful reviewer raise, and what tradeoff am I not acknowledging?" For
  Comment 4 it surfaced the privacy-by-design / GDPR-Art.-25 / least-astonishment angle and the
  point that "want to watch" can be *more* revealing than "have watched" — I folded that in as
  the "Tradeoff acknowledged" paragraph and added the account-level opt-out mitigation in
  response. For Comment 5 it raised the FIFO/queue (oldest-first) alternative, which I added as
  the "Where I push back" nuance rather than changing my position. I wrote the final arguments
  myself; AI was used to stress-test them, not to author them.
- **Commit-format check (Milestone 4):** ran my `git log --oneline` past an AI to check
  Conventional-Commits compliance and bundling, then verified each message against the spec
  myself. It confirmed all commits use valid types and flagged nothing bundled after I moved
  the model class into the `feat` commit (see Commit History below).

## Comment 1 — Rename
**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`
to follow the project's `verb_to_noun` service-naming convention (CONTRIBUTING.md), matching
the existing `add_to_collection()`. `save_` was the odd one out.

**How I found all call sites:**
Ran a project-wide search for `save_to_watchlist` before renaming. It appeared in three
places: the definition (`services/watchlist_service.py`), the import, and the call
(both in `routes/watchlist/watchlist.py`). Updated all three, then re-ran the search and
confirmed zero remaining occurrences.

**How I verified:**
`pytest tests/ -v` — 4/4 passing after the rename (imports still resolve). Committed as a
`refactor:` commit since behavior is unchanged.

## Comment 2 — Deduplication
**What I did:**
Added a duplicate guard to `add_to_watchlist()`. Before inserting, it queries for an existing
`WatchlistEntry` with the same `(user_id, film_id)` and raises a new `AlreadyInWatchlistError`
if one exists. Also added a `UniqueConstraint("user_id", "film_id")` to `WatchlistEntry` in
`models.py` as a DB-level backstop.

**Where I looked:**
`add_to_collection()` in `services/collection_service.py`. Its dedup is a
`CollectionEntry.query.filter_by(user_id=..., film_id=...).first()` check that raises
`AlreadyInCollectionError` when a row is found (it does not overwrite or silently return —
it stops the second insert). `CollectionEntry` also carries a matching `UniqueConstraint`
(`unique_user_film_collection`). I mirrored both layers rather than only the service check.

**How I verified:**
`test_add_to_watchlist_duplicate_raises` (Comment 3) exercises it: a second add of the same
film raises `AlreadyInWatchlistError` and the row count stays at 1. Full suite green.

## Comment 3 — Missing test
**What I did:**
Created `tests/test_watchlist.py` with three tests — happy path
(`test_add_to_watchlist_creates_entry`), duplicate handling
(`test_add_to_watchlist_duplicate_raises`), and nonexistent film
(`test_add_to_watchlist_nonexistent_film_raises`).

**Which test I modeled on:**
`test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py` — I reused the
same `app` / `sample_user` / `sample_film` fixtures and the `pytest.raises(...)` assertion
structure. CONTRIBUTING.md asks for all three cases for a new service function, so I added the
happy-path and duplicate tests alongside the required nonexistent-id test.
(Originally I used a nonexistent integer id to match this branch's pre-refactor integer
`film_id`; after the Comment 6 rebase onto main's UUID refactor, I updated it to a nonexistent
UUID string — `"00000000-0000-0000-0000-000000000000"` — matching the collection test.)

**How I verified:**
`pytest tests/test_watchlist.py -v` — 3/3 pass; `pytest tests/ -v` — 7/7 pass.

## Comment 4 — Default visibility
**My position:**
Keep `public=True` as the default, but pair it with real opt-out controls (below). I'm not
treating the default as untouchable — I'm arguing it's the right default *for CineLog
specifically*.

**Reasoning (what user behavior I'm optimizing for):**
CineLog's stated purpose is to be "a community film tracking app" (README) — the product only
works if people can discover each other through shared taste. Defaults do almost all of the
work here: the large majority of users never open a settings screen, so whatever the watchlist
defaults to is what the community *is*. A private-by-default watchlist would make the social
surface (e.g. "who else wants to watch this?", "popular on watchlists this week") empty for
most users, quietly gutting the core feature. A watchlist is also comparatively low-sensitivity:
it's aspirational ("want to watch"), not a viewing history or a rated diary. The closest real
analog, Letterboxd, defaults watchlists to public for the same community reason.

**Tradeoff acknowledged (the case against my position):**
Public-by-default is in genuine tension with privacy-by-design (GDPR Art. 25 leans toward
"protective by default") and the principle of least astonishment. "Want to watch" can be more
revealing than "have watched" — a list can expose a health condition, a sexuality, a religion,
a breakup — and a user can't meaningfully consent to visibility they don't know is on. Public
by default puts the burden of protection on the least-informed user. I take this seriously; it's
the strongest argument against me.

**Why I still keep the default, and how I mitigate the tradeoff:**
The model already has a *per-entry* `public` flag, so control is granular — a user can hide one
sensitive film without making their whole list private. I'd pair the public default with (1) an
at-add-time UI affordance that shows the entry is public, and (2) an account-level "make new
watchlist items private by default" setting for privacy-conscious users. That preserves the
community default for the many while giving a real, discoverable escape hatch to the few.
This is ultimately a values call: if user research showed people treat watchlists as private
wishlists, I'd flip to private-by-default without hesitation.

## Comment 5 — Sort order
**My position:**
I agree with the maintainer and changed `get_watchlist()` to sort by `date_added` descending
(newest first), matching `get_collection()`. (Implemented — see commit
"fix: sort watchlist by date added, newest first" and its test.)

**Engagement with the reviewer's point:**
The reviewer's core argument is consistency: the collection sorts newest-first, so the watchlist
behaving differently makes the app less predictable. That's correct and it's the deciding factor
— app-wide consistency lowers the cognitive load of learning one mental model instead of two.
Alphabetical was also the weakest of the three options on its own merits: it encodes *no* user
signal, treating a watchlist like a reference table when it's really a record of intent.

**Where I push back / the nuance I want on record:**
There's a real counter-case the "just match collection" framing skips over: a watchlist and a
collection aren't the same kind of object. A collection is a backward-looking log (recent
activity feed → newest-first is natural), while a watchlist is a forward-looking *queue*, and
for a queue you can argue `date_added` *ascending* (oldest first, FIFO) — it surfaces the films
you've been meaning to watch longest before they're forgotten at the bottom. I considered that
and still chose newest-first, because CineLog is discovery-driven: users add films in bursts from
browsing and recommendations, and want to act on the freshest finds; oldest-first would bury new
additions under a growing backlog. The clean long-term answer is a user-selectable sort
(`?sort=recent|added|title`) that resolves the queue-vs-recency tension without hard-coding a
worse default — I'd file that as a follow-up rather than block this PR on it.

## Comment 6 — Rebase
**Process:**
`git fetch origin` then `git rebase origin/main`. `main` had two new commits since my branch
point: the int→UUID film-ID refactor (`07ca580`) and its own `.gitignore` (`718a9a8`). I made a
`backup-pre-rebase` branch first as a safety net.

**What conflicted (two files):**
1. **`.gitignore`** — add/add conflict: both `main` and my `chore` commit created one. Resolved
   to the union (kept `main`'s `.pytest_cache/` plus my `.env`/`*.db`/`.venv/` entries). After
   resolution my `.gitignore` commit was identical to what `main` already had, so git dropped it
   as empty — the branch has no redundant `.gitignore` commit.
2. **`models.py`** — the real UUID conflict. `main` migrated `Film.id` and
   `CollectionEntry.film_id` from `Integer` to `String(36)` UUID, and (because the watchlist is a
   feature-branch model) `main`'s `models.py` had no `WatchlistEntry`. When my dedup commit
   replayed, git surfaced the whole `WatchlistEntry` class as the conflict. I resolved it by
   keeping the class **and changing `WatchlistEntry.film_id` from `db.Integer` to
   `db.String(36)`** so it matches `main`'s UUID foreign keys. (The later `film` relationship and
   the sort-order commits then replayed cleanly on top.)

**Following-up on stray integer references:**
After the rebase I updated the remaining integer mentions in the *watchlist code* — the
`add_to_watchlist` docstring (`film_id (int)` → `film_id (str): UUID`), the route body doc
(`<int>` → `<uuid str>`), and the nonexistent-film test's fake id (integer → nonexistent UUID) —
in a `refactor: update watchlist code for UUID film IDs` commit.

**How I verified no conflict remains:**
- `git status` clean, `git diff --check` reports no conflict markers.
- `git log --merges origin/main..HEAD` is empty (no merge commits); `git merge-base
  --is-ancestor origin/main HEAD` succeeds (branch sits linearly on top of `main`).
- `grep -n "db.Integer" models.py` shows only genuine integer columns (`year`, `rating`) —
  no film-ID foreign key is an integer anymore.
- `pytest tests/ -v` — 8/8 pass against the UUID models.

**Note (Milestone 4 cleanup):** the rebase above first surfaced the whole `WatchlistEntry` class
inside the dedup commit. During the history cleanup I moved the base model (with its UUID
`film_id`) into the `feat` commit via `git rebase -i`, so in the final history the model — UUID
foreign key included — is introduced in `feat: add watchlist model, service, and endpoint`, and
the dedup commit carries only the unique constraint and the service check.

## Commit History
Cleaned up with `git rebase -i origin/main`: reworded the original
`added watchlist model and endpoint fixed a bug more changes` into a conventional `feat:`, and
moved the `WatchlistEntry` model class out of the dedup commit and into it so each commit is one
logical change. Final history (14 commits, all Conventional Commits, no merge commits):

```
docs: add PR description, commit history, and finalize AI usage
fix: return 404/409 from watchlist add endpoint
docs: document the rebase resolution for comment 6
refactor: update watchlist code for UUID film IDs
docs: add design-decision responses for comments 4 and 5
test: add watchlist sort-order test
fix: sort watchlist by date added, newest first
fix: add Film relationship to WatchlistEntry
docs: record PR responses for comments 1-3
test: add watchlist service tests
fix: prevent duplicate films on a user's watchlist
refactor: rename save_to_watchlist to add_to_watchlist
fix: update film retrieval method to use db.session.get in collection and watchlist services
feat: add watchlist model, service, and endpoint
```

Screenshot of `git log --oneline` on `feature/watchlist` (14 commits, conventional format, no
merge commits):

![git log --oneline showing the rewritten conventional commit history](commit-history.png)

## PR Description

### What this feature does
Adds a **watchlist** to CineLog — a per-user list of films a user wants to watch (distinct from
the collection, which is films they've already watched). It ships:
- `WatchlistEntry` model (`user_id`, UUID `film_id`, `date_added`, `public`), with a unique
  constraint so a user can't add the same film twice.
- Service functions `add_to_watchlist(user_id, film_id)` and `get_watchlist(user_id)`.
- Endpoints: `POST /watchlist/<user_id>/add` (body `{"film_id": "<uuid>"}`) and
  `GET /watchlist/<user_id>`. The add endpoint returns `201` on success, `409` if the film is
  already on the watchlist, `404` if the film doesn't exist, and `400` if `film_id` is missing.

### Design decisions
1. **Default visibility — watchlists are public by default (`public=True`).** CineLog is a
   community app, and defaults determine whether the social surface exists at all; a watchlist is
   also low-sensitivity ("want to watch"). The tradeoff is privacy-by-default — mitigated by the
   per-entry `public` flag and a proposed account-level "private by default" setting. (Full
   argument under Comment 4.)
2. **Sort order — newest-first by `date_added`, matching the collection.** Chosen for app-wide
   consistency over the previous alphabetical sort; the queue-style oldest-first alternative and a
   future `?sort=` param are discussed under Comment 5.

### How to manually test
1. Start the app: `python app.py` (runs at `http://127.0.0.1:5000`; there's no frontend — use
   `curl`).
2. Seed a user and a film (no create endpoints exist), capturing their UUIDs:
   ```bash
   python -c "from app import create_app, db; from models import User, Film; \
   app=create_app(); \
   ctx=app.app_context(); ctx.push(); \
   u=User(username='alice', email='alice@example.com'); f=Film(title='Dune', year=2021, genre='Sci-Fi'); \
   db.session.add_all([u,f]); db.session.commit(); print('USER', u.id); print('FILM', f.id)"
   ```
3. Add the film to the watchlist (expect `201`, `"public": true`):
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" -d "{\"film_id\": \"<FILM_ID>\"}"
   ```
4. Add the same film again (expect `409`, duplicate rejected — verifies dedup):
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" -d "{\"film_id\": \"<FILM_ID>\"}"
   ```
5. Add a nonexistent film (expect `404`):
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
     -H "Content-Type: application/json" -d "{\"film_id\": \"00000000-0000-0000-0000-000000000000\"}"
   ```
6. View the watchlist (expect `200`, one film, newest-first):
   ```bash
   curl http://127.0.0.1:5000/watchlist/<USER_ID>
   ```
7. Run the automated suite: `pytest tests/ -v` — 8 passing.
