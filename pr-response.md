# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used ChatGPT to help me orient myself in the CineLog codebase and understand how the existing collection feature established patterns for naming, deduplication, testing, and sorting.

I compared the AI explanations against the actual implementation in `services/collection_service.py`, `tests/test_collection.py`, and `models.py` before making changes.

I also used ChatGPT to help interpret the rebase conflict after the main branch migrated film IDs from integers to UUIDs. I verified the final resolution by reading the updated models and running the full test suite.

For the visibility and sort-order decisions, I developed my position based on CineLog's film-tracking context. I used AI to help identify counterarguments, especially the privacy tradeoff of making watchlists public by default, but the final decisions and reasoning are my own.

## Comment 1 — Rename

**Reviewer comment:**
`save_to_watchlist()` should follow the project's `verb_to_noun` naming convention and be renamed to `add_to_watchlist()`.

**What I did:**
I renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py`.

I also updated the import and function call in `routes/watchlist/watchlist.py`.

**Why:**
The existing collection service uses names such as `add_to_collection()` and `remove_from_collection()`. Using `add_to_watchlist()` keeps the watchlist feature consistent with the naming conventions already established in the project.

**How I verified:**
I searched the repository for all remaining references to `save_to_watchlist` and confirmed there were none. I also ran the full test suite successfully.

## Comment 2 — Deduplication

**Reviewer comment:**
The original implementation allowed the same film to be added to a user's watchlist more than once.

**What I did:**
I added an `AlreadyInWatchlistError` exception and a query that checks whether an entry already exists for the same `user_id` and `film_id`.

If a matching entry exists, `add_to_watchlist()` raises `AlreadyInWatchlistError` instead of creating another database row.

I also added a database-level unique constraint on the combination of `user_id` and `film_id`.

**Why:**
This follows the same pattern as `add_to_collection()` and prevents duplicate watchlist entries. The service-level check provides a clear application error, while the unique constraint provides additional protection at the database level.

**How I verified:**
I confirmed that the query checks both the user and film IDs before creating an entry. I also verified that the existing and new tests pass after the change.

## Comment 3 — Missing test

**Reviewer comment:**
Add a test for a `film_id` that does not exist in the database.

**What I did:**
I created `tests/test_watchlist.py` and added `test_add_to_watchlist_nonexistent_film_raises()`.

The test creates a valid user, passes a nonexistent UUID as the film ID, and verifies that `FilmNotFoundError` is raised.

**Why:**
A missing film should produce the service's intended domain error rather than a database integrity error or an invalid watchlist entry.

I followed the fixture and assertion pattern used by `test_add_to_collection_nonexistent_film_raises()` in `tests/test_collection.py`.

**How I verified:**
I ran:

```bash
pytest tests/test_watchlist.py -v
```

I also ran the full test suite:

```bash
pytest tests/ -v
```

All five tests passed.

## Comment 4 — Default visibility

**Reviewer comment:**
The watchlist defaults to `public=True`, but the visibility decision was not documented.

**My position:**
Keeping `public=True` as the default.

**Reasoning:**
CineLog is a social film-tracking app. Public watchlists make discovery easier — users can see what friends are planning to watch without anyone having to configure anything. It supports the social side of the product and reduces friction for users who expect their activity to be visible on a platform like this.

**Tradeoff acknowledged:**
The downside is privacy. Someone might not realize their newly saved films are public. A private-by-default approach would be safer from a privacy standpoint. In a production version the UI should make visibility obvious and easy to change. For now, public default makes sense for what CineLog is trying to do, but this should be revisited.

## Comment 5 — Sort order

**Reviewer comment:**
The reviewer preferred sorting watchlists by date added instead of alphabetically because users are likely to want to see recently added films.

**My position:**
I agree with the reviewer and changed the watchlist order from alphabetical title order to date-added order, newest first.

**Reasoning:**
A watchlist represents a user's evolving intention to watch films. The most recently added entries are often the most relevant because they reflect the user's current interests.

Sorting newest first also matches the existing behavior of `get_collection()`, which returns collection entries in descending `date_added` order. Maintaining the same ordering pattern across collection and watchlist features makes the API more predictable.

**Engagement with the reviewer's point:**
The reviewer correctly noted that users frequently want to see what they added recently. Alphabetical sorting makes a large watchlist easier to scan by title, but it removes the timeline context and can bury a recently saved film.

An oldest-first order could help users work through their backlog, but newest-first is a better general default because recent additions are more likely to reflect immediate interest. Additional sort options could be supported later.

I implemented:

```python
.order_by(WatchlistEntry.date_added.desc())
```

## Comment 6 — Rebase

**Reviewer comment:**
The main branch migrated film IDs from integers to UUIDs. The feature branch needed to be rebased and updated accordingly.

**What conflicted:**
The first rebase conflict occurred in `.gitignore` because both the feature branch and updated main branch added that file.

After the rebase, the updated `models.py` contained the UUID version of the `Film` and `CollectionEntry` models, but the watchlist model from the feature branch was no longer present. This caused an import error when `watchlist_service.py` tried to import `WatchlistEntry`.

The watchlist service, route documentation, and test also still contained references to integer film IDs.

**How I resolved it:**
I kept the updated `.gitignore` content from main and continued the rebase.

I restored `WatchlistEntry` in `models.py` while adapting its `film_id` field to the new UUID schema:

```python
film_id = db.Column(
    db.String(36),
    db.ForeignKey("film.id"),
    nullable=False,
)
```

I also added watchlist relationships to `User` and `Film`.

I updated the following integer references to UUID strings:

* The `film_id` documentation in `services/watchlist_service.py`
* The request-body documentation in `routes/watchlist/watchlist.py`
* The fake nonexistent film ID in `tests/test_watchlist.py`

The test now uses:

```python
fake_film_id = "00000000-0000-0000-0000-000000000000"
```

**How I verified no conflict remains:**
I ran:

```bash
git status
```

and confirmed the working tree was clean and no rebase was still in progress.

I also ran:

```bash
pytest tests/ -v
```

All five tests passed.

The branch history is now based on the updated main branch, and I did not use `git pull` or create a merge commit.

## Final Test Results

```text
tests/test_collection.py::test_add_to_collection_creates_entry PASSED
tests/test_collection.py::test_add_to_collection_duplicate_raises PASSED
tests/test_collection.py::test_add_to_collection_nonexistent_film_raises PASSED
tests/test_collection.py::test_get_collection_returns_newest_first PASSED
tests/test_watchlist.py::test_add_to_watchlist_nonexistent_film_raises PASSED

5 passed
```

## Commit History Screenshot

Add the screenshot of the final output from:

```bash
git log --oneline
```

here after completing the interactive rebase.

![Final conventional commit history](path-to-git-log-screenshot.png)

## PR Description

### Overview

This pull request adds a watchlist feature to CineLog so users can save films they want to watch later.

The feature includes:

* A `WatchlistEntry` database model
* An `add_to_watchlist()` service function
* Duplicate-entry prevention
* A watchlist retrieval function
* REST endpoints for adding and viewing watchlist entries
* A test for nonexistent film IDs
* Compatibility with the UUID film ID refactor from main

### Design decisions

#### Default visibility

New watchlist entries default to `public=True`.

I chose this default because CineLog is designed as a social film-tracking platform where public lists support film discovery and interaction between users. I acknowledge that a public default has a privacy tradeoff, and a future version should provide clear and explicit visibility controls.

#### Sort order

Watchlists are sorted by `date_added` in descending order, so the newest entries appear first.

This reflects the user's most recent film interests and matches the newest-first ordering already used by the collection feature.

### Manual testing steps

1. Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install the dependencies:

```bash
pip install -r requirements.txt
```

3. Run the test suite:

```bash
pytest tests/ -v
```

4. Start the Flask application:

```bash
python app.py
```

5. Add a film to a user's watchlist:

```bash
curl -X POST \
  http://127.0.0.1:5000/watchlist/<USER_UUID>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<FILM_UUID>"}'
```

6. Retrieve the user's watchlist:

```bash
curl http://127.0.0.1:5000/watchlist/<USER_UUID>
```

7. Repeat the add request using the same user and film to verify that duplicate watchlist entries are rejected.
