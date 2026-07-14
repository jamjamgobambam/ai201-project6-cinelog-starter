## AI Usage

I used ChatGPT to understand the existing project structure before making changes, specifically to compare the implementation of `add_to_collection()` with the watchlist service so I could follow the same naming and deduplication patterns. 
I also used it to review my written design responses for the visibility and sort-order discussions. All code changes were verified against the project codebase and tested locally using `pytest`.

## Comment 1 — Rename

**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` to match the project's existing verb_to_noun naming convention used by `add_to_collection()`. I updated the function definition and all call sites in the watchlist routes.

**How I verified:**
Used a project-wide search to confirm there were no remaining references to `save_to_watchlist()` and ran the full test suite (`pytest tests/ -v`) to verify that all tests still passed after the rename.

## Comment 2 — Deduplication

**What I did:**
Added deduplication logic to `add_to_watchlist()` to prevent the same film from being added multiple times for the same user. Before creating a new `WatchlistEntry`, the service now queries for an existing `(user_id, film_id)` pair. 
If a matching entry already exists, it raises an `AlreadyInWatchlistError` instead of creating a duplicate record. I followed the same implementation pattern used by `add_to_collection()` to keep the behavior consistent across the codebase.

**How I verified:**
Compared the implementation directly with `add_to_collection()` to ensure the duplicate check followed the existing project pattern. After making the change, I ran the full test suite (`pytest tests/ -v`) to verify that no existing functionality was affected.

## Comment 3 — Missing test

**What I did:**
Created a new file, `tests/test_watchlist.py`, and added a test named `test_add_to_watchlist_nonexistent_film_raises`. The test verifies that attempting to add a film that does not exist in the database raises `FilmNotFoundError`. I followed the same fixture setup and testing pattern used in `tests/test_collection.py` to keep the test style consistent with the rest of the project.

**How I verified:**
Ran `pytest tests/test_watchlist.py -v` to verify the new test passed. Then ran the full test suite using `pytest tests/ -v` to confirm that all existing and new tests passed successfully.

## Comment 4 — Default visibility

**My position:**
I chose to keep `public=True` as the default for newly created watchlist entries.

**Reasoning:**
CineLog is designed as a social film-tracking platform where users discover movies through one another's collections and watchlists. Making watchlists public by default
supports that experience by reducing the number of steps required before content can be shared. New users can immediately participate in the community without needing to manually change privacy settings for every watchlist entry.

**Tradeoff acknowledged:**
The primary tradeoff is user privacy. Some users may expect newly created watchlists to be private until they explicitly choose to share them. While I recognize that
concern, I believe the default should support the platform's social-first design. Users still retain the ability to change visibility if they prefer a private watchlist.

## Comment 5 — Sort order

**My position:**
I agree that watchlists should default to sorting by the date a film was added rather than alphabetically.

**Reasoning:**
A watchlist is typically a user's queue of films they plan to watch. Showing the most recently added films first makes it easier for users to find the movies they have just saved and better reflects how a watchlist is commonly used. It also keeps the behavior consistent with the existing collection feature, which already displays entries by the date they were added.

**Engagement with reviewer's point:**
I understand that alphabetical ordering can make a large watchlist easier to browse when searching for a specific title. However, I believe chronological order better matches the primary use case of a watchlist. If alphabetical browsing becomes important in the future, it could be offered as an optional sort preference instead of the default.

## Comment 6 — Rebase

**What conflicted:**
The rebase produced a conflict in `.gitignore` because both my branch and `main` added the file independently.

**How I resolved it:**
I manually resolved the merge conflict by keeping the combined ignore rules from both versions, staged the resolved file, and continued the rebase.

**How I verified no conflict remains:**
After resolving the conflict, I completed the rebase successfully, verified the working tree was clean using `git status`, and confirmed the updated branch history before pushing the rebased branch to GitHub using `git push --force-with-lease`.

## PR Description

### Overview
This PR addresses all review feedback for the watchlist feature. The implementation now follows the project's naming conventions, prevents duplicate watchlist entries, includes a new test for invalid film IDs, documents the design decisions for default visibility and watchlist sorting, and is rebased onto the latest `main` branch after the UUID refactor.

### Design Decisions
- Kept `public=True` as the default because CineLog is designed as a social film-tracking platform where sharing watchlists encourages discovery, while acknowledging the associated privacy tradeoff.
- Updated the watchlist to default to sorting by the date added rather than alphabetically, providing behavior that better matches user expectations and remains consistent with the collection feature.

### Manual Testing
1. Start the application using `python app.py`.
2. Add a film to a user's watchlist.
3. Attempt to add the same film again and verify duplicate entries are prevented.
4. Attempt to add a nonexistent `film_id` and verify that `FilmNotFoundError` is raised.
5. Retrieve the watchlist and verify entries are ordered by date added.
6. Run `pytest tests/ -v` and verify all tests pass.

## Git Log Screenshot

![Git Log](images/git-log.png)
