# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->
Used AI to orient me with the codebase, especially Collection model, routes, and services, enabling me to apply similar patterns when fixing code in Watchlist services. Used AI to stress-test my reasoning for Comments 4 and 5. Finally, used AI to proofread this PR response document.

## Comment 1 — Rename
**What I did:** Used VS Code "Find in Files" for `save_to_watchlist` and replaced each hit with `add_to_watchlist`. Three call sites turned up: the definition and its docstring in `services/watchlist_service.py`, plus the import and the call inside the `/add` endpoint in `routes/watchlist/watchlist.py`. Also updated the docstring on `add_to_watchlist()`.
**How I verified:** Re-ran "Find in Files" for `save_to_watchlist` across the whole repo, `tests/` included, and got zero results.

## Comment 2 — Deduplication
**What I did:** Followed the `add_to_collection()` pattern in `services/collection_service.py`, which queries for a matching entry and raises `AlreadyInCollectionError` when the film is already there. `add_to_watchlist()` now does the same thing: it queries `WatchlistEntry` for the same `user_id` and `film_id`, and if a row already exists it raises a new custom exception `AlreadyInWatchlistError` rather than inserting a second copy.
**How I verified:** Added a film to a user's watchlist, then tried adding the same film again; the second call raises `AlreadyInWatchlistError`.

## Comment 3 — Missing test
**What I did:** Create a new `tests/test_watchlist.py` following the same fixture and assertion structure as `tests/test_collection.py`. Write a test `test_add_to_watchlist_nonexistent_film_raises` that asserts raising `FilmNotFoundError` if a non-existent `film_id` is being added to the database.
**How I verified:** Run `pytest tests/test_watchlist.py -v` to confirm test passes.

## Comment 4 — Default visibility
**My position:** Default to `public=False` (private).
**Reasoning:** A CineLog watchlist is a record of intent: the arthouse pick you're curious about, the guilty-pleasure sequel you'd never post. Public-by-default would make people self-censor what they add, gutting the feature's value; opt-in sharing keeps the queue honest first, social second.
**Tradeoff acknowledged:** A public default would grow the social graph faster through discovery, but I'd take complete private lists over sparse public ones; a "make public" toggle can come later, the entries people never added can't.

## Comment 5 — Sort order
**My position:** Sort by "date added," newest first.
**Reasoning:** A watchlist is a behavior tool, not a catalog: people open it to act on what they just queued, so newest-first puts the fresh add where attention already is instead of burying it alphabetically. Title sort is the Collection's job, where you're looking something up rather than acting on a recent impulse.
**Engagement with reviewer's point:** The maintainer's right that people want recent additions on top, and date-added delivers exactly that; if usage data later showed users digging for older titles, I'd add a sort toggle rather than flip the default.

## Comment 6 — Rebase
**What conflicted:** While my branch was in progress, `main` was refactored to migrate film IDs from integer to UUID (`refactor: migrate film IDs from integer to UUID`). My `WatchlistEntry` had been written before that, so it declared `film_id` as `db.Integer` pointing at `film.id`. After I rebased onto the updated `main`, `Film.id` was a `db.String(36)` UUID while my watchlist foreign key was still an integer — a type mismatch on the relationship. `pytest tests/ -v` surfaced it, since inserting a UUID into an integer column failed.
**How I resolved it:** Changed `WatchlistEntry.film_id` from `db.Integer` to `db.String(36)` so the foreign key matches the new `Film.id` type. The resolved model:
```
class WatchlistEntry(db.Model):
    """Represents a film a user wants to watch (saved for later)."""
    id = db.Column(db.String(36), primary_key=True, default=generate_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False)
    film_id = db.Column(db.String(36), db.ForeignKey("film.id"), nullable=False)
    date_added = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    public = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "film_id": self.film_id,
            "date_added": self.date_added.isoformat(),
            "public": self.public,
        }
```
**How I verified no conflict remains:** Reran `pytest tests/ -v`; all tests pass, and `git log --oneline` shows a linear history with no merge commits from the rebase.

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->
The watchlist feature lets a user save films they want to watch later. Two endpoints back it: `POST /watchlist/<user_id>/add` takes a `film_id` and adds it, and `GET /watchlist/<user_id>` returns the saved films for display. Adding a film that isn't in the database raises `FilmNotFoundError`, and adding one that's already on the list raises `AlreadyInWatchlistError` instead of creating a duplicate.

**Design decisions**
- Default visibility is private (`public=False`). Sharing is opt-in, so a user's film taste stays private until they choose to expose it.
- Watchlists sort by date added, newest first (`date_added.desc()`), so the film you just queued shows up at the top where you'd look for it.

**How to test manually**
1. Start the app with `python app.py` (see README); it runs on `http://localhost:5000` against the local `cinelog.db`.
2. Find a film id and a user id. If your `cinelog.db` already has seed data, `GET /films/` lists films with their ids; you can grab a `user_id` the same way. If the database is empty, seed one of each through `flask shell`:
   ```python
   from models import db, User, Film
   u = User(username="testuser", email="test@example.com")
   f = Film(title="Paddington 2", year=2017, genre="Comedy")
   db.session.add_all([u, f]); db.session.commit()
   print(u.id, f.id)
   ```
3. Add the film: `POST /watchlist/<user_id>/add` with body `{"film_id": "<film_id>"}` — expect the new entry back.
4. Fetch it: `GET /watchlist/<user_id>` — the film should be in the response.
5. Add the same film again — the request should fail with `AlreadyInWatchlistError`.
6. Add a `film_id` that isn't in the database — expect `FilmNotFoundError`.

For automated coverage on top of the manual pass, run `pytest tests/test_watchlist.py -v` (or `pytest tests/ -v` for the whole suite).

## Commit history

![Commit history](commit_history.png)