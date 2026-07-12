# PR Response Doc — CineLog Watchlist Feature

## AI Usage

- **Comment 5 (devil's advocate):** After drafting my "switch to date_added desc" position, I asked the AI what counterargument a careful reviewer would raise and what tradeoff I was missing. It pointed out that a watchlist isn't the same kind of object as a collection — a collection is a history log, a watchlist is a "what to watch next" queue — and that newest-first causes "watchlist rot" (the oldest, most-deliberate picks sink and get forgotten). I hadn't put that in my first draft, so I added the tradeoff paragraph acknowledging it and named a user-selectable sort as the real long-term fix. I kept the decision (date_added desc) but the reasoning is stronger for having engaged with the counterpoint.
- **Comment 4 (devil's advocate):** Same approach — pressure-tested the public-by-default position. The main pushback was "data protection by default," which I'd already accounted for by pairing the default with the explicit `public` opt-out, so I kept my position and made sure the tradeoff section named it directly.

<!-- Add any other AI usage notes here -->

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`. Make sure the rename is updated project wise (i.e. updated the single call site in `routes/watchlist/watchlist.py` — both the import and the call in `add_film()`). Also updated the function's docstring ("Save a film" → "Add a film") to match.

**Where I looked for call sites:** Ran a project-wide search, `grep -rn "save_to_watchlist" . --include="*.py"` (excluding `.venv`), which is the CLI equivalent of "find all references." It surfaced exactly 3 hits: the definition in `services/watchlist_service.py:12`, the import in `routes/watchlist/watchlist.py:8`, and the call inside `add_film()` at `routes/watchlist/watchlist.py:32`. No tests, no `__init__.py`, and no other service referenced the old name.

**How I verified:** Re-ran the same search after editing. Before: 3 references to `save_to_watchlist`. After: 0 references to the old name and 3 to `add_to_watchlist`. Confirmed the module still imports by syntax-checking both files.

## Comment 2 — Deduplication

**What I did:** Mirrored the deduplication pattern from `add_to_collection()`. Added an `AlreadyInWatchlistError` exception to `services/watchlist_service.py` and, after the film-exists check, `add_to_watchlist()` now queries `WatchlistEntry.query.filter_by(user_id, film_id).first()`; if a matching entry exists it raises `AlreadyInWatchlistError` instead of inserting a duplicate. I also updated the route (`routes/watchlist/watchlist.py`) to catch this exception and return **409 Conflict**, matching how the collection route handles `AlreadyInCollectionError` (previously the watchlist route had no error handling, so it would have returned a 500).

**Where I looked for the pattern:** `services/collection_service.py`, function `add_to_collection()` (lines ~46–58). Its dedup is a two-step app-level check: query `CollectionEntry.query.filter_by(user_id, film_id).first()`, and if a row exists, `raise AlreadyInCollectionError(...)` before inserting. I copied that shape, substituting `WatchlistEntry` and a new `AlreadyInWatchlistError`.

**Reasoning:** Following the same pattern keeps behavior consistent across features and gives API callers a clear 409 rather than a silent duplicate or a 500.

**How I verified the dedup logic works:** Wrote a throwaway script (in-memory SQLite, one user + one film) that calls `add_to_watchlist()` twice. Observed: the first call returns a `WatchlistEntry`; the second raises `AlreadyInWatchlistError("Film '1' is already on this user's watchlist")`; and `WatchlistEntry.query.filter_by(user_id, film_id).count()` is 1 afterward — so no duplicate row is written. The review only asked for the nonexistent-film test (Comment 3), so that's the one committed for this comment. The duplicate case is now also covered by a committed regression test: `test_deduplication_is_scoped_per_user` (see Stretch 2) asserts that a second add of the same film by the same user raises `AlreadyInWatchlistError`.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py`, reusing the same fixture structure as `tests/test_collection.py` (`app` with an in-memory SQLite DB, `sample_user`, `sample_film`).

**Test I used as my model:** `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py`. I wrote its direct equivalent, `test_add_to_watchlist_nonexistent_film_raises`: it calls `add_to_watchlist()` with a film_id that isn't in the database (`"00000000-0000-0000-0000-000000000000"`, the same fake id the collection test uses) and asserts `FilmNotFoundError` is raised — not a raw DB integrity error — via `pytest.raises(FilmNotFoundError)`.

**How I verified:** Ran `pytest tests/test_watchlist.py -v` — 1 passed. Also ran the full suite (`pytest tests/ -q`) — 5 passed, confirming the new test file coexists with the existing collection tests.

## Comment 4 — Default visibility

**My position:** Keep `public=True` as the default, but treat it as a real decision instead of something we just inherited from the model. I'm also adding an explicit `public` parameter to the add endpoint (the stretch toggle) so a caller can set it to `False` up front when they want to.

**Reasoning:** What I'm optimizing for is discovery, and specifically the kind of discovery CineLog is already built around. Two things in our own codebase convinced me. First, `Film.average_rating` is a pooled, community-computed number — the app already assumes user data gets shared and aggregated by default, so a watchlist that hides itself would be the odd one out, not the norm. Second, the collection is a record of what you've *already* watched; the watchlist is the only place CineLog captures what you're *about* to watch. That forward-looking intent is the single most useful thing one user can show another on a film site — "what should I watch next" is answered by other people's watchlists, not by their history. If we defaulted to private, almost nobody would flip the switch, and the feature would collect that intent and then bury it, so the community half of a "community film tracking app" would launch with nothing in it.

The data also isn't very sensitive. A watchlist says "I'd like to see Dune." It isn't viewing history, ratings you might be embarrassed by, or anything personally identifying — it's the most shareable thing a film app holds.

**Tradeoff acknowledged:** The other option, `public=False`, is the safer privacy call. The idea there is you don't expose someone's data unless they opt in, and a user who's surprised their list is public counts as a bug. That's fair, and it's the real cost of my choice: some people won't realize their watchlist is visible. I still think public wins here, because the data is low-stakes, sharing is the whole point of the app, and the new `public` parameter gives anyone who cares an easy way to opt out per entry. If this were a more sensitive kind of list (say a private "for research" list or something health-related), I'd flip the default to private instead.

## Comment 5 — Sort order

**My position:** I went with the maintainer's call: sort by date added, newest first. I changed `get_watchlist()` to `order_by(WatchlistEntry.date_added.desc())` and dropped the `.join(Film)` that was only there to support the alphabetical sort, so it now matches `get_collection()` exactly.

**Reasoning + engagement with the reviewer's point:** The reviewer's argument is that most users want to see what they added recently, and I think that's right for the common case. You usually add a film because you just heard about it and want to watch it soon, so putting fresh adds at the top helps you act on that fresh intent. There's also a second reason the reviewer didn't mention that pushed me over the line: `get_collection()` already sorts newest-first, so making the watchlist do the same gives the whole app one consistent "your lists are newest-first" rule instead of two different behaviors people have to learn. Alphabetical really only helps when you already know the exact title you're hunting for, and that case is better served by search or a filter than by forcing that order on everyone by default.

**The tradeoff I'm not ignoring:** Newest-first has a real weakness. The films you've wanted to watch the longest slowly sink to the bottom and can get forgotten (call it "watchlist rot"). A watchlist isn't quite the same object as a collection: a collection is a history log where newest-first is the natural reading order, but a watchlist is more of a "what should I watch next" queue, and recency doesn't actually tell you what's most worth watching. So I'm not claiming `date_added desc` is the perfect ordering. I'm claiming it's a better and more consistent default than alphabetical. The proper long-term answer is a user-selectable sort (recently added / oldest first / alphabetical / rating), which I'd do as a follow-up rather than bolt onto this PR.

## Additional fix (found while verifying Comment 5)

While testing the new sort order against a populated watchlist, I hit a pre-existing bug that isn't one of the six comments: `get_watchlist()` calls `entry.film.to_dict()`, but `WatchlistEntry` had no `film` relationship, so the GET endpoint threw `AttributeError` (a 500) on any non-empty watchlist. It went unnoticed because nothing exercised `get_watchlist()` with real data. I fixed it by adding `watchlist_entries = db.relationship("WatchlistEntry", backref="film", lazy=True)` to the `Film` model, which is the same pattern that already backs `CollectionEntry.film`. I originally committed this on its own, but during the history cleanup I folded it into the `feat: add watchlist model, service, and endpoints` commit — the model should have shipped with its relationship from the start, so a separate "fix" for it was really just noise in the history.

## Comment 6 — Rebase

**What conflicted:** Two things came up during `git rebase origin/main`:

1. Before the rebase even started, git refused to move HEAD because an **untracked `.gitignore`** in the working tree would have been overwritten by main's tracked `.gitignore`. I compared the two first — mine was a subset of main's (main also ignores `.pytest_cache/`) — so I removed the untracked copy and let the rebase restore main's committed version. No content lost.
2. The real conflict was in **`models.py`**. Main migrated `Film.id` and `CollectionEntry.film_id` from `Integer` to `db.String(36)` (UUID), while my "add watchlist model" commit edited the same file in the old integer world. Git couldn't auto-merge.

**How I resolved it:** Kept main's UUID columns, and the watchlist code had to move to UUIDs too:
- `WatchlistEntry.film_id` changed from `db.Column(db.Integer, ...)` to `db.Column(db.String(36), db.ForeignKey("film.id"), ...)`, matching `CollectionEntry.film_id`.
- Updated the two docstrings that still said integer: `add_to_watchlist()` (`film_id (int) ... pre-refactor` → `film_id (str): UUID of the film`) and the route body (`{ "film_id": <int> }` → `{ "film_id": "<uuid>" }`).

One honest note: my first pass at resolving the `models.py` conflict took main's version wholesale and accidentally **dropped the entire `WatchlistEntry` class** (main doesn't have it). The `watchlist_entries` relationship on `Film` survived and pointed at a class that no longer existed. I caught this immediately because the test suite failed to even import (`ImportError: cannot import name 'WatchlistEntry' from 'models'`). I re-added `WatchlistEntry` with the UUID `film_id`, and everything passed.

**How I verified no conflict remains:**
- `git status` shows no rebase in progress; `git log --merges origin/main..HEAD` is empty (**no merge commits**); history is linear.
- Searched for conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) across the codebase — none.
- `pytest tests/` — 5 passed (including the watchlist test that failed on import before the fix).
- Ran manual scripts against the rebased UUID models: watchlist sort returns newest-first, and the dedup path raises with a UUID in the message (`Film '33f75bf5-...' is already on this user's watchlist`), confirming `film_id` is genuinely a UUID now.
- Grepped for leftover integer references in the watchlist code — only `year` and `rating` remain as integers, which is correct.

## Stretch 1 — `remove_from_watchlist()`

**What it does:** `remove_from_watchlist(user_id, film_id)` in `services/watchlist_service.py` deletes a user's watchlist entry for a given film and returns `True`.

**What happens when the film isn't on the watchlist:** it raises `NotInWatchlistError` rather than failing silently or returning `False`. I wanted removing something that was never there to be a loud, explicit outcome — a caller that gets `True` back should know a row actually disappeared.

**How it follows the project's existing patterns:**
- **Naming:** `remove_from_watchlist` matches the `verb_to_noun` convention, directly paralleling `remove_from_collection` (the same convention that Comment 1 was about).
- **Error handling:** `remove_from_collection` raises `NotInCollectionError` when there's no entry, so I added the mirror-image `NotInWatchlistError`. Same shape: look up the entry with `filter_by(user_id, film_id).first()`, raise if it's `None`, otherwise `db.session.delete(entry)` + commit + return `True`.
- **Endpoint:** exposed as `DELETE /watchlist/<user_id>/remove` with body `{ "film_id": "<uuid>" }`, mirroring `DELETE /collection/<user_id>/remove` — 200 on success, 404 if the film isn't on the list, 400 if `film_id` is missing.

**Tests written for it** (`test: add tests for remove_from_watchlist`):
- `test_remove_from_watchlist_deletes_entry` — add a film, remove it, assert `True` is returned and the row is actually gone from the DB.
- `test_remove_from_watchlist_not_on_watchlist_raises` — removing a film that was never added raises `NotInWatchlistError`.

## Stretch 2 — Second test (my choice of edge case)

**The test:** `test_deduplication_is_scoped_per_user`.

**The edge case it covers:** two *different* users both adding the *same* film. Both adds must succeed, and each user's watchlist must still show exactly one copy — while the duplicate guard still fires within a single user.

**Why I chose this case:** the deduplication I added for Comment 2 filters on the pair `(user_id, film_id)`. If that check ever regressed to filtering on `film_id` alone, the very first user to watchlist a popular film would silently block *every other user on the platform* from adding it. That's a nasty bug: it gets worse the more popular the film is, it produces a confusing "already on your watchlist" error for a film you've never seen, and none of the existing tests would catch it — the dedup test and the nonexistent-film test both only ever touch a single user. It's also worth pinning because `WatchlistEntry`, unlike `CollectionEntry`, has **no** database-level `UniqueConstraint` on `(user_id, film_id)`, so this app-level check is the only thing enforcing dedup. A check that's the sole guard deserves a test that nails down its exact scope.

I confirmed the test actually has teeth by temporarily changing the dedup to filter on `film_id` alone: the test failed, as it should. Then I reverted the change and the suite went back to green.

## Stretch 3 — Visibility toggle

**How the `public` parameter works:** `add_to_watchlist(user_id, film_id, public=True)` now takes an optional `public` flag that's stored on the entry, so callers can set visibility explicitly instead of silently inheriting the model default.

**What the default is:** `True` (public). This is the deliberate default from Comment 4 — omitting the parameter gives you a public entry, which keeps existing callers working unchanged and keeps the community-discovery behavior I argued for.

**How a caller uses it:** the endpoint reads it out of the request body with `data.get("public", True)`, the same idiom the collection route uses for its optional `rating`. So:

```bash
# public entry (default — "public" omitted)
curl -X POST $B/watchlist/$U/add -H "Content-Type: application/json" \
  -d '{"film_id":"<uuid>"}'
# -> 201, {"public": true, ...}

# private entry (explicit opt-out)
curl -X POST $B/watchlist/$U/add -H "Content-Type: application/json" \
  -d '{"film_id":"<uuid>", "public": false}'
# -> 201, {"public": false, ...}
```

This is the mitigation I promised in Comment 4: the default stays public because that's what makes the community half of CineLog work, but nobody is *stuck* with it — a privacy-conscious client opts out per entry in a single field.

**Tests written for it** (`test: add tests for public visibility toggle on add_to_watchlist`):
- `test_add_to_watchlist_defaults_to_public` — omitting `public` yields `entry.public is True`.
- `test_add_to_watchlist_respects_explicit_public_false` — passing `public=False` yields a private entry, and the value is re-read from the DB to confirm it actually persisted rather than just being set on the in-memory object.

## PR Description

### What this feature does

This PR adds a **watchlist** to CineLog: a list of films a user wants to watch later. It's the forward-looking counterpart to the existing collection, which tracks films a user has already watched and rated. Users can save a film to their watchlist and pull the whole list back to see what they've lined up.

Three pieces make it work:

- **`WatchlistEntry` model** — links a user to a film, and stores when it was added plus whether the entry is publicly visible. Like a collection entry, a user can only have one entry per film.
- **`watchlist_service.py`** — the business logic: `add_to_watchlist(user_id, film_id, public=True)`, `remove_from_watchlist(user_id, film_id)`, and `get_watchlist(user_id)`. Adding a film that doesn't exist raises `FilmNotFoundError`; adding one that's already on the list raises `AlreadyInWatchlistError` rather than quietly creating a duplicate; removing one that isn't on the list raises `NotInWatchlistError`.
- **Three endpoints:**

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/watchlist/<user_id>` | Read the watchlist back (newest first) |
| `POST` | `/watchlist/<user_id>/add` | Save a film. `201` on success, `409` if already there, `404` if the film doesn't exist, `400` if `film_id` is missing. Body takes an optional `public` flag. |
| `DELETE` | `/watchlist/<user_id>/remove` | Remove a film. `200` on success, `404` if it isn't on the list. |

### Design decisions

Two calls came out of the review, and I want them stated plainly rather than buried in the diff:

1. **Default visibility: public (`public=True`).** CineLog is a community app, and a watchlist is the most useful thing you can share for "what should I watch next" — defaulting it to private would leave the community side of the app empty, since most people never change a default. The data is low-stakes (films you'd like to see), and I've paired the default with an explicit `public` parameter so anyone who wants a private entry can opt out directly. Full reasoning and the privacy tradeoff are in Comment 4 above.
2. **Sort order: date added, newest first.** I took the maintainer's preference over my original alphabetical sort, because recency matches why people actually open a watchlist, and because `get_collection()` already sorts newest-first — so the whole app now follows one consistent rule instead of two. Full reasoning, including the "watchlist rot" tradeoff I'm accepting, is in Comment 5 above.

### How to manually test this

There's no endpoint for creating users or films, so you need to seed a couple of rows first. Film and user IDs are UUIDs, so you can't guess them — the seed script prints the ones you'll need.

**1. Install dependencies**

```bash
pip install -r requirements.txt
```

**2. Seed a user and two films.** Save this as `seed.py` in the project root and run `python seed.py`:

```python
from app import create_app, db
from models import User, Film

app = create_app()
with app.app_context():
    db.drop_all()
    db.create_all()
    user = User(username="catherine", email="catherine@example.com")
    alien = Film(title="Alien", year=1979, genre="Horror")
    blade = Film(title="Blade Runner", year=1982, genre="Sci-Fi")
    db.session.add_all([user, alien, blade])
    db.session.commit()
    print("USER_ID=%s" % user.id)
    print("ALIEN_ID=%s" % alien.id)
    print("BLADE_ID=%s" % blade.id)
```

Copy the three UUIDs it prints.

**3. Start the app**

```bash
python app.py     # serves on http://localhost:5000
```

> **Note for macOS reviewers:** port 5000 is taken by the AirPlay Receiver (Control Center), which silently returns `403` to every request. If you see 403s, either turn off AirPlay Receiver in System Settings → General → AirDrop & Handoff, or run the app on another port and use that port below:
> ```bash
> python -c "from app import create_app; create_app().run(port=5001)"
> ```

**4. Run through these requests.** Substitute the UUIDs from step 2.

| # | Request | Expected |
|---|---------|----------|
| 1 | Add Alien | `201` + the new entry, with `"public": true` |
| 2 | Add Blade Runner | `201` |
| 3 | Add Alien **again** | `409` + "already on this user's watchlist" |
| 4 | Add a made-up film id | `404` + "No film found with id ..." |
| 5 | Add with no `film_id` | `400` + "film_id is required" |
| 6 | Get the watchlist | `200` + **Blade Runner first**, Alien second |

```bash
U=<USER_ID>; ALIEN=<ALIEN_ID>; BLADE=<BLADE_ID>; B=http://localhost:5000

# 1. add Alien -> 201, note "public": true
curl -i -X POST $B/watchlist/$U/add -H "Content-Type: application/json" -d "{\"film_id\":\"$ALIEN\"}"

# 2. add Blade Runner a moment later -> 201
curl -i -X POST $B/watchlist/$U/add -H "Content-Type: application/json" -d "{\"film_id\":\"$BLADE\"}"

# 3. deduplication: add Alien again -> 409
curl -i -X POST $B/watchlist/$U/add -H "Content-Type: application/json" -d "{\"film_id\":\"$ALIEN\"}"

# 4. nonexistent film -> 404
curl -i -X POST $B/watchlist/$U/add -H "Content-Type: application/json" \
  -d '{"film_id":"00000000-0000-0000-0000-000000000000"}'

# 5. missing film_id -> 400
curl -i -X POST $B/watchlist/$U/add -H "Content-Type: application/json" -d '{}'

# 6. read it back -> Blade Runner first (newest-first)
curl $B/watchlist/$U
```

**What to look for**, mapping back to the two design decisions:
- Step 1's response contains `"public": true` — that's the **visibility default** in action.
- Step 6 returns **Blade Runner before Alien**, even though "Alien" sorts first alphabetically and was added first. That's the **sort order decision** (newest-first), and it's why step 2 should be run a second or so after step 1.
- Step 3 returning `409` (not a second entry, and not a 500) is the deduplication fix.

**5. Check the stretch features.** Re-run the seed script first to get a clean slate and fresh UUIDs.

```bash
# A. explicit private entry -> 201, and "public": false in the response
curl -i -X POST $B/watchlist/$U/add -H "Content-Type: application/json" \
  -d "{\"film_id\":\"$ALIEN\", \"public\": false}"

# B. omit "public" -> 201, and "public": true (the default)
curl -i -X POST $B/watchlist/$U/add -H "Content-Type: application/json" \
  -d "{\"film_id\":\"$BLADE\"}"

# C. remove Alien -> 200 {"message": "Removed from watchlist"}
curl -i -X DELETE $B/watchlist/$U/remove -H "Content-Type: application/json" \
  -d "{\"film_id\":\"$ALIEN\"}"

# D. remove Alien again -> 404 "is not on this user's watchlist"
curl -i -X DELETE $B/watchlist/$U/remove -H "Content-Type: application/json" \
  -d "{\"film_id\":\"$ALIEN\"}"

# E. read it back -> only Blade Runner remains
curl $B/watchlist/$U
```

A and B together show the visibility toggle: the same endpoint gives you a private entry when you ask for one and a public entry when you don't. C and D show `remove_from_watchlist` succeeding and then correctly refusing to remove something that's no longer there.

**6. Run the test suite**

```bash
pytest tests/ -v     # 10 passed
```
