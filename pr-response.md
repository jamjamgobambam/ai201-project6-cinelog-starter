# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:**

code change to rename the `save_to_watchlist()` function in `services/watchlist_service.py` and its references to `add_to_watchlist()` to maintain consistency across the codebase with `add_to_collection()` in `services/collection_service.py`

Used the VSCode's in-built reference lookup tool by: Right-click `save_to_watchlist()` > References 

**How I verified:**

Created `test_add_to_watchlist()` in `tests/test_watchlist.py` and made sure the test passed.

```python
def test_add_to_watchlist(app, sample_user, sample_film):
    """
    Adding a valid film should create a WatchlistEntry in the database.
    """
    with app.app_context():
        add_to_collection(user_id=sample_user, film_id=sample_film)
        entry = add_to_watchlist(user_id=sample_user, film_id=sample_film)


        assert entry is not None
        assert entry.user_id == sample_user
        assert entry.film_id == sample_film

        # Verify it persisted
        in_db = WatchlistEntry.query.filter_by(
            user_id=sample_user, film_id=sample_film
        ).first()
        assert in_db is not None
```

## Comment 2 — Deduplication
**What I did:**

code change that handles deduplication logic for `add_to_watchlist()` in `services/watchlist_service.py`. Added a check that queries `WatchlistEntry` and raises `AlreadyInWatchlistError` if the film already exists in the user's watchlist.

Followed the existing pattern for deduplication logic for `add_to_collection()` in `services/collection_service.py`

```python
class AlreadyInWatchlistError(Exception):
    """Raised when a film is already in the user's watchlist."""
    pass
```

```python
existing = WatchlistEntry.query.filter_by(
        user_id=user_id, film_id=film_id
    ).first()
    if existing:
        raise AlreadyInWatchlistError(
            f"Film '{film_id}' is already in this user's watchlist"
        )
```

**How I verified:**

Created `test_add_to_watchlist_duplicate_raises()` in `tests/test_watchlist.py` and made sure the test passed.

```python
def test_add_to_watchlist_duplicate_raises(app, sample_user, sample_film):
    """
    Adding the same film twice should raise AlreadyInWatchlistError,
    not silently create a duplicate entry.
    """
    with app.app_context():
        add_to_collection(user_id=sample_user, film_id=sample_film)
        add_to_watchlist(user_id=sample_user, film_id=sample_film)

        with pytest.raises(AlreadyInWatchlistError):
            add_to_watchlist(user_id=sample_user, film_id=sample_film)

        # Confirm only one entry exists
        count = WatchlistEntry.query.filter_by(
            user_id=sample_user, film_id=sample_film
        ).count()
        assert count == 1
```

## Comment 3 — Missing test
**What I did:**

added `test_add_to_watchlist_nonexistent_film_raises()` to `tests/test_watchlist.py` for the case where film_id doesn't exist in the database.

Looked at `test_add_to_collection_nonexistent_film_raises()`in `tests/test_collection.py` and followed its pattern.

```python
def test_add_to_watchlist_nonexistent_film_raises(app, sample_user):
    """
    Adding a film_id that doesn't exist in the database to the watchlist should raise
    FilmNotFoundError, not a database integrity error.
    """
    with app.app_context():
        fake_film_id = "00000000-0000-0000-0000-000000000000"

        with pytest.raises(WatchlistFilmNotFoundError):
            add_to_watchlist(user_id=sample_user, film_id=fake_film_id)
```

**How I verified:**

Ran the full test suite and made sure all tests passed to ensure validity of all changes. 

![alt text](test-suite1.png)

## Comment 4 — Default visibility
**My position:**

**Reasoning:**

**Tradeoff acknowledged:**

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