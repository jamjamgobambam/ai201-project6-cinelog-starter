# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used AI (Claude Code) as an iterative thinking partner across three areas:

**Orientation & hygiene.** I used it to map the codebase before touching anything — how
`add_to_collection()` handles dedup, how the `test_collection.py` fixtures are structured, and
to sanity-check git mechanics when I split the rename and dedup into separate conventional
commits and recovered from a bad commit via reset/rebase. The code decisions were mine. AI was
a faster manual and a second set of eyes on commit format.

**Comment 2 (dedup).** I wrote the deduplication guard myself after reading
`add_to_collection()`; I used AI only to confirm the pattern (query-then-raise, typed
exception) matched the existing convention.

**Comment 4 (design, stress-tested).** This one took several rounds. AI's first framing was
"private on principle." I pushed back. My actual instinct was that the decision should be
data-driven and community-informed, and I didn't want to change a default blindly. We went back
and forth. AI flagged that "let the data decide" reads as deferring (which the reviewer
explicitly won't accept), and I landed the argument I actually believe. That publishing user
data should be an affirmative act by the developer, not an inherited default, and that
private is the correct recoverable default while the real policy is still unknown. The final
position and the "intent belongs to the developer" reasoning are mine. AI's role was to attack
each draft until the argument held.

**Comment 5 (sort order).** I used AI to lay out the options (date-added vs. alphabetical vs. a
backlog/oldest-first scheme) and picked date-added myself. The reasoning I kept, that a
cleverer ordering is a product bet I shouldn't encode without usage data, is the same
discipline I applied in Comment 4, and it's mine, not the AI's suggestion.

**Git mechanics and the rebase (Milestone 4).** This is where I used AI the most operationally.
It walked me through splitting the rename and dedup into separate commits, recovering after I made
a bad bundled commit, resolving the UUID rebase conflict in `models.py`, and the interactive
rebase to reword the dirty commit and fix a mislabeled one. It also ran read-only checks to
verify the history was linear, conventional, and that the tests still passed after the rewrite. I
made the edits and ran the git commands; AI explained each step and caught mistakes (e.g. that my
"duplicate" test commit actually contained the remove test, and that the UUID fix still needed the
`film_id` column changed after the merge conflict was resolved).

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in
`services/watchlist_service.py` to match the project's `verb_to_noun` naming convention
(same shape as `add_to_collection()`). I used the IDE's Refactor → Rename so the definition
and every reference were updated together rather than by hand.

**Where I found the call sites / how I confirmed none were missed:** Before renaming I ran
Find Usages on the function, which surfaced a single caller. The import and the call inside
`routes/watchlist/watchlist.py`. After the rename I ran a project-wide search for the old
name `save_to_watchlist`, which returned zero matches, confirming nothing still referenced it.

**How I verified:** `pytest tests/ -v` passes (4/4) and the app imports cleanly, which
exercises the renamed import path in the route blueprint.

## Comment 2 — Deduplication
**What I did:** Added a duplicate guard to `add_to_watchlist()` following the existing
`add_to_collection()` pattern in `services/collection_service.py`. I defined a new
`AlreadyInWatchlistError` exception (mirroring how the collection service declares
`AlreadyInCollectionError`), and inserted the check after the film-not-found lookup and
before creating the entry.

**What the check does / what happens on a duplicate:** It queries for an existing
`WatchlistEntry` matching the same `user_id` and `film_id`
(`WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()`). If one is
found, it raises `AlreadyInWatchlistError` and no second row is created; the function only
reaches the `db.session.add(...)` / `commit()` path when the film is not already on the list.

**Pattern I followed:** This is the same approach as `add_to_collection()` — I read that
function first to see how the codebase signals a duplicate (a typed exception, not a silent
no-op or a `None` return). One difference worth noting: `CollectionEntry` has a DB-level
`UniqueConstraint(user_id, film_id)`, but `WatchlistEntry` does not, so this
application-level check is currently the only thing preventing duplicate watchlist entries.

**How I verified:** `pytest tests/ -v` still passes (4/4), confirming the guard didn't
break existing behavior. (A dedicated test for the duplicate case is a candidate for the
second-test stretch.)

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py` and added
`test_add_to_watchlist_nonexistent_film_raises`. The test builds a fake `film_id` that is
not in the database and asserts that calling `add_to_watchlist()` raises `FilmNotFoundError`, 
confirming the service rejects a missing film cleanly rather than throwing a database
integrity error.

**Which test I modeled it after:** I mirrored `test_add_to_collection_nonexistent_film_raises`
in `tests/test_collection.py` — same fixture setup (`app` in-memory DB + `sample_user`), same
`with pytest.raises(...)` assertion structure. I copied the `app`, `sample_user`, and
`sample_film` fixtures from that file so the watchlist tests follow the identical pattern.

**How I verified:** `pytest tests/test_watchlist.py -v` passes, and the full suite
`pytest tests/ -v` reports 5 passed (the four existing collection tests plus this new one), so
the addition didn't disturb anything else.

## Comment 4 — Default visibility
**My position:** CineLog watchlists should default to private (`public=False`), not
`public=True`. Visibility is opt-in. This PR introduces the `WatchlistEntry.public` field, so
I set its default to private in the same change rather than leaving an unexamined `True`.

**Reasoning:** A watchlist records films a user *intends* to watch, so it discloses taste and
intent — and the flag is per-entry, so a `public=True` default publishes every single add
passively, one film at a time, usually after the exposure has already happened. But the deeper
problem is where the intent lives. A default is a decision nobody actively makes: with
`public=True`, any code path that creates a watchlist entry publishes user data without any
developer ever forming the intent to publish. Publishing someone's data should be an
affirmative act. A developer writing `public=True` at the call site, deliberately. Making
the default private doesn't forbid public-first features; public is still fully supported, a
caller just has to ask for it. It relocates the intent onto us, the developers, so the choice
to expose is explicit, owned, and reviewable rather than inherited. That is exactly the
"intentional, not just inheriting a default" standard from your review, applied to the code
itself: private is the safe resting state, and publishing requires someone to mean it.

**Tradeoff acknowledged:** A public default would seed discovery faster — a young community app
benefits from visible content, and private-by-default means discovery surfaces start quiet
until users opt in. I accept that cost. Discovery built from users who chose to share is
worth more, and safer, than exposure harvested from users who never noticed. The failure modes
are asymmetric: a wrong guess toward private is reversible with a toggle, but over-exposure
under a public default cannot be unseen. When the correct long-term policy is still unknown,
the right default is the recoverable one — and this decision should become CineLog's documented
house rule for future user lists, since (as noted) we don't have one yet.

## Comment 5 — Sort order
**My position:** I agree watchlists should sort by date added, newest first.
I changed `get_watchlist()` from `Film.title.asc()` to `WatchlistEntry.date_added.desc()`.

**Reasoning (what user behavior this optimizes for):** A CineLog watchlist is a queue of
intent. "Things I've decided I want to watch." The most recently added film is the one
that's top-of-mind (the trailer they just saw, the recommendation a friend just made), so
newest-first surfaces exactly what a user is most likely acting on when they open the list.
It also makes CineLog internally consistent: `get_collection()` already returns
`date_added.desc()`, so a user's watched-list and want-to-watch-list now behave the same way
instead of one being chronological and the other alphabetical. Alphabetical optimizes for
lookup ("is this title already on my list?"), but that only pays off for long lists and it
treats a watchlist like a reference table rather than the recency-driven queue it actually is.

**Engagement with your point ("most users want to see what they added recently"):** I think
you're right, and the existing `get_collection()` ordering is evidence the team already made
that same call for the collection — so matching it is the consistent, low-surprise choice. I
did consider going further, e.g. sorting oldest-first to fight "watchlist rot," where
recent adds bury older films that then never get watched. But that's a product bet about how
we want users to work the queue, and I don't think we should encode that intent without usage
data to back it (opens vs. adds vs. actual watches). Absent that data, date-added-desc is the
low-regret default that matches your rationale and stays consistent with the rest of the app;
if we later instrument the watchlist and the data says users treat it as a backlog to burn
down, that's the moment to revisit the ordering deliberately.

## Comment 6 — Rebase
**What conflicted:** `models.py`. While this branch was open, a refactor merged to `main`
that migrated film IDs from integer to UUID — `Film.id` became `db.String(36)`, and every
foreign key that references it was updated to match (e.g. `CollectionEntry.film_id` →
`db.String(36)`). My branch added a new `WatchlistEntry` model that `main` had never seen, and
its `film_id` foreign key was still declared as `db.Integer`. Rebasing my commits onto the new
`main` produced a conflict in `models.py`: `main`'s side had the restructured (UUID) models and
no watchlist, while my commit added the `WatchlistEntry` class with an integer `film_id`.

**How I resolved it:** I kept my `WatchlistEntry` class (the watchlist is my feature — `main`
has no version of it to merge against) and updated it to live in the UUID world. Concretely I
changed `WatchlistEntry.film_id` from `db.Integer` to `db.String(36)` so the foreign key
matches the now-UUID `Film.id`, consistent with how `main` had already updated
`CollectionEntry.film_id`. `WatchlistEntry.id` and `user_id` were already `db.String(36)`, so
they needed no change. I committed the resolved model as a dedicated
`fix: update watchlist film_id to UUID after main refactor` commit.

**How I verified no conflict remains:** `git status` shows the rebase completed with no
remaining conflicts; a project-wide search finds no leftover conflict markers
(`<<<<<<<` / `=======` / `>>>>>>>`). `pytest tests/ -v` passes (5/5). `git log --oneline
origin/main..HEAD` shows my commits replayed in a linear history with no merge commits — I used
`git rebase`, never `git merge`. (Note: `main`'s own history contains an upstream
`Merge pull request #2` commit from before my branch point; that is `main`'s merge, not one I
created, and it is not part of my rebased commits.)

## Stretch Features

### Stretch 1 — `remove_from_watchlist()`
**What I did:** Added `remove_from_watchlist(user_id, film_id)` to
`services/watchlist_service.py`, following the existing `remove_from_collection()` pattern. It
queries for the user's `WatchlistEntry` for that film; if one exists it deletes it, commits, and
returns `True`. When the film isn't on the watchlist, it raises a new `NotInWatchlistError`
(mirroring `NotInCollectionError`) rather than failing silently — so callers can distinguish
"removed" from "was never there." Test: I added `test_remove_from_watchlist_not_present_raises` 
in `tests/test_watchlist.py`, which asserts that removing a film that isn't on the list 
raises `NotInWatchlistError`.

### Stretch 2 — Second test (duplicate add)
**What edge case and why:** I added `test_add_to_watchlist_duplicate_raises`, which adds the same
film twice and asserts the second call raises `AlreadyInWatchlistError` and that only one row
exists afterward. I chose this case because it's the one that actually verifies my Comment 2
deduplication guard does its job — it's not enough that a duplicate raises; the point of dedup is
that no second row is created, so the test checks the row count, not just the exception. It's
modeled on `test_add_to_collection_duplicate_raises` in `tests/test_collection.py`.

### Stretch 3 — Visibility toggle on the endpoint
**What I did:** Added a `public` parameter to `add_to_watchlist(user_id, film_id, public=False)`
and threaded it through the model creation, and updated the `POST /watchlist/<user_id>/add`
route to read it from the request body (`public = data.get("public", False)`).
**How the parameter works / default:** it's an optional boolean; **the default is `False`
(private)**, consistent with the Comment 4 decision that publishing should be an explicit act.
**How a caller uses it:** include `"public": true` in the POST body to create a publicly visible
entry — e.g. `{"film_id": "<uuid>", "public": true}`; omit it (or send `false`) and the entry
stays private. This makes visibility an explicit, per-call choice by the developer rather than an
inherited default.

## PR Description

### What this feature does
CineLog now lets a user keep a **watchlist** — films they want to watch later, kept separate
from their collection (films they've already watched). This PR adds:

- A `WatchlistEntry` model: a user, a film, the date it was added, and a per-entry `public`
  visibility flag.
- Service functions in `services/watchlist_service.py`:
  - `add_to_watchlist(user_id, film_id, public=False)` — adds a film, with duplicate protection
    and an optional visibility flag.
  - `remove_from_watchlist(user_id, film_id)` — removes a film from the list.
  - `get_watchlist(user_id)` — returns the user's films, most recently added first.
- REST endpoints: `GET /watchlist/<user_id>` to view a watchlist and
  `POST /watchlist/<user_id>/add` to add a film.

Error handling follows the existing collection service: adding a film that doesn't exist raises
`FilmNotFoundError`, adding one already on the list raises `AlreadyInWatchlistError` (no duplicate
row is created), and removing one that isn't on the list raises `NotInWatchlistError`.

### Design decisions made
- **Default visibility — private (`public=False`):** watchlist entries are private by default and
  only become public when a caller explicitly asks; publishing a user's data should be a
  deliberate act by the developer, not an inherited default. (Full reasoning under Comment 4.)
- **Sort order — date added, newest first:** `get_watchlist()` returns the most recently added
  films first, matching how users treat a watchlist as a queue of recent intent and staying
  consistent with `get_collection()`. (Full reasoning under Comment 5.)

### How to test it manually
Setup:
```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

**1) Run the test suite** (fastest confirmation — the app ships with an empty database):
```
pytest tests/ -v
```
Expect **7 passing**, including three watchlist tests: a nonexistent `film_id` raises
`FilmNotFoundError`, a duplicate add raises `AlreadyInWatchlistError` and creates no second row,
and removing a film that isn't on the list raises `NotInWatchlistError`.

**2) Exercise the live endpoints** (optional). The database ships empty, so first seed one user
and two films — this prints the IDs you'll use:
```
python3 - <<'PY'
from app import create_app, db
from models import User, Film
app = create_app()
with app.app_context():
    u = User(username="tester", email="tester@example.com")
    f1 = Film(title="Paddington 2", year=2017)
    f2 = Film(title="Arrival", year=2016)
    db.session.add_all([u, f1, f2]); db.session.commit()
    print("USER_ID:", u.id); print("FILM1:", f1.id); print("FILM2:", f2.id)
PY
```
Start the app in another terminal (`python app.py`), then, using the printed IDs:
```
USER=<USER_ID>; F1=<FILM1>; F2=<FILM2>

# Add F1 — defaults to private
curl -s -X POST http://127.0.0.1:5000/watchlist/$USER/add \
  -H "Content-Type: application/json" -d "{\"film_id\": \"$F1\"}"

# Add F2 publicly — explicit opt-in via the new visibility param
curl -s -X POST http://127.0.0.1:5000/watchlist/$USER/add \
  -H "Content-Type: application/json" -d "{\"film_id\": \"$F2\", \"public\": true}"

# View the watchlist — newest first (F2 before F1)
curl -s http://127.0.0.1:5000/watchlist/$USER
```
Confirm: the first add returns `"public": false`, the second returns `"public": true`, and the
GET returns the two films newest-added-first (Arrival before Paddington 2).

## Git Log Screenshot
![screenshot.png](screenshot.png)