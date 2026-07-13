# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:**
I used ctrl+shift+f to find all occurances of `save_to_watchlist` then went to where it was defined and selected it then pressed f2 to refactor its name across all calls within the project. 

**How I verified:**
Did a ctrl+shif+f to search for any instances of `save_to_watchlist` none was found, repeated for `add_to_watchlist` and found that refactor was successful. 


## Comment 2 — Deduplication
**What I did:**
Looked at the implementation of `add_to_collection` in the `collection_service` then added a similar Exception class `AlreadyInWatchListError` to the watchlist service and raised it whenever an entry was found before atterming to add it in the `add_to_watchlist`. Also added additional exception handling in the routes/watchlist POST route to make sure that the dedup 409 and film not exist 404 codes are correctly returned from API

**How I verified:**
Used `curl` command to add the same `POST /watchlist/<user_id>/add` with `Body: { "film_id": <int> }` twice and verified that the second time, 

![alt text](image.png)

## Comment 3 — Missing test
**What I did:**
Added comprehensive test coverage for the watchlist feature to match the patterns from test_collection.py:
- `test_add_to_watchlist_nonexistent_film_raises` — Ensures FilmNotFoundError is raised when trying to add a non-existent film
- `test_get_watchlist_returns_films` — Verifies that get_watchlist() returns all films added to a user's watchlist
- `test_get_watchlist_returns_empty_for_no_entries` — Verifies empty list is returned for users with no watchlist entries
- `test_get_watchlist_sorted_by_title` — Verifies films are sorted alphabetically by title as per the service implementation

Also added the missing `watchlist_entries` relationship to the Film model so the get_watchlist() service could access films via `entry.film`.

**How I verified:**
Ran `pytest tests/test_watchlist.py -v` — all 6 tests pass. Also ran `pytest tests/` to verify all 10 tests (collection + watchlist) pass without conflicts.

## Comment 4 — Default visibility
**My position:**
I think we should revert this change and make the default `public=False`. 

**Reasoning:**
This is because:
1. For forward positioning, we should err on the side of being conservative and making sure all user's privacy is respected.
1. If needed, we can always give a UI prompt to the user to change it to public it any time so it is not hard to convey to the Users that making their `WatchList` visible to others is an option. 

**Tradeoff acknowledged:**
1. This is optimized for User trust and privacy so users don't feel like they have to intentionally set their data to private. 
1. We will need Users to respond to a prompt (that we can create later) which might be hard considering Users generally don't want to deal with config/admin type tasks. 

## Comment 5 — Sort order
**My position:**
**Reasoning:**
**Engagement with reviewer's point:**

## Comment 6 — Rebase
**What conflicted:**
**How I resolved it:**
**How I verified no conflict remains:**

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->