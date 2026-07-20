# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used ChatGPT to help me understand the existing CineLog codebase, compare the watchlist implementation to the collection service, verify my test structure, and confirm that my commit messages followed conventional commit format. I wrote and verified all code changes locally before committing them.

---

## Comment 1 — Rename

**What I did:**

Renamed `save_to_watchlist()` to `add_to_watchlist()` and updated every reference to the function throughout the project.

**How I verified:**

I used a project-wide search (`grep`) to find every occurrence of `save_to_watchlist`, updated each one, and ran the full test suite to verify nothing broke.

---

## Comment 2 — Deduplication

**What I did:**

Added a deduplication check before creating a new watchlist entry. If the user already has the film in their watchlist, the existing entry is returned instead of creating a duplicate.

**How I verified:**

I modeled the implementation after `add_to_collection()` in `collection_service.py` and ran the full pytest suite after making the change.

---

## Comment 3 — Missing Test

**What I did:**

Created `tests/test_watchlist.py` and added a test verifying that attempting to add a nonexistent film raises `FilmNotFoundError`.

**How I verified:**

Ran:

```bash
python -m pytest tests/ -v
```

All tests passed successfully.

---

## Comment 4 — Default Visibility

**My position:**

I would keep `public=True` as the default.

**Reasoning:**

CineLog is primarily a social film tracking application where users share what they are watching. Making watchlists public by default encourages discovery and interaction while requiring no additional action from users who want to participate in the social aspects of the application.

**Tradeoff acknowledged:**

Some users may expect watchlists to be private by default. Those users would benefit from an option to change visibility, but I believe the default should favor the primary collaborative use case.

---

## Comment 5 — Sort Order

**My position:**

I agree with sorting by date added (newest first).

**Reasoning:**

Users typically care most about the films they recently saved. Displaying the newest additions first makes the watchlist more useful because recently added movies remain immediately visible.

**Engagement with reviewer's point:**

Alphabetical ordering is predictable, but it hides recent activity. Date-added ordering better reflects how users naturally build and revisit a watchlist.

---

## Comment 6 — Rebase

**What conflicted:**

After rebasing onto `origin/main`, the project had been updated to use UUIDs. The watchlist feature no longer matched the updated models because the `WatchlistEntry` model was missing.

**How I resolved it:**

I restored the `WatchlistEntry` model using UUID-based IDs, updated the watchlist service to work with the refactored models, and changed the watchlist ordering to use `date_added` instead of alphabetical ordering.

**How I verified no conflict remains:**

I reran the full test suite (`python -m pytest tests/ -v`) and confirmed all tests passed successfully.