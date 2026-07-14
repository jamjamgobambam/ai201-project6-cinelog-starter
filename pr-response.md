# PR Response Doc — CineLog Watchlist Feature

## AI Usage
- **Comment 2 (deduplication):** Read `add_to_collection()` myself to understand the dedup check (query-then-raise-if-found), then wrote the `AlreadyInWatchlistError` version by hand rather than asking AI to generate it.
- **Comments 4 & 5 (devil's advocate pass):** After drafting my own position and reasoning for both comments, I gave each draft to a fresh AI instance with no prior context and asked it to argue against the position as a skeptical reviewer would, and to name any tradeoff I hadn't acknowledged.
  - **Comment 4:** The critique showed my original argument (keep `public=True`, citing `CollectionEntry`'s lack of a visibility field as precedent) was weaker than I'd assumed — an unbuilt viewer isn't evidence of a "public by default" design decision, and it flagged a reversibility problem I hadn't considered: once a discovery feature reads existing rows, a public default can't be un-shipped retroactively for data already created. That changed my conclusion — I flipped my position to `public=False` and updated the model accordingly.
  - **Comment 5:** The critique showed my "consistency with `get_collection()`" argument was doing more work than it deserved (shared column name ≠ shared semantics) and called out that deferring the alphabetical-navigability cost to a future `?sort=` parameter that doesn't exist yet wasn't a real mitigation, just a promise. I kept my final position (date-added descending) because I still think it serves the primary use case, but I rewrote the reasoning to drop the weak consistency argument and to state the alphabetical-navigability cost and the "backlog rot" risk as accepted tradeoffs rather than implying they're already solved.
  - In both cases the final written reasoning above is mine — the AI's role was pressure-testing gaps, not generating the argument.
- **Commit history cleanup (before opening the PR):** After running `git rebase -i` to clean up commit messages, I gave a fresh AI instance the resulting `git log --oneline` plus the diff of the one commit I was unsure about, and asked verbatim: "Do these commit messages follow conventional commit format? Are any messages bundling multiple logical changes that should be separate commits?" It correctly identified that `fix: update film retrieval method to use db.session.get in collection and watchlist services` bundled two unrelated changes (an ORM method swap in two service files, and an unrelated blueprint-import-path fix in `app.py`). I checked that against the actual diff myself before acting on it — it was right — and split it into two commits (`fix: register watchlist blueprint from correct module path` and `fix: use db.session.get instead of deprecated Film.query.get`). A second bundling issue (the UUID type fix hidden inside the visibility-default commit) I found on my own, re-reading the grading rubric rather than via the AI check — worth noting since the AI check isn't a substitute for actually rereading your own history against the spec. Full details in the "Commit History Cleanup" section below.
- **Overall approach:** every design argument (Comments 4, 5, and the commit-hygiene check above) started as my own draft or my own manual verification; AI was used specifically to find gaps in reasoning or process compliance I'd already committed to on paper, not to originate the position. Where AI's critique didn't change my conclusion (Comment 5's core position), I said so explicitly rather than adopting a change just because a critique existed.

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` so it matches the `verb_to_noun` convention used elsewhere (e.g. `add_to_collection()`). Updated the docstring's summary line to match ("Add a film..." instead of "Save a film...").
**How I verified:** Ran a project-wide search for `save_to_watchlist` (`grep -rn "save_to_watchlist"`, excluding `.venv`) both before and after the change. Before the rename it turned up two call sites: the definition in `services/watchlist_service.py` and the import + call in `routes/watchlist/watchlist.py` (which does `from services.watchlist_service import save_to_watchlist, get_watchlist` and then `save_to_watchlist(user_id=..., film_id=...)`). I updated both. After the change, the same search returned zero matches, confirming no call sites were missed. Committed as its own commit (`68ad205` after the history cleanup described below; originally `d8da64d`).

## Comment 2 — Deduplication
**What I did:** Read `add_to_collection()` in `services/collection_service.py` to understand its dedup pattern: before inserting, it runs `CollectionEntry.query.filter_by(user_id=user_id, film_id=film_id).first()`, and if a row comes back it raises `AlreadyInCollectionError` instead of inserting a duplicate. I wrote the equivalent for the watchlist myself: added an `AlreadyInWatchlistError` exception class to `services/watchlist_service.py`, then in `add_to_watchlist()` (after the `FilmNotFoundError` check, before creating the entry) query `WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()` and raise `AlreadyInWatchlistError` if an entry already exists.
**How I verified:** Ran a small manual script against an in-memory test app: created a user and a film, called `add_to_watchlist()` once (succeeds, returns an entry), then called it again with the same `user_id`/`film_id` — confirmed it raised `AlreadyInWatchlistError` instead of inserting a second row. Also ran the full test suite (`pytest tests/ -v`) to confirm the existing collection tests still pass unaffected. Committed separately from the rename (`d3d4693` after the history cleanup described below; originally `0d25c62`).

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py`, modeled directly on `tests/test_collection.py`. I used `test_add_to_collection_nonexistent_film_raises` as the template: same `app` fixture (in-memory SQLite app via `create_app`), same `sample_user` fixture, and the same assertion shape — call the service function with a `film_id` that doesn't exist and assert it raises `FilmNotFoundError` via `pytest.raises`. The watchlist version is `test_add_to_watchlist_nonexistent_film_raises`, calling `add_to_watchlist()` instead of `add_to_collection()`.
**How I verified:** Ran `pytest tests/test_watchlist.py -v` — 1 passed. Then ran the full suite `pytest tests/ -v` — all 5 tests passed (4 existing collection tests + the new watchlist test). Committed the new test file on its own (`0625eef` after the history cleanup described below; originally `1dff66b`).

## Comment 4 — Default visibility
**My position:** Flip the default from `public=True` to `public=False` (private by default). This reverses my first instinct, after stress-testing it — see AI Usage.

**Reasoning:** My first draft argued for keeping `public=True` on the grounds that `CollectionEntry` has no visibility field at all, so "public by default" was already the app's implicit norm and a private watchlist would be an inconsistent outlier. That argument doesn't hold up: `CollectionEntry` having no visibility field isn't evidence of a deliberate "public" design decision — it's evidence that nobody has built a viewer for it yet, so its exposure behavior is simply undefined. You can't treat an accidental gap as precedent for a new default; if anything, the watchlist is the first place this specific decision is being made from scratch, which makes it the place to get right rather than the place to copy an oversight forward.

There's also a real difference in sensitivity between the two data types that my first draft glossed over: `CollectionEntry` is retrospective (films you've already watched — settled, past-tense fact), while `WatchlistEntry` is aspirational (films you're *considering* — genre picks, guilty pleasures, something tied to a mood you haven't processed yet). Intent-to-watch is arguably more revealing than a watched-history entry, precisely because it hasn't been filtered through "would I want this attributed to me."

The argument that actually decides it for me, though, is reversibility. There is currently no endpoint anywhere in the app that lets one user view another user's watchlist — so `public=True` has zero live exposure effect today. That makes it tempting to treat the default as low-stakes. But it's the opposite: it means every row created between now and whenever a discovery/social feature ships accumulates silently, and none of those users will have made an active choice about it. When that feature ships, it can't retroactively ask historical rows for consent — flipping the default forward at that point does nothing for data that already exists. Public-by-default is a one-way door disguised as a no-op. Private-by-default costs nothing today (nothing reads the field yet) and is the only choice that's still fully reversible tomorrow (turning a private entry public later is a deliberate, visible user action; turning already-exposed history private after the fact doesn't undo the exposure that already happened).

**Tradeoff acknowledged:** The real cost of defaulting to private is that it works against the feature's own premise. CineLog is a *community* film-tracking app, and the whole point of a `public` field on a watchlist is presumably to power a future "see what your friends want to watch next" discovery surface. Defaults are sticky — most users never revisit a toggle they didn't know existed — so defaulting private likely means the overwhelming majority of watchlists stay hidden forever, even after that feature ships, unless product actively invests in prompting users to opt in (a visible toggle at add-time, an onboarding nudge, etc.). That's a real, ongoing tax on the feature's growth/discovery value. I'm accepting that cost deliberately: a discovery feature that underperforms because defaults are conservative is a fixable growth problem we can iterate on with UI and prompts; a user finding out their aspirational, not-yet-vetted watchlist was broadcast without their say-so is a trust problem we can't walk back. Given the asymmetry — and given that this default is genuinely being set for the first time, not inherited — I'd rather start conservative and earn visibility deliberately than start permissive and hope nobody minds.

## Comment 5 — Sort order
**My position:** Sort `get_watchlist()` by `date_added` descending (newest first), matching the maintainer's preference. Implemented in `services/watchlist_service.py` (previously sorted alphabetically by `Film.title`), with `tests/test_watchlist.py::test_get_watchlist_returns_newest_first` verifying it.

**Reasoning:** My first draft leaned heavily on "consistency with `get_collection()`," which turned out to be a weaker argument than I gave it credit for — collection and watchlist share a `date_added` column name, but that doesn't automatically mean recency carries the same meaning in both: collection is a history log (recency = "what did I just finish"), while watchlist is a queue of intent (recency = "what did I last decide to add," which isn't obviously the same as "what I most want to watch next"). I'm not resting the argument on that shared-convention point anymore — it's a minor, secondary benefit (one sort behavior to learn instead of two), not the deciding one.

The actual reasoning is about what the watchlist is *for*: it's a working queue a user opens to decide "what do I feel like watching," not a catalog they alphabetically scan for a specific title (that lookup need is already served by `/films/`'s `genre`/`year` filters). The freshest addition is the one most likely to reflect a live, current reason the user has it in mind — a recommendation from a friend, a trailer just watched — and that's the one that should surface first when the list opens.

This is where I directly agree with the maintainer's stated reasoning — "most users want to see what they added recently" — but for a specific reason grounded in what CineLog's watchlist is used for, not just because it's a plausible-sounding UX default: a *watchlist* entry is added at the moment of a decision to watch something, and that decision is time-stamped by definition (you decided *just now*, prompted by something — a friend's recommendation, a trailer, browsing `/films/`). A *collection* entry, by contrast, timestamps a fact from the past that doesn't carry the same "still relevant to me right now" signal. So recency ordering isn't just consistent with collection's convention — it's actually a *stronger* fit for watchlist than for collection, because the reason a watchlist item was added is more likely to still be true at the moment it was added than a memory of when you finished watching something is.

**Engagement with reviewer's point:** I want to name two real gaps rather than wave them away. First: recency-sort has a "backlog rot" failure mode — if a user adds 15 films in one binge session and doesn't touch the watchlist for six months, that whole batch sits pinned at the top indefinitely, which doesn't actually track "current interest" either. I don't think this argues for alphabetical instead, though — alphabetical order doesn't fix forgetting, it just scatters the same stale batch throughout the list by title instead of pinning it at the top. Backlog rot is a missing-feature problem (no way to mark "not interested anymore," no stale-item nudge), not a sort-order problem, and neither ordering solves it on its own.

Second, and more honestly: alphabetical navigability is a real, *current* cost of this change, not a hypothetical one I can wave off. There is no pagination and no `?sort=` query parameter on this endpoint (or any endpoint in the app) today, so for a user with a long watchlist who wants to re-find a specific title, losing alphabetical order is an immediate regression, not a future tradeoff softened by a parameter that doesn't exist yet. I'm accepting that cost rather than pretending it's already mitigated — a `?sort=` option is a reasonable near-term follow-up, but it isn't built, and I'm not claiming otherwise in this PR. Given the choice between "recency by default, alphabetical lookup temporarily unsupported" and "alphabetical by default, recency permanently unsupported," I'd rather ship the former and treat the latter as a tracked gap, since recency better serves the primary use case (deciding what to watch now) while alphabetical only serves a secondary one (looking something specific up).

## Comment 6 — Rebase
**What conflicted:** Ran `git fetch origin` then `git rebase origin/main`. `origin/main` had merged a `refactor: migrate film IDs from integer to UUID` commit that changed `Film.id` and `CollectionEntry.film_id` from `db.Integer` to `db.String(36)`, and it never had a `WatchlistEntry` model at all (the watchlist feature only exists on this branch). When replaying my `fix: default watchlist entries to private` commit — which touches the tail of `models.py`, right after `CollectionEntry` — git couldn't line up the two histories: main's version of the file ends differently (no `WatchlistEntry` class) than the version my commit was written against, so it left conflict markers around the entire `WatchlistEntry` class instead of just the one line I'd actually changed (`public=True` → `False`).

Separately, an untracked, UTF-16-encoded `.gitignore` already sitting in my working tree (unrelated to any of my commits — leftover from an earlier session) blocked the rebase's initial checkout step, since `origin/main` has a tracked `.gitignore` with overlapping content and git won't silently overwrite an untracked file.

**How I resolved it:** For the `.gitignore` block: confirmed the untracked file's contents were a strict subset of `origin/main`'s tracked version (same ignores, minus one line), moved it aside (`.gitignore.local-backup`) rather than deleting it outright, let the rebase proceed and check out main's tracked `.gitignore`, then removed the now-redundant backup once I'd confirmed nothing was lost.

For the `models.py` conflict: kept the `WatchlistEntry` class (it only lives on this branch) and updated `WatchlistEntry.film_id` from `db.Integer` to `db.String(36)` so it matches the UUID type now used by `Film.id` and `CollectionEntry.film_id` on main — the actual "UUID conflict" the task called out. I also updated the stale docstring in `add_to_watchlist()` (`services/watchlist_service.py`) that still said `film_id (int): ID of the film. (Note: integer — pre-refactor)`, changing it to `film_id (str): UUID of the film.` to match reality; that line wasn't in conflict, but it was clearly documenting the pre-refactor assumption Comment 6 exists to close out. No other files conflicted — `routes/watchlist/watchlist.py`, the rest of `services/watchlist_service.py`, and `tests/test_watchlist.py` applied cleanly because none of them hard-code `film_id`'s type; they only ever pass it through as an opaque value.

**Note on commit structure:** when I first resolved this conflict mid-rebase, the UUID type fix and the docstring fix ended up bundled into the same commit as the (unrelated) visibility-default change, because resolving the conflict required reconstructing the whole `WatchlistEntry` class in one shot. On a later self-review against the grading rubric (which explicitly expects a dedicated `fix:` commit for the UUID update), I caught that bundling myself and split it out via another `git rebase -i` + `edit`, so there's now a standalone `fix: update WatchlistEntry film_id to UUID after main branch refactor` commit, separate from `fix: default watchlist entries to private`. See the Commit History Cleanup section below for the mechanics.

**How I verified no conflict remains:** After `git rebase --continue` finished, ran `pytest tests/ -v` — all 6 tests passed, including both watchlist tests, which exercise `add_to_watchlist()`/`get_watchlist()` against real `Film`/`User` rows and would surface a lingering type mismatch (e.g. a foreign-key join silently returning nothing) even though SQLite doesn't enforce column types strictly. Ran `grep -rn "db.Integer"` scoped to `film_id` across the repo (excluding `.venv`) and found no remaining hits. Confirmed history is linear with `git log --oneline --graph feature/watchlist ^origin/main` (single-parent commits only, no merge nodes) and `git log --merges feature/watchlist ^origin/main`, which returned empty — zero merge commits on the branch. (Commit hashes below reflect one more pass of cleanup after this — see next section.)

## Commit History Cleanup (`git rebase -i`)
Before opening the PR, I re-examined every commit on the branch relative to `origin/main` (`git log --oneline origin/main..HEAD`, 10 commits at the time) against CONTRIBUTING.md's rules: conventional prefixes only (`feat:`/`fix:`/`test:`/`docs:`/`refactor:`/`chore:`), and one logical change per commit.

**What I found and fixed via `git rebase -i HEAD~10`:**
- `added watchlist model and endpoint / fixed a bug / more changes` — three non-conventional, vague lines in one message. Reworded to `feat: add watchlist service functions and API endpoint`. (Checking the diff, this commit didn't actually add the `WatchlistEntry` model — that was already scaffolded in the repo's first commit — so I made sure the reworded message described what the commit actually changed: the service functions, the route, and the blueprint registration, not the model.)
- `rename: save_to_watchlist -> add_to_watchlist` — `rename:` isn't one of the allowed prefixes. Reworded to `fix: rename save_to_watchlist to add_to_watchlist per naming convention`.
- `feat: add deduplication check to add_to_watchlist` — a dedup guard on an existing function is closer to `fix:` (correcting missing-validation behavior) than `feat:` (a new feature/endpoint), so I reworded it to `fix: add deduplication check to prevent duplicate watchlist entries`.
- The two `docs:` commits kept their prefix but got more accurate summaries of what was actually in the diff at that point (`docs: add pr-response.md documenting Comments 1-5`, `docs: add Comment 6 rebase writeup to pr-response.md`).

**AI check:** Per the instructions, I gave a fresh AI instance (no prior context on this branch) the `git log --oneline` output plus the full diff of the one commit I was least sure about — `fix: update film retrieval method to use db.session.get in collection and watchlist services` — and asked exactly: "Do these commit messages follow conventional commit format? Are any messages bundling multiple logical changes that should be separate commits?"

It confirmed all prefixes were valid, but flagged that this one commit bundled two unrelated changes: (1) switching `Film.query.get()` to `db.session.get()` in `collection_service.py` and `watchlist_service.py` (a real single logical change, same fix applied consistently), and (2) an unrelated one-line fix in `app.py` correcting the watchlist blueprint's import path (`from routes.watchlist import watchlist_bp` → `from routes.watchlist.watchlist import watchlist_bp`) — a module-layout fix the commit message never mentioned. I verified this myself against the actual diff before acting on it (the app.py hunk really is unrelated to the ORM method change) and split the commit in two via `git rebase -i` + `edit`: `fix: register watchlist blueprint from correct module path` and `fix: use db.session.get instead of deprecated Film.query.get`.

**A second bundling I found myself, not via the AI check:** re-reading the grading rubric afterward, I noticed it expected a dedicated commit describing the UUID update (e.g. `fix: update film IDs to UUID format after main refactor`), and my history didn't have one — the UUID type fix for `WatchlistEntry.film_id` was still bundled inside `fix: default watchlist entries to private`, a leftover from how I resolved that commit's rebase conflict in Comment 6 (reconstructing the whole class in one shot necessarily combined both changes at the time). I split that one too, via the same `edit`-and-recommit approach: first committing the UUID type fix and docstring correction on their own (`fix: update WatchlistEntry film_id to UUID after main branch refactor`, restoring `public=True` as it was before Comment 4's fix, since flipping that default is a separate change), then re-committing the one-line `public=True → False` flip by itself.

**Final verification:** `pytest tests/ -v` (6 passed), `git log --merges origin/main..HEAD` (empty — no merge commits), and `git log --oneline origin/main..HEAD`:

```
6ff507a docs: add commit-history cleanup notes, PR description, and AI usage summary
fb5ec42 docs: add Comment 6 rebase writeup to pr-response.md
16a7ce1 docs: add pr-response.md documenting Comments 1-5
c128d2b fix: default watchlist entries to private
0bff6cf fix: update WatchlistEntry film_id to UUID after main branch refactor
f8d13b6 fix: sort get_watchlist by date added, newest first
2ef205e fix: add missing Film<->WatchlistEntry relationship
0625eef test: add test_add_to_watchlist_nonexistent_film_raises
d3d4693 fix: add deduplication check to prevent duplicate watchlist entries
68ad205 fix: rename save_to_watchlist to add_to_watchlist per naming convention
cbfedc2 fix: use db.session.get instead of deprecated Film.query.get
b00f892 fix: register watchlist blueprint from correct module path
9bd9bfb feat: add watchlist service functions and API endpoint
```

(Note: these hashes will change again once this documentation commit itself is added to the branch, since rewriting history reassigns every descendant hash — that's expected with `rebase -i` and is why the doc references "after the history cleanup" rather than hard-coding a hash that outlives this commit.)

*(Note: I don't have a way to take an actual screen-capture image from this environment — the block above is the real `git log --oneline` output, not a mockup. Swap in an actual screenshot of this output before final submission if the assignment requires an image file rather than text.)*

## PR Description

### What this feature does
Adds a **watchlist** to CineLog: a per-user list of films they intend to watch later, distinct from `collection` (films already watched). Two endpoints, mirroring the shape of the existing collection feature:

- `GET /watchlist/<user_id>` — returns the user's watchlist, sorted by date added (newest first).
- `POST /watchlist/<user_id>/add` — adds a film (`{"film_id": "<uuid>"}`) to a user's watchlist and returns the created entry (`201`).

Each entry tracks `date_added` and a `public` flag (currently unused by any endpoint — no viewer for other users' watchlists exists yet, but the field is there for a future "see what your friends want to watch" discovery feature). Duplicate adds and adds for a nonexistent film are both rejected at the service layer (`AlreadyInWatchlistError`, `FilmNotFoundError`).

### Design decisions
1. **Visibility default — `WatchlistEntry.public` defaults to `False` (private).** No feature currently reads this field to expose one user's watchlist to another, so nothing observable changes today either way — but the choice still matters because it's effectively permanent for every row created before a future discovery feature ships (that feature can't retroactively ask existing rows for consent). I optimized for user trust over immediate feature growth: private-by-default costs nothing now and is the only reversible choice going forward. Full reasoning and the counterargument I weighed against are in Comment 4 above.
2. **Sort order — `get_watchlist()` sorts by `date_added` descending (newest first),** not alphabetically by title. The watchlist is a queue of current intent ("what do I feel like watching"), and the most recently added film best reflects that; alphabetical lookup is a real but secondary need better served later by an opt-in sort parameter. Full reasoning and the tradeoffs I'm accepting (backlog rot, no alphabetical lookup yet) are in Comment 5 above.

### How to manually test
There's no admin endpoint for creating users or films (films are meant to be seeded, per `routes/films.py`'s docstring), so seed one user and one film once via the app's own context before hitting the HTTP endpoints:

```bash
pip install -r requirements.txt
python -c "
from app import create_app, db
from models import User, Film
app = create_app()
with app.app_context():
    u = User(username='demo', email='demo@example.com')
    f = Film(title='Demo Film', year=2024, genre='Drama')
    db.session.add_all([u, f])
    db.session.commit()
    print('user_id:', u.id)
    print('film_id:', f.id)
"
```

Then, in a separate terminal, start the app and exercise the endpoints with the printed IDs (`localhost:5000`):

```bash
python app.py
# in another terminal, substitute the user_id / film_id printed above:
curl http://localhost:5000/watchlist/<user_id>
# -> [] (empty watchlist)

curl -X POST http://localhost:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_id>"}'
# -> 201, entry JSON with "public": false (confirms Comment 4's private-by-default)

curl http://localhost:5000/watchlist/<user_id>
# -> the one film, confirming it now shows up in the list

# add a second film the same way, then re-check the list — the most
# recently added film should now be first (confirms Comment 5's
# date_added-descending sort, not alphabetical)
```

**Known limitation surfaced by manual testing, not fixed in this PR:** `routes/watchlist/watchlist.py` doesn't currently catch `FilmNotFoundError` or `AlreadyInWatchlistError` the way `routes/collection.py` catches their collection equivalents — so POSTing a nonexistent `film_id`, or the same `film_id` twice, currently returns a raw `500` instead of a clean `404`/`409`. None of the six review comments this PR addresses asked for route-level error handling, so I didn't add it here, but it's a natural follow-up now that the service layer raises those exceptions.
