# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used AI for two things on this project:
- **Verifying formatting of this Markdown file** — checking that the `pr-response.md` sections were well-structured and consistently formatted.
- **The rebase step** — help working through rebasing `feature/watchlist` onto `main`, resolving the conflicts, and verifying the resulting history.

## Comment 1 — Rename
**What I did:**
I renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the `verb_to_noun` naming convention used by the collection service (`add_to_collection`), then updated every call site.
**Where I found the call sites and how I confirmed none were missed:**
I ran a project-wide search (find-all-references / `grep`) for both `save_to_watchlist` and `add_to_watchlist`. That surfaced three references: the function definition in `services/watchlist_service.py`, the import in `routes/watchlist/watchlist.py`, and the call inside `add_film()` in that same route file. I updated the import and the call, then re-ran the search for `save_to_watchlist` — it returned **zero results**, confirming no call site was missed.
**How I verified:**
After the rename I ran the test suite, which passes and exercises the renamed function end to end.

## Comment 2 — Deduplication
**What the deduplication does:**
Before inserting, `add_to_watchlist()` queries for an existing entry with the same `(user_id, film_id)` using `WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()`. If one already exists, it raises a new `AlreadyInWatchlistError` and does **not** insert — so the same film can't be added to a user's watchlist twice and no duplicate row is created. (The film-existence check with `FilmNotFoundError` runs first.)
**How I looked at the existing pattern:**
I looked at how `add_to_collection()` in `services/collection_service.py` handles this: it does an existence check on `(user_id, film_id)` and raises `AlreadyInCollectionError` on a duplicate. I mirrored that pattern — the same check plus a parallel `AlreadyInWatchlistError` exception — rather than reusing its code.
**How I verified:**
I wrote a throwaway script and ran it against the project's `.venv` (in-memory SQLite). All checks passed: the first add succeeds, a second add of the same `(user_id, film_id)` raises `AlreadyInWatchlistError`, only one row persists after the duplicate attempt, and a nonexistent `film_id` still raises `FilmNotFoundError`. This mirrors the structure of `test_add_to_collection_duplicate_raises` (add once, assert the second add raises, assert the row count is 1).

## Comment 3 — Missing test
**What the test checks:**
I added `tests/test_watchlist.py` with `test_add_to_watchlist_nonexistent_film_raises`. It targets the **nonexistent-`film_id`** case: calling `add_to_watchlist()` with a `film_id` that doesn't exist in the database raises `FilmNotFoundError`, rather than creating an entry or surfacing a raw database error.
**Which existing test I modeled it after:**
I modeled it on `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py`, reusing the same `app` and `sample_user` fixtures and the same `with pytest.raises(FilmNotFoundError):` assertion shape. The fake `film_id` is a UUID string to match `Film.id` after the integer→UUID refactor.
**How I verified:**
The test passes under pytest against the project's `.venv`.
## Comment 4 — Default visibility
**My position:**
I believe that I should keep the code as it is now. This optimizes for: discovery and the social/sharing nature of the product. 
**Reasoning:**
Watchlists are more valuable when friends can see "what you're planning to watch," get recommendations, and compare lists. A public default maximizes the content that makes a social film app feel alive, and it matches user expectation on platforms like Letterboxd where lists are shared by default.
**Tradeoff acknowledged:**
I acknowledge that it leaks user intent by default. Since a watchlist reveals what someone plans to do, which can be sensitive (a film about a diagnosis, a breakup, a religion they're exploring). Privacy-by-default is the safer ethical and regulatory posture — under a "privacy by design" principle (GDPR Art. 25), the least-surprising default for personal data is the private one. A public default means every user is exposed until they find a setting that, right now, doesn't even exist.

## Comment 5 — Sort order
**My position:**
The watchlist currently sorts **alphabetically by film title** (`get_watchlist` orders by `Film.title.asc()`), and I've kept that as the default.
**Reasoning:**
Alphabetical order is stable and predictable — a film's position doesn't move when other films are added or removed, so the list works as a reference catalog you can scan to answer "is X already on my watchlist?" in one glance. For a large watchlist, findability beats recency.
**Engagement with reviewer's point:**
I acknowledge this goes against the reviewer's stated preference for "date added / newest first," and I see the tradeoff: alphabetical ordering buries recency, so the film you just added can land in the middle of the list instead of jumping to the top, and the ordering carries no signal about what you actually intend to watch next. If recency turns out to matter more to users than findability, the fix is a one-line change in `get_watchlist` (`Film.title.asc()` → `WatchlistEntry.date_added.desc()`), or better, a user-selectable sort so neither default is forced on everyone.

## Comment 6 — Rebase
**What conflicted:**
Two things conflicted when I ran `git rebase origin/main`. First, a trivial add/add conflict in `.gitignore` — both main and my branch had independently created the file, so the duplicate lines collided. Second, and the important one, was the integer-vs-UUID film ID conflict: main had refactored `Film.id` from an integer to a UUID (`String(36)`) in "refactor: migrate film IDs from integer to UUID," but my feature/watchlist branch still modeled `WatchlistEntry.film_id` as an integer. Because main had rewritten `models.py` and my branch added a whole new `WatchlistEntry` class to it, the two changes collided in the same file.

**How I resolved it:**
For `.gitignore` I deleted the conflict markers and kept the union of both sides' entries, then `git add .gitignore` and `git rebase --continue`. For the film ID conflict, I made the watchlist code consistent with main's UUID refactor: I changed `WatchlistEntry.film_id` from `db.Integer` to `db.String(36)` (a UUID, matching `Film.id` and `CollectionEntry.film_id`), and updated the stale integer references — the service and route docstrings (`int` → UUID) and the test's fake film id (`999999` → a UUID string). I captured this in a dedicated commit, `fix: update WatchlistEntry film_id to UUID after main branch refactor`, so the UUID fix is easy to find in the history. I resolved the whole thing with rebase (not merge) so the branch history stays linear — no "Merge branch" commits.

**How I verified no conflict remains:**
I confirmed `git rebase` reported "Successfully rebased and updated refs/heads/feature/watchlist" with no remaining conflict markers. I checked history is linear: `git log --oneline --merges origin/main..HEAD` returns nothing (no merge commits), and `git log --graph origin/main..HEAD` is a straight line. I confirmed the UUID fix took: `WatchlistEntry.film_id` reports type `VARCHAR(36)`, `from models import WatchlistEntry` imports cleanly, the full test suite passes (5 passed) against the `.venv`, and an end-to-end `add_to_watchlist()` call with a real UUID film id creates an entry with a valid 36-char UUID `film_id`.

**Commit History Documentation**
![Project Screenshot](codepath_pro6_SS.png)

## PR Description

### What this feature does
Adds a **watchlist** to CineLog — a list of films a user wants to watch (distinct from the collection, which is films they've already watched). It introduces:
- A `WatchlistEntry` model (`user_id`, `film_id`, `date_added`, `public`), with `film_id` as a UUID matching `Film.id`.
- A service layer in `services/watchlist_service.py`:
  - `add_to_watchlist(user_id, film_id)` — adds a film after checking it exists (`FilmNotFoundError`) and isn't already on the watchlist (`AlreadyInWatchlistError`).
  - `get_watchlist(user_id)` — returns the user's watchlist as a list of film dicts with `date_added` and `public` attached.
- Two endpoints under the `watchlist` blueprint (`/watchlist`):
  - `GET /watchlist/<user_id>` — view a user's watchlist.
  - `POST /watchlist/<user_id>/add` — add a film (`{ "film_id": <uuid> }`).

### Design decisions
1. **Default visibility — `public=True`.** New watchlist entries are public by default, optimizing for the social/discovery nature of the product (friends can see what you plan to watch). The acknowledged tradeoff is that this exposes user intent by default; see Comment 4 for the full reasoning and the privacy tradeoff.
2. **Sort order — alphabetical by title.** `get_watchlist` returns films ordered by `Film.title.asc()`. This favors a stable, scannable list (findability) over recency. This intentionally differs from the reviewer's "date added" preference; see Comment 5 for the reasoning and the one-line path to change it.

### How to manually test
1. **Set up and run the app:**
   ```
   pip install -r requirements.txt
   python app.py
   ```
   The app starts on `http://127.0.0.1:5000`.
2. **Create a user and a film** (needed because `add_to_watchlist` validates both). Using the Flask shell:
   ```
   flask shell
   >>> from app import db
   >>> from models import User, Film
   >>> u = User(username="ada", email="ada@example.com"); f = Film(title="Dune", year=2021)
   >>> db.session.add_all([u, f]); db.session.commit()
   >>> print(u.id, f.id)   # note these UUIDs for the requests below
   ```
3. **Add a film to the watchlist** (replace `<USER_ID>` / `<FILM_ID>` with the UUIDs above):
   ```
   curl -X POST http://127.0.0.1:5000/watchlist/<USER_ID>/add \
        -H "Content-Type: application/json" \
        -d '{"film_id": "<FILM_ID>"}'
   ```
   Expect `201 Created` and the new entry as JSON (with `public: true`).
4. **View the watchlist:**
   ```
   curl http://127.0.0.1:5000/watchlist/<USER_ID>
   ```
   Expect a JSON array containing the film, ordered alphabetically by title.
5. **Verify deduplication** — run the same POST from step 3 again. Adding the same film twice raises `AlreadyInWatchlistError` (no duplicate row is created).
6. **Verify validation** — POST with a `film_id` that doesn't exist. Expect a `FilmNotFoundError` (film is not added).
7. **Run the automated tests:**
   ```
   python -m pytest tests/test_watchlist.py -v
   ```