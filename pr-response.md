# PR Response Doc — CineLog Watchlist Feature

## AI Usage

Used AI (Claude Code) mainly for:

- **Orientation** — summarizing what `collection_service.py` and `models.py` do, and how `add_to_collection` handles dedup/errors, before touching the watchlist code.
- **Verification** — checking the dedup, sort, and route status codes by running throwaway scripts, the pytest suite and a live server with curl (confirmed 201/200/409/404).
- **Comments 4 & 5** — I wrote my own position first, then asked AI for counterarguments a reviewer might bring up.. The reasoning and final wording are mine; AI only stress-tested it.
- **Commit hygiene** — checking my messages against the recommended format.

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` so it matches the `verb_to_noun` convention the rest of the services use (`add_to_collection`, etc.). Updated the one call site + import in `routes/watchlist/watchlist.py`.

**How I verified:** Ran a project-wide search (`grep -rn "save_to_watchlist" --include=*.py`) — zero hits left, so nothing still references the old name. `pytest tests/ -v` still passes.

## Comment 2 — Deduplication

**What I did:** Added a dedup check to `add_to_watchlist()` that mirrors `add_to_collection()` — query for an existing `WatchlistEntry` with the same `user_id`/`film_id`, and if one exists raise a new `AlreadyInWatchlistError` instead of silently inserting a duplicate. Made a dedicated exception class (parallel to `AlreadyInCollectionError`) rather than reusing the collection one, since they're separate concerns.

**How I verified:** Wrote a quick script that adds the same film twice — the second call raised `AlreadyInWatchlistError` and the DB still had exactly one entry (count=1). Full `pytest tests/ -v` still passes.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py` modeled on `tests/test_collection.py`. Copied the same `app` / `sample_user` / `sample_film` fixtures, then wrote `test_add_to_watchlist_nonexistent_film_raises` — the watchlist equivalent of `test_add_to_collection_nonexistent_film_raises`. Used a UUID-string fake id (`"00000000-..."`) to match the collection test and the post-refactor UUID schema, so the test stays valid after the rebase in Comment 6.

**How I verified:** `pytest tests/test_watchlist.py -v` → passes. Full `pytest tests/ -v` → 5 passed.

## Comment 4 — Default visibility

**My position:** Keep `public=True` as the default.

**Reasoning:** CineLog is a _community_ film tracker, and the point is seeing what other people are watching and want to watch. A watchlist that's public by default feeds that discovery channel. If watchlists defaulted to private, the social feature only works for the users who decide to make it public, which will be so low it kills it. Public-by-default matches what someone joining a community app is signing up for.

**Tradeoff acknowledged:** The real cost is privacy surprise. Some people treat a watchlist as a private maybe someday pile and won't expect it to be visible before they've touched any setting. Although, it is the logical route forr people to think their posts are default, and it makes no sense for users to assume it's all private.

## Comment 5 — Sort order

**My position:** Go with the maintainer's preference: sort by date added, newest first.

**Reasoning:** Consistency is the main reason. `get_collection()` already sorts `date_added.desc()`, so having the watchlist sort alphabetically means the app's two list endpoints behave differently for no good reason. Date-added is also just more useful for a watchlist, since that's what most people will look through their collections by anyway.

**Engagement with reviewer's point:** The maintainer's argument (recency + matching collection) is correct, so I implemented it rather than pushing back. Alphabetical only really wins when the list is long and you're hunting one specific title, but that's solved by a search, not a reason to change the default sort. This is why I decided to changed `get_watchlist()` to `order_by(WatchlistEntry.date_added.desc())` to match `get_collection()`.

## Comment 6 — Rebase

**What conflicted:** `models.py`. My branch was written before the int→UUID refactor, so my `WatchlistEntry.film_id` was `db.Integer` while `main` had migrated `Film.id` (and `CollectionEntry.film_id`) to `db.String(36)`. The conflict surfaced on the `WatchlistEntry` block — the new model still used an integer FK pointing at a now-UUID `film.id`.

**How I resolved it:** Kept `main`'s UUID columns and re-added my `WatchlistEntry`, changing `film_id` from `db.Integer` to `db.String(36)` so the FK type matches the UUID `film.id` PK. Also updated the stale "integer / pre-refactor" docstrings in the service and route to say UUID.

**How I verified no conflict remains:** `git log --merges origin/main..HEAD` is empty (no merge commits — it's a real rebase). No conflict markers left (`grep` for `<<<<<<<` etc. returns nothing). `pytest tests/ -v` passes (5), and a manual end-to-end script (create films → add → add duplicate → get_watchlist) works with UUID film IDs: the add succeeds, the duplicate raises `AlreadyInWatchlistError`, and `get_watchlist` returns the entries with `date_added`/`public` attached.

## PR Description

**What the feature does:** Adds a watchlist — films a user wants to watch later, separate from their collection (films already watched). Two endpoints: `POST /watchlist/<user_id>/add` (body `{"film_id": "<uuid>"}`) to add a film, and `GET /watchlist/<user_id>` to view the list. Adds are deduplicated (adding the same film twice returns 409 instead of creating a duplicate), a missing film returns 404, and entries carry a `public` flag and `date_added`. The list comes back sorted newest-added first.

**Design decisions:**

- **Visibility default (`public=True`)** — watchlist entries are public by default since CineLog is a community app built around seeing what others want to watch. (See Comment 4.)
- **Sort order (date-added, newest first)** — matches the maintainer's preference and `get_collection`'s existing ordering. (See Comment 5.)

**How to manually test:**

```bash
# 1. Seed a user + film and print their UUIDs (needed because there's no create-user endpoint)
python - <<'PY'
from app import create_app, db
from models import User, Film
app = create_app()
with app.app_context():
    u = User(username="alice", email="alice@example.com")
    f = Film(title="Dune", year=2021, genre="Sci-Fi")
    db.session.add_all([u, f]); db.session.commit()
    print("USER:", u.id); print("FILM:", f.id)
PY

# 2. Start the app (separate terminal)
python app.py     # serves http://127.0.0.1:5000

# 3. Add the film -> 201, returns the entry
curl -X POST http://127.0.0.1:5000/watchlist/<USER>/add \
  -H "Content-Type: application/json" -d '{"film_id":"<FILM>"}'

# 4. View the watchlist -> 200, list with the film (public + date_added attached)
curl http://127.0.0.1:5000/watchlist/<USER>

# 5. Add the same film again -> 409 (dedup)
curl -X POST http://127.0.0.1:5000/watchlist/<USER>/add \
  -H "Content-Type: application/json" -d '{"film_id":"<FILM>"}'

# 6. Add a nonexistent film -> 404
curl -X POST http://127.0.0.1:5000/watchlist/<USER>/add \
  -H "Content-Type: application/json" -d '{"film_id":"00000000-0000-0000-0000-000000000000"}'
```

Or just run the test suite: `pytest tests/ -v` (5 passing).

## git log --oneline

<!-- Text version below; also paste an actual terminal screenshot if the rubric wants an image. -->

```
37bb527 docs: add pr-response.md
daf876b fix: return 404/409 from watchlist add route
eed1f14 docs: update watchlist docstrings for UUID film_id
f9be51e test: add nonexistent-film test for add_to_watchlist
3e6a691 fix: sort watchlist by date added
8a65227 fix: add watchlist deduplication check
d7afb08 fix: rename save_to_watchlist to add_to_watchlist
e76c3dd feat: add watchlist model and add_to_watchlist endpoint
```
