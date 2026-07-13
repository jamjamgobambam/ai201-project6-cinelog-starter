## 1
jamjamgobambam
commented on Mar 16

Adds a watchlist feature so users can save films they want to watch. Includes a new WatchlistEntry model, service functions, and REST endpoints.

## 2
jamjamgobambam
commented on Mar 16

I notice watchlists default to public=True. We don't have a documented decision on default visibility for user lists. Before I can approve this, I need you to add a note to your PR description explaining your reasoning. I want to make sure we're being intentional here, not just inheriting a default.

## 3
jamjamgobambam
commented on Mar 16

Please add a test for the case where film_id doesn't exist in the database. Look at the existing tests in test_collection.py — the pattern is there.

## 4
jamjamgobambam commented on Mar 16
services/watchlist_service.py

    from services.collection_service import FilmNotFoundError


    def save_to_watchlist(user_id, film_id):

@jamjamgobambam
jamjamgobambam on Mar 16

save_to_watchlist() should follow the project's naming convention. Compare with add_to_collection() — the pattern here is verb_to_noun. Please rename to add_to_watchlist() and update all call sites.


services/watchlist_service.py

    if film is None:
        raise FilmNotFoundError(f"No film found with id '{film_id}'")

    entry = WatchlistEntry(user_id=user_id, film_id=film_id)

@jamjamgobambam
jamjamgobambam on Mar 16

What happens if a user calls this with a film that's already on their watchlist? The current implementation would add a duplicate entry. Please handle this case.


services/watchlist_service.py

    WatchlistEntry.query
    .filter_by(user_id=user_id)
    .join(Film)
    .order_by(Film.title.asc())

@jamjamgobambam
jamjamgobambam on Mar 16

I'd prefer watchlists to default to "date added" order rather than alphabetical. Most users want to see what they added recently. I'm open to discussion if you see it differently — but let's make a decision and document it.

## 5
jamjamgobambam
commented on Mar 16

A refactor merged to main that changed film IDs from integers to UUIDs. Your watchlist code still references integer IDs. Please rebase on main and update accordingly.

## 6
arunkasala-open
commented 17 hours ago

fixed all comments

## 7
No conflicts with base branch

Changes can be cleanly merged.

