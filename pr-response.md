# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used CLAUDE to understand the codebase by listing all functions and endpoints and how they interact with eachother. After understanding the codebase, I moved on to the pr comments which for each I used CLAUDE to add test cases for each of prs that required a code change.

## Comment 1 — Rename
**What I did:** Renamed the function save_to_watchlist() to add_to_watchlist() and changed all function references in the codebase.

**How I verified:** I created a new test file test_watchlist_service.py and ask Claude to create the a test to verify that the name change didn't break the code. All of the tests passed.

## Comment 2 — Deduplication
**What I did:** Followed the deduplication logic that already exists in the add_to_collection function and added that same logic to add_to_watchlist.

**How I verified:** I added asked CLAUDE to add another test in test_watchlist_service.py to make sure that the deduplication logic fires when adding two of the same films and the test passed.

## Comment 3 — Missing test
**What I did:** Added a new test case for test_watchlist.py (previously test_watchlist_service.py) that follows the same assertion structure as test_collection.py for the test "test_add_to_collection_nonexistent_film_raises".

**How I verified:** Ran the pytest and the test passed.

## Comment 4 — Default visibility
**My position:** Keep the current default of public=True on WatchlistEntry.

**Reasoning:** I think for this app specifically a watchlist is meant to be discoverable to drive engagement. Defaulting to public also makes everything much easier and if they want to make their watchlist private, they can do so on their own accord. The discovery/social activity is a core part of what makes a watchlist valuable similar to what youtube has. Playlists are default to public.

**Tradeoff acknowledged:** A watchlist has intent. Someone could be added to a watchlist and unknowingly have that visible before they'd choose to share it themselves. I'm outweighing this exposure in favor of discoverability. If user feedback shows this creates real privacy concerns, I would add an explicit option to make a watchlist public or private before the watchlist is created

## Comment 5 — Sort order
**My position:** I agree to sort by date added by default.

**Reasoning:** I want to see what I added recently as opposed to what I added a year ago. Maybe I forgot to update my watchlist and It's still there. But in general If my youtube song playlist didn't sort by date added It would be a major inconvenience from my point of view. Songs that I added I would want to listen to it more than songs I added longer ago and sometime I'll be pleasantly surprised a song popped up in my shuffle play.

**Engagement with reviewer's point:** I agree that user's would want to see what they add recently. If someone added something that day and want to recall what they added, the sort could make the user scroll all the way down worst case which is a big inonvenience. I asked CLAUDE for some counterarguments and the major one is lookups. While lookups are more optimized if a watchlist is sorted alphabetically, I don't think a watchlist is that extensive that we need to optimize watchlist lookups.

**Implementation follow-up:** While writing the PR description at the end, I caught that `get_watchlist()` in `services/watchlist_service.py` was still ordering by `Film.title.asc()` (alphabetical) instead of the date-added sort described above — the code hadn't been updated to match this decision. I fixed it to `order_by(WatchlistEntry.date_added.desc())` so the most recently added film appears first, and reran `pytest tests/test_watchlist.py` to confirm the existing 4 tests still pass.

## Comment 6 — Rebase
**What conflicted:** Ran git fetch origin then git rebase origin/main. .gitignore conflicted twice across two different commits because both branches had independently added/modified the file. More importantly, main had merged a refactor commit that rewrote models.py to use UUID strings for Film.id instead of integers my watchlist commits were built against the old integer-ID version of that file.

**How I resolved it:** For the .gitignore conflicts, I merged both sets of ignore rules by hand and removed the conflict markers. The UUID conflict didn't have any issues at first which was confusing but I found that git's dropped WatchlistEntry entirely in the rebase. I caught this by manually checking models.py for the class after the rebase finished. I restored WatchlistEntry, changing film_id from db.Integer to db.String(36) to match the new Film.id type. I also fixed updated tests/test_watchlist.py that used an integer placeholder (`999999`) for a nonexistent film ID, replacing it with a fake UUID string to match the convention used in test_collection.py.

**How I verified no conflict remains:** I confirmed using git status which showed a clean working tree with no rebase in progress, and git log --oneline --graph showed a single linear line of commits on top of main. I manually grepped for class definitions in models.py and confirmed WatchlistEntry was present again with the correct UUID column type. Finally, I ran the full test suite and all 8 tests passed.

## PR Description

### What this feature does
This PR adds a **watchlist** to CineLog — a place for a user to save films they want to watch later, separate from their collection of already-watched films.

- `POST /watchlist/<user_id>/add` — add a film to a user's watchlist by `film_id`. Returns `404`-style `FilmNotFoundError` if the film doesn't exist, and raises `AlreadyInWatchlistError` if the film is already on that user's watchlist (deduplication).
- `GET /watchlist/<user_id>` — return all films on a user's watchlist, each with `date_added` and `public` metadata attached.
- New `WatchlistEntry` model (`user_id`, `film_id`, `date_added`, `public`), independent from `CollectionEntry`.

### Design decisions

**1. Visibility default — `public=True`**
`WatchlistEntry.public` defaults to `True`. A watchlist is meant to be discoverable and drive social engagement (similar to a public playlist) rather than default to private. The tradeoff is that a film could be visible on someone's watchlist before they'd explicitly choose to share it — I'm accepting that exposure in favor of discoverability for now, with the option to add an explicit public/private toggle at watchlist-item-creation time if user feedback surfaces real privacy concerns.

**2. Sort order — by date added, most recent first**
`get_watchlist()` orders results by `WatchlistEntry.date_added.desc()`. The intent behind a watchlist is "what do I want to watch next," so the most recently added film should surface first rather than requiring the user to scroll to the bottom to find something they just added. Alphabetical sort would optimize for lookups, but a watchlist isn't expected to grow large enough for that to matter more than recency.

### Manual testing steps
1. Start the app locally (`flask run` or your usual dev command) with a fresh/test database.
2. Create a user and at least two films (via existing endpoints/fixtures, or directly through the DB/shell).
3. **Add to watchlist:** `POST /watchlist/<user_id>/add` with `{"film_id": "<film_id>"}` for each film, a few seconds apart. Confirm each returns `201` with the entry JSON (`id`, `user_id`, `film_id`, `date_added`, `public`).
4. **Verify default visibility:** confirm the returned entry has `"public": true` without passing anything explicitly.
5. **Verify sort order:** `GET /watchlist/<user_id>` and confirm the film added *last* appears *first* in the response list (most-recent-first by `date_added`).
6. **Verify deduplication:** repeat step 3 with a `film_id` already on the watchlist — confirm it raises `AlreadyInWatchlistError` (not a duplicate row) and the watchlist count for that user/film pair stays at 1.
7. **Verify nonexistent film handling:** `POST /watchlist/<user_id>/add` with a `film_id` that doesn't exist in the DB — confirm it raises `FilmNotFoundError` rather than a raw DB error.
8. Run the automated suite to confirm everything is still green: `pytest tests/test_watchlist.py -q`.

## Commit History
<img width="847" height="231" alt="commits" src="https://github.com/user-attachments/assets/0bbf01b3-1b9d-4887-8cdc-a73dfb602ef7" />
