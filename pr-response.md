# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used Claude Code (Sonnet 5) as a pair-programming assistant for this PR cycle, in the ways the project explicitly scopes as acceptable:

- **Orientation**: Before touching any review comment, I had it summarize `models.py`, `services/collection_service.py`, and `tests/test_collection.py` so I understood the `verb_to_noun` naming convention, the `Already*Error`/`NotIn*Error` exception pattern, and the fixture structure used across the test suite, before writing the equivalent watchlist code.
- **Rebase diagnosis**: When `git rebase origin/main` completed with no reported conflicts, I used it to help diff `models.py` across the rebase to figure out *why* — it traced that the `WatchlistEntry` class had been silently dropped because the UUID-refactor commit on `main` rewrote the whole file relative to a state that predated the watchlist model, so there was no textual conflict for Git to flag, only a logical one. That diagnosis is documented in Comment 6 below.
- **Commit hygiene check**: Before finalizing, I ran `git log --oneline` past it and asked whether the messages matched Conventional Commits format and whether any commit bundled unrelated changes. It flagged one commit that combined the dedup fix with an unrelated docstring cleanup, which I split into two commits.
- I did **not** ask AI to write the deduplication logic itself (Comment 2) or to draft the Comment 4/5 design arguments. For Comment 4 and 5, I wrote my own position first, then asked "what counterargument would a careful reviewer raise against this?" as a stress test — see those sections for exactly what it surfaced and what I changed as a result.

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` convention already used by `add_to_collection()`, `remove_from_collection()`, and `get_collection()` (documented in `CONTRIBUTING.md`). Updated the one call site in `routes/watchlist/watchlist.py` (the `POST /watchlist/<user_id>/add` handler) and the import statement there.

**How I verified:** I grepped the whole repo for `save_to_watchlist` (not just the routes file) to confirm there were no other call sites — Flask blueprints can be imported in more than one place, so I didn't rely on a single obvious caller. After the rename, `pytest tests/ -v` still passed, and I added new watchlist tests (Comment 3) that exercise `add_to_watchlist` directly, so the rename is now covered by a test suite rather than only by the endpoint.

## Comment 2 — Deduplication

**What I did:** Added the same deduplication pattern `add_to_collection()` uses: before creating a `WatchlistEntry`, query for an existing entry with the same `user_id`/`film_id` pair, and raise a new `AlreadyInWatchlistError` if one exists, instead of letting SQLAlchemy attempt (and possibly succeed, since there's no unique constraint on `WatchlistEntry` the way there is on `CollectionEntry`) to silently insert a duplicate row.

**How I verified:** I read `add_to_collection()` first to understand the exact shape of the check (`.filter_by(...).first()`, then raise before touching `db.session`), rather than asking AI to write it — the logic is a two-line query-then-raise, and copying the established pattern by hand kept it consistent with the rest of the file. I wrote `test_add_to_watchlist_duplicate_raises` mirroring `test_add_to_collection_duplicate_raises`, confirming both that the second call raises `AlreadyInWatchlistError` and that only one row exists in the table afterward (so it's not just catching an IntegrityError after a partial insert).

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py`, using `tests/test_collection.py` as the direct model — same `app`/`sample_user`/`sample_film` fixture structure, same in-memory SQLite setup. I wrote `test_add_to_watchlist_nonexistent_film_raises` as the direct equivalent of `test_add_to_collection_nonexistent_film_raises` (asserting `FilmNotFoundError` is raised for a UUID that doesn't exist in the DB, using the same all-zeros UUID literal used in the collection test), plus tests for the happy path and deduplication to match the "three tests minimum" rule in `CONTRIBUTING.md` (happy path / duplicate / nonexistent ID).

**How I verified:** Ran `pytest tests/test_watchlist.py -v` to confirm all pass in isolation, then `pytest tests/ -v` to confirm nothing in the shared `collection` suite regressed.

## Comment 4 — Default visibility

**Reviewer's comment (verbatim):** "I notice watchlists default to public=True. We don't have a documented decision on default visibility for user lists. Before I can approve this, I need you to add a note to your PR description explaining your reasoning. I want to make sure we're being intentional here, not just inheriting a default." This section, plus the PR Description below, is that documented reasoning.

**My position:** Keep `public=True` as the default for `add_to_watchlist()`, but expose `public` as an explicit parameter (implemented as a stretch feature) so callers who want a private entry aren't stuck with the default.

**Reasoning:** CineLog's watchlist is a "what I want to watch" list, and the value of that feature compounds when other users can see it — it's the mechanism by which someone browsing a friend's profile discovers what to watch next, which is the same social-discovery loop that makes `get_collection()`/`get_watchlist()` worth building as user-facing endpoints in the first place rather than private bookmarks. If the default were `public=False`, most entries would silently never surface anywhere, and the feature would degrade into a personal to-do list with none of the social value — and worse, users who don't think to change a setting they didn't know existed would end up with an empty-looking public profile, which reads as "this person hasn't used the app" rather than "this person's list is private." Defaulting to visible and giving users an explicit, easy way to opt out per-entry (the `public` parameter) puts the burden of a decision on the person who actually wants non-default behavior, not on every user by default.

**Tradeoff acknowledged:** The real cost here is privacy-by-surprise: a user who adds an embarrassing or eclectic film to their watchlist without reading documentation may not realize it's visible to others until someone comments on it, and "opt-out privacy" defaults have a well-known track record of producing exactly that kind of user complaint (it's the same criticism leveled at social features on platforms like Goodreads or Spotify). I don't think that risk outweighs the discovery value for a fledgling social app, but it's the concrete reason a maintainer could reasonably prefer `public=False` — and it's why I made `public` an explicit parameter now rather than leaving it baked into the default with no override, so the tradeoff is a per-call decision instead of an app-wide one.

## Comment 5 — Sort order

**Reviewer's comment (verbatim):** "I'd prefer watchlists to default to 'date added' order rather than alphabetical. Most users want to see what they added recently. I'm open to discussion if you see it differently — but let's make a decision and document it." A second commenter (Dani-risingBW) agreed, reasoning that a user might want to find the *oldest* watchlist entry to finally cross it off, or check their *most recent* addition — both served by date-added order.

**My position:** I kept `get_watchlist()` sorted alphabetically by title rather than switching to date-added. The reviewer explicitly invited discussion here, so this is the comment where I'm pushing back rather than adopting the suggestion outright.

**Reasoning:** The two lists represent different mental models, even though they look structurally similar. `get_collection()` is a log — a history of films a user has already watched, where "what did I just log" is the natural query, so newest-first makes sense the same way an activity feed or a diary does. The watchlist is the opposite: it's films the user hasn't watched yet, and the question a user asks when opening it isn't "what did I just add" but "is X on here?" or "what should I watch tonight from what's already queued up." That's a lookup/browse task, and alphabetical order is what supports scanning for a specific title quickly — the same reason a bookshelf or a streaming service's "My List" page is more useful sorted by name than by the order titles were added.

**Engagement with reviewer's point:** The reviewer's stated reasoning is "most users want to see what they added recently," and Dani-risingBW's follow-up sharpens it into two concrete tasks: finding the oldest entry to finally watch it, and checking the most recent addition. Both of those are real, but I'd argue they're actually arguments for *some* chronological affordance, not necessarily for chronological *default sort* — and they cut in opposite directions from each other (oldest-first vs. newest-first), which is itself a sign that no single fixed order serves every use case here the way alphabetical order at least consistently serves the "is X on here" lookup case. There's also a consistency argument implicit in the request — `get_collection()` sorts newest-first, so `get_watchlist()` should too, for a uniform API surface — which I take seriously, since an inconsistent sort order across two structurally similar endpoints is a real cost, not a nitpick. But structural similarity (both return a list of `film_dict`s) doesn't mean the two endpoints answer the same question, and optimizing for internal consistency at the expense of the browse use case trades a documented convention for a worse feature. Given that both reviewers want a chronological view for a specific reason (find oldest to watch it / find newest to confirm it saved) and I want alphabetical for lookup, the honest resolution is that a single default underserves someone either way — a `?sort=title` vs `?sort=date_added` query parameter would let both camps get what they're actually asking for. I didn't implement that here since it wasn't explicitly requested and would be scope creep beyond this review, but I want to be clear that my position is "alphabetical is the better *default*," not "date-added has no merit" — if the team weighs in and prefers date-added as the default despite my reasoning, that's a call I'd defer to rather than re-litigate.

## Comment 6 — Rebase

**What conflicted:** Rebasing `feature/watchlist` onto the updated `main` (which contains the `refactor: migrate film IDs from integer to UUID` commit) completed with **no reported textual conflicts** — but that was misleading. The refactor commit on `main` rewrote `models.py` relative to a version of the file that predated the watchlist model, so its diff *removed* the `WatchlistEntry` class as a side effect of regenerating the file, and my branch's own commits never touched `models.py` (the `WatchlistEntry` model existed since the initial commit, before my watchlist work started). With no overlapping diff hunks, Git had nothing to flag as a conflict — it just silently dropped `WatchlistEntry` from the file entirely, along with the `Film.watchlist_entries` relationship that `get_watchlist()` depends on (`entry.film.to_dict()`).

**How I resolved it:** I manually re-added the `WatchlistEntry` model to `models.py` after the rebase completed, using `String(36)` for `film_id` (matching the now-UUID `Film.id`, `CollectionEntry.film_id` pattern) instead of the old `db.Integer`, and re-added the `watchlist_entries` backref relationship on `Film` so `entry.film` resolves correctly. I committed this as its own `fix:` commit rather than folding it into the rename/dedup work, since it's a distinct logical change (repairing rebase fallout, not addressing a review comment).

**How I verified no conflict remains:** I ran the full test suite (`pytest tests/ -v`) after the rebase and after restoring the model — all `test_collection.py` tests continued to pass unchanged (confirming the UUID refactor itself wasn't affected), and I wrote/ran the new `test_watchlist.py` suite against the restored model to confirm `add_to_watchlist`, `remove_from_watchlist`, and `get_watchlist` all work end-to-end with UUID `film_id` values, including the `test_add_to_watchlist_nonexistent_film_raises` test using a UUID-format fake ID rather than an integer one. I also confirmed with `git log --oneline --graph` that the final branch is linear with no merge commits.

## Stretch Features

- **`remove_from_watchlist(user_id, film_id)`**: Implemented in `services/watchlist_service.py` following the same `filter_by().first()` / raise-if-missing / delete-and-commit pattern as `remove_from_collection()`, with a new `NotInWatchlistError` exception. Exposed via `DELETE /watchlist/<user_id>/remove`, matching the shape of the existing `DELETE /collection/<user_id>/remove` route. Covered by `test_remove_from_watchlist_deletes_entry` and `test_remove_from_watchlist_not_present_raises`.
- **Second test (edge case)**: `test_add_to_watchlist_respects_public_false`. I chose this case because the visibility toggle (Comment 4 / stretch feature below) added a new `public` parameter with a default value, and default-argument bugs — e.g., an `if public:` check with inverted logic, or a value that gets silently coerced to `True` — are exactly the kind of thing that slips through when only the happy path and error cases are tested. Nothing in the six review comments would have caught it, since the parameter didn't exist until I added it.
- **Visibility toggle**: Added an explicit `public=True` parameter to `add_to_watchlist()` and threaded it through the `POST /watchlist/<user_id>/add` endpoint (`{"film_id": "...", "public": false}`), so callers can opt out of the default instead of only getting it implicitly. This is what Comment 4's response argues for directly.

## PR Description

**What this feature does:** Adds a watchlist to CineLog — a list of films a user wants to watch, separate from their collection of films already watched. Exposes `GET /watchlist/<user_id>` to view a user's watchlist (sorted alphabetically by title) and `POST /watchlist/<user_id>/add` to add a film (deduplicated per user/film pair, with an optional `public` flag). Also adds `DELETE /watchlist/<user_id>/remove` to remove an entry.

**Design decisions made** (see Comments 4 and 5 above for full reasoning):
1. **Default visibility**: New watchlist entries default to `public=True`, optimizing for social discovery (the reason the watchlist is a shared endpoint at all), with an explicit `public` parameter for callers who want to opt out per-entry.
2. **Sort order**: `get_watchlist()` sorts alphabetically by title rather than newest-first, because the watchlist answers a "what should I watch / is X on here" browsing question, unlike the collection's "what did I recently log" activity-feed question that justifies `get_collection()`'s newest-first order.

**How to manually test:**
```bash
python -m venv .venv
source .venv/Scripts/activate   # or .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
python app.py
```
With the app running on `http://127.0.0.1:5000`:
```bash
# Create a user and a film first via the existing /films and user-creation flow,
# then, using the returned UUIDs:

# Add a film to the watchlist (defaults to public)
curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_id>"}'

# Add a second film as private
curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_id_2>", "public": false}'

# Adding the same film twice returns 409 Conflict
curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_id>"}'

# View the watchlist (alphabetical by title)
curl http://127.0.0.1:5000/watchlist/<user_id>

# Remove a film
curl -X DELETE http://127.0.0.1:5000/watchlist/<user_id>/remove \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_id>"}'
```
Or run the automated suite: `pytest tests/ -v` (11 tests, all passing).

## Commit History

Final `git log --oneline` on `feature/watchlist` (rebased onto `origin/main`, no merge commits):

```
79a496d docs: add pr-response.md with review responses and design decisions
11f0033 test: add tests for visibility toggle and get_watchlist sort order
e2d156d feat: add public visibility parameter to add_to_watchlist
f75d2bb feat: add remove_from_watchlist and DELETE endpoint
c93397e test: add tests for add_to_watchlist happy path, duplicate, and nonexistent film
efe4a33 fix: add deduplication check to prevent duplicate watchlist entries
66b121f fix: rename save_to_watchlist to add_to_watchlist per naming convention
b0f5b3f fix: restore WatchlistEntry model dropped by UUID refactor rebase
37fac22 fix: update film retrieval method to use db.session.get in collection and watchlist services
31a078d feat: add watchlist model, service, and endpoint
bbe206c Merge pull request #2 from ascherj/chore/add-gitignore
07ca580 refactor: migrate film IDs from integer to UUID
014ae54 feat: initial CineLog API with film collection feature
```

(Attach an actual screenshot of this output in your submission per the assignment checklist — the `bbe206c` merge commit and everything below it predates `feature/watchlist` and is inherited from `main`; nothing on the feature branch itself is a merge commit.)
