# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used ChatGPT primarily for codebase orientation and to better understand existing implementation patterns rather than generating code directly.

First, I used AI to summarize the responsibilities of key files such as `models.py`, `collection_service.py`, and the existing tests. This helped me understand how the project was organized before reviewing the pull request comments. I then verified those summaries by reading the source code myself.

I also used AI to explain how the existing `add_to_collection()` function implemented deduplication so I could follow the same pattern when implementing deduplication for the watchlist feature. After making the changes, I verified the behavior by running the test suite.

For the design discussion comments, I drafted my own reasoning first and then used AI as a devil's advocate to identify tradeoffs I might have missed. I revised my explanations to better acknowledge the alternative approaches while keeping my original design decisions.

Finally, I used AI to help navigate the Git rebase process, explain merge conflicts, and review my commit history against the Conventional Commits format. I verified all changes by running the full test suite after each major change and after the final rebase.

I also used ChatGPT to stress-test my reasoning for the default watchlist visibility decision. After I chose to keep `public=True`, I asked what counterargument a careful reviewer might raise. The response emphasized the risk of users unintentionally sharing planned viewing activity. I kept my original position because CineLog is a community-oriented platform, but I revised the reasoning to acknowledge that privacy risk and proposed clear visibility controls and an account-level default in a production version.

## Comment 1 — Rename

**What I did:**  
I renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` so the function follows CineLog's existing `verb_to_noun` naming convention, consistent with functions such as `add_to_collection()`. I also updated the import and function call in `routes/watchlist/watchlist.py`.

**How I verified:**  
I used a project-wide search for `save_to_watchlist` across the `services`, `routes`, and `tests` directories. Before the change, the search identified the function definition, one route import, and one route call. After the rename, the old name returned no results, while `add_to_watchlist` appeared in all three expected locations. I then ran `pytest tests/ -v` and confirmed the existing test suite still passed.

## Comment 2 — Deduplication

**What I did:**  
I added an `AlreadyInWatchlistError` exception and updated `add_to_watchlist()` to query for an existing `WatchlistEntry` with the same `user_id` and `film_id` before creating a new row. If a matching entry already exists, the service now raises the exception instead of inserting a duplicate. I also updated the watchlist route to return HTTP 409 Conflict for duplicate requests and HTTP 404 when the film does not exist.

I followed the existing pattern in `add_to_collection()` from `services/collection_service.py`, which first validates that the film exists, then checks for an existing user-film entry before creating a new record.

**How I verified:**  
I compared the watchlist implementation directly with `add_to_collection()` to confirm the validation and deduplication order matched the existing project pattern. I ran `python -m py_compile` on both modified files to verify syntax and then ran `pytest tests/ -v` to confirm the existing test suite still passed. The new logic ensures that the same user and film combination cannot be added to the watchlist twice.

## Comment 3 — Missing test

**What I did:**  
I created `tests/test_watchlist.py` and added `test_add_to_watchlist_nonexistent_film_raises()`. The test creates an isolated in-memory database and a valid test user, then calls `add_to_watchlist()` with a film ID that does not exist. It verifies that the service raises `FilmNotFoundError` rather than creating an invalid watchlist entry or exposing a database error.

I modeled the fixture setup and assertion structure after `test_add_to_collection_nonexistent_film_raises()` in `tests/test_collection.py`. Both tests use `pytest.raises(FilmNotFoundError)` to verify that the service validates the film before attempting to create an entry.

**How I verified:**  
I first ran `pytest tests/test_watchlist.py -v` and confirmed that the new test passed independently. I then ran `pytest tests/ -v` and confirmed that the complete collection and watchlist test suite passed.

## Comment 4 — Default visibility

**My position:**  
I would keep `public=True` as the default for watchlist entries.

**Reasoning:**  
CineLog is a community film-tracking platform, so public watchlists support one of the platform’s main social values: film discovery through other users. A public default allows users to browse what friends and other community members plan to watch without requiring every creator to configure visibility before the feature becomes useful. It also makes watchlists consistent with the idea that CineLog is not only a private tracking tool, but a place where users share film interests and recommendations.

This default optimizes for low-friction participation in the community. A new user can add films to a watchlist and immediately contribute useful discovery information to others without completing an additional privacy-setting step.

**Tradeoff acknowledged:**  
A private default would better protect users who consider their planned viewing activity personal. It would minimize accidental sharing, but it would also reduce the usefulness of watchlists as a community discovery feature because many users may never change the default.

For a production version, I would keep the current public default but make the visibility clear in the interface and allow users to change either an individual entry’s visibility or their account-level default. That preserves CineLog’s social value while giving privacy-conscious users meaningful control.

## Comment 5 — Sort order

**My position:**  
I agree with the reviewer and would change the default watchlist order from alphabetical to date added, with the most recently added films shown first.

**Reasoning:**  
A watchlist is primarily a planning tool. Users are likely to return to it to find films they recently discovered and may want to watch soon. Sorting by newest first keeps those recent intentions visible at the top instead of forcing users to remember a title and search through an alphabetical list.

This order also matches the existing `get_collection()` pattern, which sorts collection entries by `date_added` descending. Using the same ordering rule across the collection and watchlist features makes the application more predictable.

**Engagement with the reviewer’s point:**  
The reviewer noted that most users want to see what they added recently, and I agree. Alphabetical order is useful when a user already knows the title they are looking for, but it is less helpful for remembering recent discoveries. Since the primary behavior of a watchlist is revisiting recently saved films, newest-first better supports the expected use case.

The tradeoff is that alphabetical order can be easier for very large watchlists. In a production version, I would keep newest-first as the default and later add optional sorting controls for title, date added, release year, or genre.

## Comment 6 — Rebase

**What conflicted:**

While rebasing `feature/watchlist` onto the updated `main` branch, the main branch had already migrated `Film.id` and related `film_id` foreign keys from integers to UUID strings. The watchlist feature was still based on the older integer-ID implementation. There was also an add/add conflict in `.gitignore`.

**How I resolved it:**

I resolved the `.gitignore` conflict by keeping the updated ignore rules and continued the rebase. After the rebase completed, I updated the watchlist feature to match the new UUID model by restoring the `WatchlistEntry` model, changing its `film_id` foreign key to `String(36)`, restoring the model relationships, and updating the watchlist service and route documentation to reference UUID film IDs.

**How I verified no conflict remains:**

I ran the full test suite (`pytest tests/ -v`) after completing the rebase. All tests passed successfully, confirming the watchlist feature works correctly with the UUID-based data model.


# PR Description

## Overview

This PR adds a watchlist feature that allows users to save films they want to watch later. Users can add films to a watchlist, retrieve their watchlist, and duplicate watchlist entries are prevented.

## Design Decisions

- **Default visibility:** I kept the default as `public=True` because CineLog is designed as a social film tracking application where sharing recommendations is a primary use case. Users who want privacy can still change visibility later, while the default encourages discovery and engagement.

- **Sort order:** I changed the watchlist to sort by date added (newest first). This matches the maintainer's recommendation and better supports the common workflow of returning to recently added films.

## Manual Testing

1. Start the Flask application.
2. Add a valid film to a user's watchlist.
3. Verify the film appears in the watchlist.
4. Attempt to add the same film again and verify a duplicate error is returned.
5. Attempt to add a nonexistent film ID and verify the appropriate error is raised.
6. Verify the watchlist is ordered by newest date added.
7. Run `pytest tests/ -v` and confirm all tests pass.

## Git Commit History Screenshot
![git log --oneline](screenshots/git-log-oneline.png)