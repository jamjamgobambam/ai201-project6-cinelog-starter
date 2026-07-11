# PR Response Doc — CineLog Watchlist Feature
<img width="1418" height="406" alt="image" src="https://github.com/user-attachments/assets/7dbd4880-b1a6-4dfc-a9a9-af353b7e36f3" />


## AI Usage
I used AI tools primarily for codebase orientation and verification. I used them to help understand existing project patterns before making changes, especially by comparing the watchlist implementation with the existing collection service and tests. I verified all suggestions against the actual CineLog codebase before applying changes. The final implementation decisions, code changes, and design choices were based on the project's existing conventions and requirements.
 

## Comment 1 — Rename
**What I did: ** I renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match CineLog's existing verb-to-noun naming convention. I used `add_to_collection()` in `services/collection_service.py` as the reference pattern because collection and watchlist operations represent similar user actions.

I then updated the call site in `routes/watchlist/watchlist.py` to use the new function name. I searched the repository for all references to `save_to_watchlist` to confirm that there were no remaining usages of the old name.

**How I verified: **
I used a project-wide search to verify that `save_to_watchlist` no longer existed anywhere in the codebase. I ran the full test suite with `pytest tests/ -v` after the rename to confirm that updating the function name did not break existing functionality.
---
## Comment 2 — Deduplication
**What I did:**
I added duplicate protection to `add_to_watchlist()` by following the same pattern used in `add_to_collection()`.

Before creating a new `WatchlistEntry`, the service now queries for an existing entry matching both `user_id` and `film_id`. If an entry already exists, the function raises `AlreadyInWatchlistError` instead of creating a duplicate database record.

This keeps watchlist behavior consistent with collection behavior and prevents users from adding the same film multiple times to their watchlist.

**How I verified:**
I verified the implementation by comparing the logic with the existing `AlreadyInCollectionError` pattern in `services/collection_service.py`. I also ran the full test suite using `pytest tests/ -v` to ensure that the duplicate handling change did not introduce regressions.
---
## Comment 3 — Missing test
**What I did:**
I added `tests/test_watchlist.py` with a new test named `test_add_to_watchlist_nonexistent_film_raises`.

I used `test_add_to_collection_nonexistent_film_raises` from `tests/test_collection.py` as the model because both services follow the same validation workflow. The test creates a valid user fixture, provides a film ID that does not exist in the database, and verifies that `FilmNotFoundError` is raised instead of allowing an invalid database operation.

**How I verified:**
I ran the new test directly with:

`pytest tests/test_watchlist.py -v`

and then ran the complete test suite:

`pytest tests/ -v`

Both passed successfully, confirming that the new validation behavior works and that existing functionality remains intact.
## Comment 4 — Default visibility
**My position:**

I support keeping `public=True` as the default visibility for watchlists.
**Reasoning:**
CineLog is a community film tracking application where users can discover films through other users' activity. A watchlist represents a user's future viewing interests, and making these lists public by default supports discovery, recommendation, and social engagement. Users can benefit from seeing what others plan to watch, which aligns with the community-focused purpose of the application.

I also considered the alternative of making watchlists private by default. However, that would prioritize individual privacy over discoverability and would require users who want to participate in the community aspect of CineLog to take an additional action to make their lists visible. Since watchlists are not the same as private notes or personal journals, I believe public visibility better matches the intended use case.

**Tradeoff acknowledged:**

The main tradeoff is privacy. Some users may prefer their viewing interests to remain private and may not expect their watchlist activity to be visible automatically. A private-by-default approach would provide stronger privacy protection, while the current approach prioritizes community interaction and discovery. If CineLog introduces more personal tracking features in the future, this default may need to be reconsidered.
## Comment 5 — Sort order
**My position:** 
I changed the watchlist ordering to sort by date added, with the newest additions appearing first.

**Reasoning:** A watchlist represents films a user intends to watch in the future, so recent additions are often more relevant than alphabetical organization. Sorting by `date_added` allows users to quickly see the films they most recently became interested in and better reflects the chronological nature of adding items to a personal list.

I initially considered keeping alphabetical ordering because it can make large lists easier to scan when searching for a specific title. However, this behavior is more appropriate for a library or catalog rather than a watchlist of future viewing plans.

**Engagement with reviewer's point:**
I agree with the reviewer's observation that users generally want to see what they recently added first. I also noticed that the existing collection feature already uses newest-first ordering, so using `date_added` makes watchlists and collections behave consistently across CineLog.
## Comment 6 — Rebase
**What conflicted:**
While rebasing my `feature/watchlist` branch onto the updated `main` branch, the main conflict was caused by the `.gitignore` file being added both on my feature branch and in the updated `main` branch. The two versions had overlapping entries, specifically around virtual environment and cache files. I also had to ensure the watchlist service changes aligned with the UUID migration that had already merged into `main`, since film IDs were changed from integers to UUID strings.
**How I resolved it:**
I resolved the `.gitignore` conflict by keeping the required ignore patterns from both versions, including environment files, databases, Python caches, pytest cache, and virtual environments. For the watchlist code, I updated the implementation to follow the UUID-based model from `main`, using `db.session.get(Film, film_id)` and treating film IDs as UUID strings instead of integers. After resolving the conflicts, I staged the resolved files and continued the rebase with `git rebase --continue`.

**How I verified no conflict remains:**
I verified the rebase completed successfully with no remaining conflicts by checking that Git reported:
`Successfully rebased and updated refs/heads/feature/watchlist.`
I also confirmed the final commit history using `git log --oneline --graph` and verified there were no merge commits introduced by the rebase. Finally, I ran the full test suite with `pytest tests/ -v` and confirmed all tests passed.
## PR Description
This PR adds a watchlist feature to CineLog, allowing users to save films they want to watch. The implementation introduces watchlist service logic, REST endpoints, and tests following the existing collection feature patterns.

### Feature Overview
- Added watchlist model and endpoints for adding and retrieving films.
- Renamed `save_to_watchlist()` to `add_to_watchlist()` to follow the project's verb-to-noun naming convention.
- Added duplicate protection so users cannot add the same film to their watchlist multiple times.
- Added validation to raise `FilmNotFoundError` when a requested film does not exist.
- Updated the feature to work with the UUID-based film IDs introduced in the main branch refactor.

### Design Decisions

**Default visibility**
The watchlist currently defaults to public visibility because CineLog is designed around discovering and sharing film activity. A public default allows users to participate in the community experience without requiring additional configuration. However, I recognize that some users may prefer private lists, so this decision should be revisited if privacy-focused features become a larger part of the application.

**Watchlist ordering**
I kept the watchlist behavior aligned with the maintainer's recommendation of ordering by date added. This better matches user expectations for a personal watchlist because recently saved films are usually the most relevant items a user wants to see. Alphabetical ordering can make browsing easier for large libraries, but it does not prioritize recent user intent.

### Manual Testing Steps
I verified the feature by:
1. Running the Flask application locally.
2. Testing watchlist endpoints using REST requests.
3. Running the complete automated test suite:

```bash
pytest tests/ -v
