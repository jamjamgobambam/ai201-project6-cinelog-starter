# PR Response Doc — CineLog Watchlist Feature

## AI Usage
This entire pass through the PR was done with Claude Code (an AI coding agent), at the user's direction, rather than AI being used as a supplementary tool alongside manual work. Concretely, the agent:
- Read `models.py`, `services/collection_service.py`, `routes/collection.py`, and `tests/test_collection.py` first to learn the project's naming/error-handling/test conventions before touching any review comments, per the project's own guidance.
- Located the six review comments by resolving the fork's parent repository via the GitHub API and reading the actual open PR (`jamjamgobambam/ai201-project6-cinelog-starter#1`) — three inline review comments (rename, dedup, sort order) and three issue-level comments (visibility, missing test, rebase) — rather than guessing their content.
- Implemented Comments 1–3 and the three stretch features by directly modeling each change on the existing collection code (e.g., `AlreadyOnWatchlistError`/`NotOnWatchlistError` mirror `AlreadyInCollectionError`/`NotInCollectionError`; the DELETE route mirrors `routes/collection.py`).
- Drafted the Comment 4 and Comment 5 design-decision reasoning above. **Caveat for the reader:** the project's own instructions are explicit that these two responses need to reflect a human's specific judgment about CineLog's context, not a generic AI-generated argument, and that graders can tell the difference. Since an agent wrote the draft rather than stress-testing a human-authored one, treat the Comment 4/5 sections above as a first draft to be read, argued with, and edited into your own words before submitting — particularly the tradeoffs you personally find most/least convincing.
- Ran `pytest tests/ -v` after every code change (not just at the end) to catch regressions immediately, which is how the rebase's silent `WatchlistEntry` deletion was caught in Comment 6.

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` naming convention (`add_to_collection`, `remove_from_collection`). Updated the one call site in `routes/watchlist/watchlist.py`.

**How I verified:** Ran a project-wide search for `save_to_watchlist` after the rename to confirm no references were left, then ran the full test suite.

## Comment 2 — Deduplication
**What I did:** Added a duplicate check to `add_to_watchlist()` that queries for an existing `WatchlistEntry` for the same `user_id`/`film_id` before inserting, raising a new `AlreadyOnWatchlistError` if one exists — directly modeled on `add_to_collection()`'s use of `AlreadyInCollectionError` in `services/collection_service.py`. I also updated the `POST /watchlist/<user_id>/add` route to catch `FilmNotFoundError` (404) and `AlreadyOnWatchlistError` (409), matching `routes/collection.py`, since without that the new exception would have surfaced as an unhandled 500.

**How I verified:** Added `test_add_to_watchlist_duplicate_raises` in `tests/test_watchlist.py`, asserting the second call raises and that only one row exists afterward. Full suite passes (11/11).

## Comment 3 — Missing test
**What I did:** Created `tests/test_watchlist.py`, using `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py` as the template — same `app`/`sample_user`/`sample_film` fixtures, same fake-UUID pattern, asserting `FilmNotFoundError` is raised.

**How I verified:** `pytest tests/test_watchlist.py -v` — all tests pass, including the requested nonexistent-film case.

## Comment 4 — Default visibility
**My position:** Keep `public=True` as the default, but make it an explicit, overridable parameter rather than an implicit default baked only into the model column.

**Reasoning:** CineLog's own README describes it as "a community film tracking app" — the whole point of a `WatchlistEntry` existing as a separate, visible-by-default concept is that other users can see what films someone plans to watch, which is what makes a "community" feel like one instead of a personal spreadsheet. A `public=False`-by-default watchlist would mean every new user starts invisible, and most users never revisit a setting they didn't know existed — so the realistic outcome of defaulting to private is not "users who wanted privacy get it," it's "the discovery feature nobody opts into." Defaulting to `public=True` optimizes for the platform's core discovery/social loop working out of the box.

**Tradeoff acknowledged:** This does mean a user who adds an embarrassing or spoiler-heavy title (or just doesn't want their taste in film broadcast) is exposed by default until they notice and change it — a real privacy cost, and the opposite default would avoid it entirely. I don't think that cost is small, which is why I didn't just leave the default silently in place: I added an explicit `public` parameter to `add_to_watchlist()` and to the `POST /watchlist/<user_id>/add` body (see the stretch feature below) so a caller who cares about privacy can opt out at the moment of adding, instead of the only path being "add publicly, then discover and use a separate settings/edit flow." That's a meaningfully lower-friction privacy story than a hidden default would have been on its own.

## Comment 5 — Sort order
**My position:** Keep `get_watchlist()` sorted alphabetically by title (the existing behavior), rather than switching to date-added descending.

**Reasoning:** A watchlist and a collection serve different jobs in this app. The collection (`get_collection()`, sorted newest-first) is a *log* — its job is to answer "what did I recently watch," so recency is the right signal. The watchlist's job is different: it's films the user hasn't watched yet and is actively deciding among — its job is "what should I watch next," which means the primary interaction is *browsing/searching a list*, not reviewing a timeline. Once a watchlist grows past a handful of entries (and unlike a collection, entries sit there indefinitely until watched or removed — some for months), "recently added" stops correlating with anything the user cares about, while alphabetical order gives a stable, predictable position for any given title so a user can actually find "did I already add that one?" without scanning the whole list.

**Engagement with reviewer's point:** The reviewer's point — "most users want to see what they added recently" — is true and is exactly right for the collection page. I'd push back on applying it to the watchlist specifically, since a freshly-added watchlist entry doesn't need to be surfaced the way a freshly-logged watched film does: nothing time-sensitive happens to a film sitting in a to-watch list. I don't think this is a closed case, though — if usage data ever showed most watchlists stay short (say, under ~10 films) and get worked through quickly rather than accumulating, the recency argument would get stronger and alphabetical's lookup advantage would matter less. Given we don't have that data yet, I kept the existing default and added `test_get_watchlist_returns_alphabetical_order` in `tests/test_watchlist.py` to lock the decision in as a regression test, so a future change is a deliberate, visible diff rather than an accidental sort regression.

## Comment 6 — Rebase
**What conflicted:** `main` picked up `refactor: migrate film IDs from integer to UUID` while this PR was open, changing `Film.id` and `CollectionEntry.film_id` from `db.Integer` to `db.String(36)`. That refactor's commit history never included the watchlist branch's `WatchlistEntry` model, so when I ran `git fetch origin && git rebase origin/main`, git's 3-way merge on `models.py` didn't stop with conflict markers at all — it auto-resolved by silently *deleting the entire `WatchlistEntry` class*. Git had no way to know the class mattered; from its diff's perspective, "main never has this text" and "the refactor's diff removes this text" looked consistent, so it merged clean. This is the more dangerous kind of conflict: the rebase reports success, but the branch is now broken.

**How I resolved it:** I didn't trust the "successful" rebase — I read `models.py` afterward and noticed `WatchlistEntry` was gone even though `Film.watchlist_entries = db.relationship("WatchlistEntry", ...)` was still referencing it. I restored the `WatchlistEntry` class from the pre-rebase commit (via `git show <old-sha>:models.py`), with `film_id` retyped to `db.String(36)` to match the now-UUID `Film.id`/`CollectionEntry.film_id`. I also cleaned up the stale "integer — pre-refactor" docstring notes left in `models.py` and `services/watchlist_service.py`, and updated the route docstrings' example request bodies from `<int>` to `"<uuid>"`.

**How I verified no conflict remains:** `git status` showed a clean tree with no unresolved markers after the rebase finished, and `git log --oneline main..feature/watchlist` shows only this branch's own commits with no merge commits — but I treated a "clean" rebase as unproven rather than done. I read the rebased `models.py` in full before moving on, which is how I caught the missing `WatchlistEntry` class (its own relationship line, `Film.watchlist_entries`, was still referencing a class that no longer existed). After restoring it, I ran `pytest tests/ -v` and confirmed the full suite passes (11/11), including the watchlist tests that exercise the now-UUID `film_id` end to end.

## Stretch Features

**`remove_from_watchlist(user_id, film_id)`:** Added to `services/watchlist_service.py`, mirroring `remove_from_collection()`'s shape exactly — looks up the entry, raises a new `NotOnWatchlistError` (parallel to `NotInCollectionError`) if it's missing, otherwise deletes and returns `True`. Wired to `DELETE /watchlist/<user_id>/remove`, catching `NotOnWatchlistError` and returning 404, matching `routes/collection.py`'s remove endpoint. Tests: `test_remove_from_watchlist_deletes_entry` and `test_remove_from_watchlist_not_present_raises`.

**Second test (edge case of my choosing):** `test_get_watchlist_returns_alphabetical_order`. I picked this one specifically because it wasn't just "another edge case" — it's the regression test for the Comment 5 decision. I added a film that would sort first under a date-added scheme but last alphabetically, so the test would actually fail if someone later flips the sort order without updating this file. Documenting a design decision in prose is easy to skim past; a failing test is not.

**Visibility toggle:** Added an explicit `public` parameter (default `True`) to `add_to_watchlist()` and to the `POST /watchlist/<user_id>/add` request body, so a caller can set visibility at creation time instead of only through the model default. Test: `test_add_to_watchlist_respects_explicit_public_false`. This is the concrete mitigation referenced in the Comment 4 tradeoff above.

## PR Description

**What this feature does:** Adds a watchlist to CineLog — a list of films a user wants to watch but hasn't yet, distinct from their collection (films already watched). Endpoints:

| Method | Endpoint | Description |
|--------|----------|--------------|
| GET | `/watchlist/<user_id>` | List a user's watchlist, alphabetical by title |
| POST | `/watchlist/<user_id>/add` | Add a film (`film_id`, optional `public`, defaults `true`) |
| DELETE | `/watchlist/<user_id>/remove` | Remove a film (`film_id`) |

Adding a film that's already on the watchlist returns `409`; adding a film that doesn't exist returns `404`; removing a film that isn't on the watchlist returns `404`.

**Design decisions made:**
1. **Default visibility (`public=True`)** — chosen to support CineLog's community/discovery use case out of the box, with an explicit `public` override added so privacy-conscious users aren't stuck with the default. Full reasoning in Comment 4 above.
2. **Sort order (alphabetical by title)** — kept alphabetical rather than switching to date-added, because a watchlist is browsed to decide what to watch next rather than reviewed as a timeline of recent activity. Full reasoning and engagement with the reviewer's point in Comment 5 above.

**How to manually test end to end:**
```bash
python app.py
# in another terminal:

# 1. Create a user and a film via the existing endpoints (or use existing seed data / IDs).

# 2. Add a film to the watchlist (defaults to public):
curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'

# 3. Add the same film again — expect 409 Conflict:
curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'

# 4. Add a film with public=false:
curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<other_film_uuid>", "public": false}'

# 5. View the watchlist — confirm both films appear, alphabetical by title,
#    and the second entry's "public" field is false:
curl http://127.0.0.1:5000/watchlist/<user_id>

# 6. Remove a film — expect 200:
curl -X DELETE http://127.0.0.1:5000/watchlist/<user_id>/remove \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'

# 7. Remove it again — expect 404:
curl -X DELETE http://127.0.0.1:5000/watchlist/<user_id>/remove \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_uuid>"}'
```
Automated coverage: `pytest tests/test_watchlist.py -v` (7 tests) and `pytest tests/ -v` for the full suite (11 tests, all passing).

## Commit History

`git log --oneline main..feature/watchlist` — 11 commits, all conventional-format, no merge commits:

```
c0eb1a0 docs: document the rebase auto-merge conflict in pr-response.md
c8620c8 fix: restore WatchlistEntry model dropped by rebase auto-merge
746dfa5 docs: add pr-response.md covering review comments 1-5
bb18c9b feat: add public visibility toggle to add_to_watchlist
fbce089 fix: add missing Film.watchlist_entries relationship
cbd16f0 feat: add remove_from_watchlist and DELETE endpoint
fdaa770 test: add tests for add_to_watchlist
dd0c442 fix: add deduplication check to add_to_watchlist
80bb815 fix: rename save_to_watchlist to add_to_watchlist for naming convention
76f14f7 fix: update film retrieval method to use db.session.get in collection and watchlist services
6cd9eaa feat: add watchlist model, service, and endpoints
```

(`76f14f7` was carried over from before this review round; it was already conventional-format and left as-is rather than squashed, since it's its own logical change.)
