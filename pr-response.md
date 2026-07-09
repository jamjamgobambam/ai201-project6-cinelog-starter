# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used AI as a coding assistant in a few specific ways:
- Codebase orientation: located the watchlist service + route call sites and confirmed all references were updated after renaming `save_to_watchlist()` → `add_to_watchlist()`.
- Pattern matching: read `add_to_collection()` and mirrored its deduplication approach in `add_to_watchlist()` (query for an existing row and raise a specific error instead of inserting duplicates).
- Workflow verification: sanity-checked rebase steps and confirmed the branch had no merge commits and that commit messages followed conventional commit format.

## Comment 1 — Rename
**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` and updated the import + call site in `routes/watchlist/watchlist.py`.
**How I verified:**
Used a project-wide search to confirm there are no remaining references to `save_to_watchlist(`, and ran `python -m py_compile services/watchlist_service.py routes/watchlist/watchlist.py`.

## Comment 2 — Deduplication
**What I did:**
Added a duplicate-check to `add_to_watchlist()` in `services/watchlist_service.py` to match the `add_to_collection()` pattern: query for an existing `WatchlistEntry` for the same `user_id` + `film_id` and raise `AlreadyInWatchlistError` instead of creating a second row.
**How I verified:**
Confirmed the deduplication logic mirrors `services/collection_service.py:add_to_collection()` and ran `python -m py_compile services/watchlist_service.py`.

## Comment 3 — Missing test
**What I did:**
Added `tests/test_watchlist.py` with `test_add_to_watchlist_nonexistent_film_raises`, mirroring the fixture + assertion structure of `tests/test_collection.py::test_add_to_collection_nonexistent_film_raises`.
**How I verified:**
Ran `pytest tests/test_watchlist.py -v`.

## Comment 4 — Default visibility
**My position:**
Keep `public=True` as the default for new watchlist entries.
**Reasoning:**
I’m optimizing for the most common “happy path” behavior: a user quickly saving movies they want to watch and being able to share that list (or have it show up in any social/community views) without having to take an extra step for every single item. In a watchlist workflow, the user action is usually “save now, decide later” — so the default should minimize friction and make the list immediately useful.

I’m also treating “public” here as a per-entry sharing preference rather than a sensitive field (it’s closer to a bookmarking list than private notes). With that framing, default-public supports discovery and engagement: users can compare watchlists, recommend movies, and generally get value out of the feature without needing to find and toggle a privacy setting first.
**Tradeoff acknowledged:**
Defaulting to `public=False` would be the safer privacy stance because it prevents accidental sharing if a user assumes watchlist items are private by default. The downside is it introduces extra effort to share (users would need to opt-in repeatedly or manage another setting), which tends to reduce sharing and makes the feature feel “empty” in any public-facing context until users do extra configuration. If this app were positioned around private journaling or included more sensitive metadata, I’d strongly prefer default-private — but for a lightweight watchlist meant to be shareable, default-public is the better UX tradeoff.

## Comment 5 — Sort order
**My position:**
I agree with the maintainer’s preference: default `get_watchlist()` to sort by `date_added` (newest-first), and treat alphabetical as an optional client-side/view-level sort.
**Reasoning:**
I think “date-added” best matches the primary watchlist workflow: users add items as they discover them, then return later to decide what to watch next. In that context, recency is a strong signal — the last few items added are often the ones the user is most excited about or most likely to act on soon. Newest-first also makes it immediately obvious that the most recent “add” worked (the added film appears at the top), which is useful feedback without requiring a toast or additional UI.

Alphabetical sorting is still valuable, but it optimizes for a different behavior: scanning a long list to locate a specific title. That’s most helpful once the list is large, and at that point a search/filter UI (or a secondary sort toggle) tends to serve the “find a specific movie” use case better than forcing alphabetic order as the only default.
**Engagement with reviewer's point:**
The reviewer’s core argument (date-added reflects user intent and is more actionable than title order) resonates with me for a watchlist. Alphabetical is deterministic, but it’s not inherently tied to “what should I watch next?” and can bury newly added items in the middle of the list, which makes the feature feel less responsive. If we want to preserve the benefits of alphabetical, the best compromise is: default to date-added for the main endpoint and allow the frontend (or a future query param like `?sort=title`) to offer A–Z when the user is explicitly in “lookup” mode.

## Comment 6 — Rebase
**What conflicted:**
After rebasing onto `origin/main`, the watchlist branch broke because main had migrated `Film.id` from integer to UUID and `models.py` no longer included `WatchlistEntry`. That created UUID-related mismatches (watchlist code still assuming integer `film_id`) and caused tests to fail during import.
**How I resolved it:**
Updated the watchlist implementation to consistently use UUID film IDs:
- Restored/added `WatchlistEntry` in `models.py` using UUID `film_id` and added the corresponding relationships so `entry.film` works.
- Updated watchlist service/route docs and the new watchlist test to treat `film_id` as a UUID string.

Then I committed those UUID fixes and re-ran `git fetch origin` + `git rebase origin/main` to ensure the branch is cleanly based on the updated main.
**How I verified no conflict remains:**
Confirmed there are no merge commits in branch history via `git log --oneline --merges origin/main..HEAD` (no output) and ran `pytest -q` (all tests passing).

![git log --oneline output](git-log-oneline.png)

## PR Description
This PR adds a Watchlist feature that lets a user save films they want to watch later and retrieve their saved list.

Design decisions:
- Default visibility: new watchlist items default to `public=True` to optimize for low-friction saving + easy sharing/discovery, while acknowledging the privacy tradeoff of defaulting to private.
- Sort order: the watchlist endpoint returns items sorted by `date_added` (newest-first) to optimize for recency and make newly-added items immediately visible.

Manual test steps:
1. Start the server: `python app.py`.
2. Create or identify a valid `user_id` and `film_id` (UUID) that exists in the database.
3. Add a film to the watchlist:
   - `POST /watchlist/<user_id>/add`
   - JSON body: `{ "film_id": "<film_uuid>" }`
   - Expect: `201` and a JSON watchlist entry.
4. Add the same film again:
   - Repeat the same POST.
   - Expect: conflict response (deduplication prevents duplicates).
5. View the watchlist:
   - `GET /watchlist/<user_id>`
   - Expect: `200` and a list of films including watchlist metadata (`date_added`, `public`), sorted newest-first.
