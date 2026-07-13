# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used ChatGPT to help me understand the CineLog codebase before making changes. I asked for explanations of the data models, service files, and testing patterns so I could follow the project's existing conventions. I also used AI to compare the watchlist service with the collection service to understand the deduplication pattern before implementing it. I verified every change by reading the code myself and running the project's test suite with `pytest tests/ -v`.

---

## Comment 1 — Rename

**What I did:**

I renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's existing verb-to-noun naming convention. I also updated the import statement and route handler in `routes/watchlist/watchlist.py` so they reference the new function name.

**How I verified:**

I searched the project to ensure there were no remaining references to `save_to_watchlist()` and then ran the full test suite with `pytest tests/ -v` to confirm the rename did not break existing functionality.

---

## Comment 2 — Deduplication

**What I did:**

I added duplicate detection to `add_to_watchlist()` by checking whether a `WatchlistEntry` already exists for the same `user_id` and `film_id`. If a duplicate is found, the function raises `AlreadyInWatchlistError` instead of creating another watchlist entry. I followed the same implementation pattern used in `add_to_collection()` to keep the codebase consistent.

**How I verified:**

I compared my implementation with the existing collection service, then ran the full test suite using `pytest tests/ -v` and confirmed that all tests passed.

---

## Comment 3 — Missing test

**What I did:**

I created a new file named `tests/test_watchlist.py` and added a test that verifies `add_to_watchlist()` raises `FilmNotFoundError` when a nonexistent `film_id` is provided. I followed the same fixture setup and assertion style used in `tests/test_collection.py`.

**How I verified:**

I ran `pytest tests/test_watchlist.py -v` to verify the new test passed, then ran `pytest tests/ -v` to confirm the entire test suite still passed.

## Comment 4 — Default visibility

**My position:**

I chose to keep `public=True` as the default for watchlist entries.

**Reasoning:**

CineLog is designed as a social film-tracking application where users can share and discover movies through one another's collections and watchlists. Making watchlists public by default encourages community interaction while still allowing the application to support private watchlists in the future if users explicitly choose that option.

**Tradeoff acknowledged:**

I understand that some users may prefer their watchlist to remain private by default. A privacy-first approach would better protect user expectations, but I believe a public default better supports CineLog's social features while remaining simple for new users.

## Comment 5 — Sort order

**My position:**

I chose to keep the watchlist sorted by the date a film was added, with the most recently added films appearing first.

**Reasoning:**

A watchlist is usually something users actively manage over time. Showing the most recently added films first makes it easier for users to find the movies they just saved and continue planning what they want to watch next. This behavior is also consistent with how the collection is already displayed in CineLog.

**Engagement with reviewer's point:**

I understand that alphabetical ordering makes it easier to locate a specific title in a very large watchlist. However, I believe chronological ordering better reflects how users typically interact with a watchlist. If needed, a future enhancement could allow users to choose between alphabetical and date-added sorting instead of enforcing a single order.
## Comment 6 — Rebase

**What conflicted:**

_To be completed._

**How I resolved it:**

_To be completed._

**How I verified no conflict remains:**

_To be completed._

---

## PR Description

_To be completed after all review comments are addressed._