# Orientation Notes — CineLog (Milestone 1)

Personal reference for orienting in the codebase before reading the six PR review comments. Not a graded deliverable — see `pr-response.md` for that.

---

## 1. `models.py`

**Responsibility:** SQLAlchemy models backing the app. Defines `User`, `Film`, `CollectionEntry`, `WatchlistEntry`, plus a `generate_uuid()` helper used as the default primary-key generator for UUID-keyed tables.

**Important seam to notice:** `User`, `CollectionEntry`, and `WatchlistEntry` all use `db.String(36)` UUID primary keys (via `default=generate_uuid`). But `Film.id` is still `db.Integer` (autoincrement), and both `CollectionEntry.film_id` and `WatchlistEntry.film_id` are foreign keys typed as `db.Integer` to match. This is a half-migrated state — main branch is refactoring `Film` IDs to UUID, and this integer/UUID mismatch is exactly what Comment 6's rebase conflict will be about.

### `generate_uuid()`
Returns `str(uuid.uuid4())`. Used as the `default=` callable for every UUID primary key column in the file.

### `User`
- `id` (UUID string, PK), `username` (unique), `email` (unique), `created_at` (UTC timestamp default).
- `collection_entries`: one-to-many backref to `CollectionEntry`.
- `to_dict()`: serializes `id`, `username`, `email` (not `created_at`).

### `Film`
- `id` (Integer, PK, autoincrement) — the odd one out; still integer pending the main-branch UUID migration.
- `title`, `year`, `director`, `genre`, `poster_url`, `average_rating` (all nullable except `title`).
- `collection_entries`: one-to-many backref to `CollectionEntry`.
- `to_dict()`: serializes all fields.

### `CollectionEntry`
Represents a film the user has already watched/logged.
- `id` (UUID PK), `user_id` (FK → `user.id`), `film_id` (FK → `film.id`, still Integer), `date_added` (UTC default), `rating` (nullable 1–5).
- **`UniqueConstraint("user_id", "film_id")`** — the database itself enforces one entry per user/film pair. This is *why* `add_to_collection()`'s application-level dedup check matters: without it, a second insert would hit an `IntegrityError` instead of a clean, catchable domain exception.
- `to_dict()`: `id`, `user_id`, `film_id`, `date_added` (isoformat), `rating`.

### `WatchlistEntry`
Represents a film the user wants to watch later.
- `id` (UUID PK), `user_id` (FK), `film_id` (FK, still Integer), `date_added` (UTC default), `public` (Boolean, default `True`).
- **No unique constraint on (`user_id`, `film_id`)** — unlike `CollectionEntry`. This is the schema-level reason Comment 2's watchlist dedup logic *has* to be implemented in application code (mirroring `add_to_collection`'s pattern) rather than leaning on a DB constraint that doesn't exist here.
- `to_dict()`: `id`, `user_id`, `film_id`, `date_added` (isoformat), `public`.

**Depends on:** `app.db` (the shared `SQLAlchemy` instance).

---

## 2. `services/collection_service.py`

**Responsibility:** Business logic for a user's "already watched" collection. This file is the reference implementation for two things the watchlist service must mirror: the naming convention (`add_to_collection` / `remove_from_collection` / `get_collection` — verb_to_noun) and the deduplication pattern (Comment 2).

**Custom exceptions:** `FilmNotFoundError`, `AlreadyInCollectionError`, `NotInCollectionError` — domain-specific exceptions rather than generic ones, so callers can catch precisely what went wrong.

### `add_to_collection(user_id, film_id, rating=None)`
1. Looks up the film with `db.session.get(Film, film_id)`. If `None`, raises `FilmNotFoundError` immediately — no row is ever written.
2. Checks for an existing entry via `CollectionEntry.query.filter_by(user_id=user_id, film_id=film_id).first()`. If found, raises `AlreadyInCollectionError` — this is the dedup check.
3. Otherwise creates a new `CollectionEntry`, adds it, commits, and returns the entry.
- **Returns:** the newly created `CollectionEntry`.
- **Raises:** `FilmNotFoundError` (bad `film_id`), `AlreadyInCollectionError` (duplicate).
- **Why it matters:** this exact three-step shape (existence check → dedup check → insert) is what Comment 2 asks you to replicate in `add_to_watchlist()`.

### `remove_from_collection(user_id, film_id)`
1. Looks up the entry via `filter_by(user_id=..., film_id=...).first()`.
2. If `None`, raises `NotInCollectionError`.
3. Otherwise deletes the entry, commits, returns `True`.
- **Returns:** `True` on success.
- **Raises:** `NotInCollectionError` if the film isn't in the collection.

### `get_collection(user_id)`
1. Queries all `CollectionEntry` rows for the user, ordered by `date_added.desc()` (newest first).
2. For each entry, takes `entry.film.to_dict()` and attaches `date_added` (isoformat) and `rating` from the entry itself.
3. Returns a list of plain dicts (not ORM objects) — each dict is film data + entry metadata merged.
- **Returns:** `list[dict]`, newest-added first.
- **Why it matters:** this is the sort-order precedent (newest-first) that Comment 5's watchlist sort-order discussion is in dialogue with.

**Depends on:** `app.db`, `models.Film`, `models.CollectionEntry`.

---

## 3. `tests/test_collection.py`

**Responsibility:** pytest suite for the collection service. This is the structural template for `tests/test_watchlist.py` (Comment 3) — in particular, `test_add_to_collection_nonexistent_film_raises` is the test Comment 3 explicitly asks you to mirror.

### Fixtures
- **`app`**: builds an isolated Flask app via `create_app(config={"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})`. Inside `app.app_context()`, calls `db.create_all()`, yields the app, then tears down with `db.session.remove()` + `db.drop_all()`. Every test gets a fresh, empty in-memory DB.
- **`sample_user`**: creates a `User` inside `app.app_context()`, commits, and returns `user.id` — a plain string, not the ORM object (the object would be detached once this fixture's context block exits).
- **`sample_film`**: same pattern for a `Film`, returns `film.id`.

### `test_add_to_collection_creates_entry(app, sample_user, sample_film)`
Calls `add_to_collection()` with valid IDs, asserts the returned entry's `user_id`/`film_id` match, then re-queries `CollectionEntry` directly to confirm it actually persisted (not just that the in-memory object looks right).

### `test_add_to_collection_duplicate_raises(app, sample_user, sample_film)`
Adds the same film once (succeeds), then asserts a second `add_to_collection()` call raises `AlreadyInCollectionError` via `pytest.raises`. Follows up with a `.count() == 1` query to confirm no duplicate row was created — not just that an exception was raised.

### `test_add_to_collection_nonexistent_film_raises(app, sample_user)`
Uses a hardcoded fake UUID (`"00000000-0000-0000-0000-000000000000"`) as `film_id` and asserts `add_to_collection()` raises `FilmNotFoundError`. No `sample_film` fixture needed since the film is intentionally absent. **This is the test to mirror for Comment 3.**

### `test_get_collection_returns_newest_first(app, sample_user)`
Creates two films and two `CollectionEntry` rows with explicit `date_added` timestamps (one 5 days ago, one "now"), then asserts `get_collection()` returns them with the more-recent one first. Demonstrates seeding rows directly (not through the service function) when a test needs to control a field the service doesn't expose as a parameter.

**Depends on:** `app.create_app`, `app.db`, `models` (`User`, `Film`, `CollectionEntry`), `services.collection_service`.

---

## 4. Test pattern — the recipe for writing a new test in this style

1. **Fixtures:** always take `app`; take `sample_user`/`sample_film` when you need a pre-existing valid row, or skip them and use a hardcoded/inline value when you specifically need something to *not* exist (see the nonexistent-film test).
2. **Open your own app context:** every test body starts with `with app.app_context():` — the fixtures' own context blocks have already exited by the time the test body runs, so you need a fresh one to do DB work.
3. **Arrange:** either call the service function directly (simple case), or seed rows manually with `db.session.add_all([...])` + `db.session.commit()` when you need to control a field the service function doesn't accept as a parameter (e.g. a specific `date_added`).
4. **Act:** call the one service function under test.
5. **Assert:** either
   - a direct return-value/state check, reinforced by re-querying the DB directly (don't just trust the in-memory object), or
   - an expected exception via `with pytest.raises(SomeError):`, reinforced by a follow-up query proving no unwanted side effect occurred (e.g. `count == 1`, not `2`).
6. **Naming convention:** `test_<function_under_test>_<condition>_<expected_outcome>` — e.g. `test_add_to_collection_nonexistent_film_raises`.
7. **What you need to supply for a new test:** the `app` fixture, the right `sample_*` fixtures (or a deliberately-absent value), and a one-line docstring stating the expected behavior in plain language.

---

*Every claim above was checked directly against `models.py`, `services/collection_service.py`, and `tests/test_collection.py` — no behavior was inferred or assumed.*
