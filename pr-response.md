# PR Response Doc — CineLog Watchlist Feature

![alt text](git-log.png)

## AI Usage

Used AI tools twice during this project, for codebase orientation and for debugging:

1. **Understanding an existing test pattern.** Asked AI to explain the structure and functionality of `test_get_collection_returns_newest_first()` in `tests/test_collection.py` before writing the equivalent watchlist test. It walked through how the test creates two `Film` records, adds two `CollectionEntry` rows with explicit `date_added` timestamps (one `earlier`, one `later`), calls `get_collection()`, and asserts that the returned list is ordered by `date_added` descending rather than by title. Understanding that pattern let me mirror it directly in `test_get_watchlist_returns_newest_first()`, swapping `CollectionEntry` for `WatchlistEntry` and `get_collection()` for `get_watchlist()`.

2. **Debugging an `AttributeError` in `get_watchlist()`.** After implementing the "date added" sort order, `get_watchlist()` raised `AttributeError: 'WatchlistEntry' object has no attribute 'film'` on the line calling `entry.film.to_dict()`. I used AI to help trace the cause: `Film` had a `collection_entries` relationship with `backref="film"`, giving `CollectionEntry` instances a `.film` accessor, but no equivalent relationship existed for `WatchlistEntry`. AI helped confirm the fix by pointing to the existing `collection_entries` relationship as the pattern to mirror — adding `watchlist_entries = db.relationship("WatchlistEntry", backref="film", lazy=True)` to `Film` resolved the error by giving `WatchlistEntry` the same `.film` backref.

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

### What this feature does

Adds a **watchlist** to CineLog — a place for a user to save films they want to watch later, separate from their `Collection` (films they've already watched and logged). This PR adds:

- A `WatchlistEntry` model (`models.py`): links a `User` to a `Film`, with a `public` flag and a `date_added` timestamp.
- `add_to_watchlist(user_id, film_id)` (`services/watchlist_service.py`): adds a film to a user's watchlist, raising `FilmNotFoundError` if the film doesn't exist and `AlreadyInWatchlistError` if it's already on the watchlist.
- `get_watchlist(user_id)`: returns a user's watchlist, sorted newest-first by `date_added`.
- Two endpoints (`routes/watchlist/watchlist.py`):
  - `GET /watchlist/<user_id>` — view a user's watchlist
  - `POST /watchlist/<user_id>/add` — add a film to a user's watchlist (body: `{"film_id": "<uuid>"}`)

### Design decisions

1. **Default visibility (Comment 4):** `WatchlistEntry.public` defaults to `True`. Most users only want to hide a handful of films, so a public-by-default watchlist minimizes the number of entries a user has to touch, at the cost of requiring users who want full privacy to toggle every entry individually. Full reasoning in Comment 4 above.
2. **Sort order (Comment 5):** `get_watchlist()` orders entries by `date_added` descending (most recently added first) rather than alphabetically by title, so new entries always appear at the top and the list stays stable as more films are added. Full reasoning in Comment 5 above.

### Manual testing steps

There's no frontend for this app — it's tested via `curl` against the running Flask server, or via the automated test suite.

1. Install dependencies and start the app:
   ```bash
   pip install -r requirements.txt
   python app.py
   ```
   The app runs at `http://127.0.0.1:5000`. (Visiting that URL directly in a browser 404s — expected, since there's no frontend route.)

2. Since there's no seed data or user-creation endpoint, create a sample `User` and `Film` directly through the app context in a Python shell:
   ```python
   from app import create_app, db
   from models import User, Film

   app = create_app()
   with app.app_context():
       user = User(username="alice", email="alice@example.com")
       film = Film(title="Paddington 2", year=2017, genre="Comedy")
       db.session.add_all([user, film])
       db.session.commit()
       print("user_id:", user.id)
       print("film_id:", film.id)
   ```
   Copy the printed `user_id` and `film_id` for the requests below.

3. Add the film to the watchlist:
   ```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
     -H "Content-Type: application/json" \
     -d "{\"film_id\": \"<film_id>\"}"
   ```
   Expect a `201` response with the new entry, including `"public": true` — confirming the default-visibility decision.

4. View the watchlist and confirm the film appears:
   ```bash
   curl http://127.0.0.1:5000/watchlist/<user_id>
   ```

5. To confirm the sort-order decision, repeat steps 2–3 to add a second film for the same user, then `GET` the watchlist again — the most recently added film should appear first in the response, not the alphabetically-first one.

6. Run the automated test suite to confirm the deduplication, missing-film, and sort-order behavior end-to-end (these are the paths that are harder to exercise cleanly through raw `curl`):
   ```bash
   pytest tests/ -v
   ```
   All 8 tests should pass.
