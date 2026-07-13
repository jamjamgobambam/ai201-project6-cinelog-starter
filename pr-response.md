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

`public=True` should remain the default for a `WatchlistEntry`.

**Reasoning:**

Out of many films that a user adds to their watchlist, they mark a few as private. Keeping the `WatchlistEntry` public by default reduces the amount of work for the user as they only have to change the status of select films to private rather than keep a few films private and change the status of the rest to public.

**Tradeoff acknowledged:**

If a user wants to keep their entire watchlist private, they will have to individually change the status of every film in their watchlist to private. However since this is rarely the case, the current default benefits the majority of users.

## Comment 5 — Sort order

**My position:**

Implement "date added" descending order as default for a user's watchlist

**Reasoning:**

Keeping the default watchlist ordering the same as the chronological order in which the user added films to their watchlist is beneficial as it feels familiar to the user. This also keep the ordering consistent as new entries are added to the top while the rest of the ordering remains the same as opposed to alphabetical ordering where an entry can be inserted anywhere in the list.

**Engagement with reviewer's point:**

changed `order_by(Film.title.asc())` for `get_watchlist()` in `services/wathclist_service.py` to follow descending order by `WatchlistEntry` date added instead of alphabetical ordering by `Film` title.

```python
entries = (
        WatchlistEntry.query
        .filter_by(user_id=user_id)
        .join(Film)
        .order_by(WatchlistEntry.date_added.desc())
        .all()
    )
```

created and ran `test_get_watchlist_returns_newest_first()` in `tests/test_watchlist.py` to verify ordering by date added (newest first). Followed pattern of `test_get_collection_returns_newest_first()` from `tests/test_collection.py`.

```python
def test_get_watchlist_returns_newest_first(app, sample_user):
    """
    get_watchlist() should return films sorted by date_added descending
    (most recently added first).
    """
    with app.app_context():
        from datetime import datetime, timezone, timedelta
        from models import Film, CollectionEntry

        film_a = Film(title="Alien", year=1979, genre="Horror")
        film_b = Film(title="Blade Runner", year=1982, genre="Sci-Fi")
        db.session.add_all([film_a, film_b])
        db.session.commit()

        earlier = datetime.now(timezone.utc) - timedelta(days=5)
        later = datetime.now(timezone.utc)

        entry_a = CollectionEntry(user_id=sample_user, film_id=film_a.id, date_added=earlier)
        entry_b = CollectionEntry(user_id=sample_user, film_id=film_b.id, date_added=later)
        db.session.add_all([entry_a, entry_b])
        db.session.commit()

        entry_c = WatchlistEntry(user_id=sample_user, film_id=film_a.id, date_added=earlier)
        entry_d = WatchlistEntry(user_id=sample_user, film_id=film_b.id, date_added=later)
        db.session.add_all([entry_c, entry_d])
        db.session.commit()

        watchlist = get_watchlist(sample_user)
        titles = [f["title"] for f in watchlist]

        # Blade Runner was added later, so it should come first
        assert titles[0] == "Blade Runner"
        assert titles[1] == "Alien"
```

## Comment 6 — Rebase

**What conflicted:**

both branches added a `.gitignore` file in their commits

Separately, `main`'s UUID refactor (migrating `Film.id` from integer to UUID) wasn't reflected in the watchlist code from `feature/watchlist`. `WatchlistEntry.film_id` in `models.py` was still typed as `db.Integer`, and the docstring for `add_to_watchlist()` in `services/watchlist_service.py` still described `film_id` as an integer — both incompatible with the UUID-based `Film.id` now used across the app.

**How I resolved it:**

Opted to accept current change for `.gitignore` since it only adds one more folder to the gitignore.

For the UUID conflict, changed `WatchlistEntry.film_id` in `models.py` from `db.Integer` to `db.String(36)` to match `Film.id`'s type, and updated the docstring in `add_to_watchlist()` to describe `film_id` as a UUID string instead of an int.

**How I verified no conflict remains:**

Ran the full test suite (`pytest tests/`) and confirmed all 8 tests passed, including `test_add_to_watchlist_nonexistent_film_raises()`, which exercises `film_id` as a UUID string end-to-end.

## PR Description

<!-- Written at the end — feature overview, design decisions, manual testing steps -->
