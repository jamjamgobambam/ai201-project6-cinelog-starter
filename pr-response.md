 i

# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used Claude Code (Claude Sonnet 4.6) throughout this project in the following ways:

**Codebase orientation:** At the start, I asked the AI to read the README and existing code to get up to speed on the project structure, existing patterns (service layer, blueprints, naming conventions), and what each comment was asking for.

**Understanding the conflict:** When the rebase hit a conflict in `models.py`, I didn't know what the conflict markers meant or how to resolve them. The AI explained that main had refactored `Film` IDs from integers to UUIDs while the feature branch still used `db.Integer` for `film_id` in `WatchlistEntry`, and walked me through how to resolve it.

**Stress-testing design arguments (Comments 4 and 5):** For Comment 4, I initially argued that `public=True` was the right default because CineLog is a community app, similar to how LinkedIn defaults profiles to public. The AI pushed back, pointing out that the LinkedIn analogy doesn't map cleanly — a watchlist is a personal queue, not a social activity, and the asymmetry of harm favours defaulting to private. That counterargument changed my position to `public=False`. For Comment 5, I initially agreed with the reviewer that `date_added` descending was better. The AI challenged this by noting that a watchlist is a queue, not a log, and alphabetical order is more practical for browsing. I revised my position back to alphabetical. In both cases the AI's counterarguments were what I needed — my final reasoning builds directly on those challenges rather than just repeating what the AI said.

**Verifying commit format:** I pasted my `git log --oneline` output and asked the AI whether the messages followed conventional commit format and whether any commits bundled multiple logical changes. This confirmed the history was acceptable after the reword.

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` and updated the one call site in `routes/watchlist/watchlist.py` where it was both imported and called.
**How I verified:** Ran a project-wide search for `save_to_watchlist` across the codebase — no matches found, confirming all references were updated.

## Comment 2 — Deduplication

**What I did:** Added `AlreadyInWatchlistError` to `services/watchlist_service.py` and added a duplicate check in `add_to_watchlist()` before inserting. Added a `UniqueConstraint` on `(user_id, film_id)` to the `WatchlistEntry` model as a database-level safety net. Updated the route to catch both `FilmNotFoundError` (404) and `AlreadyInWatchlistError` (409).
**How I verified:** Ran the full test suite — all 4 existing collection tests passed, confirming no regressions.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py` following the same fixture and assertion structure as `test_collection.py`. Added `test_add_to_watchlist_nonexistent_film_raises` to verify that passing a non-existent film ID raises `FilmNotFoundError` rather than a database integrity error.
**How I verified:** Ran `pytest tests/test_watchlist.py -v` — test passed.

## Comment 4 — Default visibility

**My position:** Changed to `public=False` as the default.
**Reasoning:** A watchlist is a personal queue of films a user intends to watch — it's not an activity performed for others. The asymmetry of harm matters here: if the default is public and a user doesn't notice, their data is exposed without their knowledge. If the default is private and a user doesn't notice, they simply miss out on community visibility. Unexpected exposure is the harder problem to fix. Users who want to share their watchlist can opt in explicitly.
**Tradeoff acknowledged:** Defaulting to private works against the community aspect of the app and reduces discoverability. The collection (films already watched and rated) is the feature with clearer community value — the watchlist is more personal and a private default is more appropriate for it.

## Comment 5 — Sort order

**My position:** Kept alphabetical (`Film.title.asc()`), pushing back on the reviewer's preference.
**Reasoning:** A watchlist is a queue, not a log. The collection sorts by `date_added` because users want to see what they just watched — recency is meaningful there. On a watchlist, recency just reflects the order films were added, which isn't necessarily how a user will browse or decide what to watch next. Alphabetical order is more practical for browsing, especially as the watchlist grows.
**Engagement with reviewer's point:** The reviewer's point that "most users want to see what they added recently" is reasonable but unverified. Consistency with the collection is a weak argument here since the two features serve different purposes. Alphabetical is a safer, more neutral default for a browse-oriented list.

## Comment 6 — Rebase

**What conflicted:** `models.py` — main had refactored `Film` IDs from integers to UUIDs, but `WatchlistEntry` on this branch still referenced `film_id` as `db.Integer`. Git couldn't automatically merge the two versions of the file. There was also an untracked `.gitignore` blocking the rebase from starting.
**How I resolved it:** Committed `.gitignore` first to clear the blocker. Then ran `git rebase origin/main`. In the conflict, kept the `WatchlistEntry` class from the feature branch and updated `film_id` from `db.Integer` to `db.String(36)` to match the UUID refactor on main. Also carried forward the `public=False` default from Comment 4. Staged the resolved file and ran `git rebase --continue` to complete the rebase.
**How I verified no conflict remains:** Ran `git status` — no rebase in progress. Ran `git log --oneline` — history is linear with no merge commits from the feature branch.

```
448fbb4 (HEAD -> feature/watchlist) fix: revert watchlist sort order to alphabetical by title
aba3824 fix: change watchlist sort order from alphabetical to date_added descending
5fbb06d test: add test for nonexistent film in add_to_watchlist
6700a5a feat: add deduplication to watchlist service
557d7c0 refactor: rename save_to_watchlist to add_to_watchlist
1150822 fix: update film retrieval method to use db.session.get in collection and watchlist services
03d0427 feat: add WatchlistEntry model and watchlist endpoints
bbe206c (origin/main, origin/HEAD, main) Merge pull request #2 from ascherj/chore/add-gitignore
718a9a8 chore: add .gitignore for generated files
07ca580 refactor: migrate film IDs from integer to UUID
014ae54 feat: initial CineLog API with film collection feature
```

## PR Description

### What this feature does

This PR adds a watchlist feature to CineLog. Users can save films they want to watch in the future to a personal watchlist, separate from their collection of films they've already seen. The watchlist supports adding films, viewing the full list, and prevents duplicate entries.

### Design decisions

**Default visibility (`public=False`):** Watchlist entries default to private. A watchlist is a personal queue of films a user intends to watch — not a social activity in the same way a rated collection is. Defaulting to private means users must explicitly opt in to sharing, which avoids exposing their data without their knowledge. Users can change their visibility preference at any time.

**Sort order (alphabetical by title):** The watchlist is sorted alphabetically by film title. Unlike the collection — which is a log where recency is meaningful — a watchlist is a browse-oriented queue. Alphabetical order makes it easier to scan and find a specific film, especially as the list grows. Date-added order is a reasonable alternative and could be offered as a secondary sort in the future.

### How to manually test

1. Start the app: `python app.py`
2. Add a film to a user's watchlist:
   ```
   POST /watchlist/<user_id>/add
   Body: { "film_id": <int> }
   ```
   Expect: `201` response with the new watchlist entry.
3. Try adding the same film again — expect a `409` response with `"Film already in watchlist"`.
4. Try adding a film with a non-existent ID — expect a `404` response with `"Film not found"`.
5. View the user's watchlist:
   ```
   GET /watchlist/<user_id>
   ```
   Expect: `200` response with a list of films sorted alphabetically by title, each including `date_added` and `public` fields.
6. Confirm new entries have `public: false` by default in the response.
