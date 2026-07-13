# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used Claude throughout this project for:

- **Codebase orientation (Milestone 1):** Had Claude summarize `models.py` and `services/collection_service.py` before reading the review comments, and walk through what `add_to_collection()` does step by step (deduplication check, `FilmNotFoundError` handling, commit order). I verified this against the actual source before relying on it — it matched.
- **Pattern matching for the code fixes (Comments 1–3):** Used `add_to_collection()` as the template for `add_to_watchlist()`'s dedup logic and for `test_add_to_collection_nonexistent_film_raises` as the template for the new watchlist test. Claude drafted the code directly following those patterns; I reviewed each diff and ran the test suite after each change.
- **Stress-testing my Comment 4 and 5 drafts:** After I chose my positions (keep `public=True`; switch to date-added sort), I asked Claude what a careful reviewer would push back on. For Comment 4, it surfaced a distinction I hadn't made explicit — individual oversharing risk vs. a *systemic* risk (public-by-default data being aggregatable/scrapable across the whole user base at scale) — so I added that as a separate point in the tradeoff paragraph rather than only talking about one user's embarrassment. For Comment 5, it pointed out that my "alphabetical helps you search a long list" counterargument was resting on a search/filter feature that doesn't actually exist anywhere in this codebase (confirmed by grepping `routes/` — only `films.py` has genre/year filtering), so I rewrote that paragraph to be honest about that gap instead of implying search would cover it.
- **Executing the rebase and diagnosing the silent conflict (Comment 6):** The interactive rebase itself surfaced a textual `.gitignore` conflict, which was straightforward. The harder part — realizing that main's UUID refactor had silently deleted the entire `WatchlistEntry` class with *no* conflict marker — came from running the test suite immediately after the rebase completed instead of assuming "no conflicts" meant "done." Claude traced this back through `git show` on the refactor commit to confirm the class removal, then fixed the model with the correct UUID field type and verified with both `pytest` and a manual end-to-end request through the actual Flask routes.

My own reasoning/positions for Comments 4 and 5 are documented below in each section — the AI's role was checking my argument for gaps, not generating the argument.

## Comment 1 — Rename

**What I did:**
Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's `verb_to_noun` convention already used by `add_to_collection()`. Updated the import and call site in `routes/watchlist/watchlist.py`, which was the only other place the function was referenced.

**How I verified:**
Used `grep -rn "save_to_watchlist" --include="*.py" .` across the repo after the rename to confirm no remaining references to the old name. Then ran `pytest tests/ -v` to confirm nothing broke.

## Comment 2 — Deduplication

**What I did:**
Added an `AlreadyOnWatchlistError` exception (mirroring `AlreadyInCollectionError` in `collection_service.py`) and a duplicate check in `add_to_watchlist()`: before creating a new `WatchlistEntry`, it queries `WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()` and raises if a match exists. This is the exact pattern `add_to_collection()` already uses. I also noticed the watchlist route had no error handling at all (unlike the collection route, which catches `FilmNotFoundError`/`AlreadyInCollectionError` and returns 404/409), so I added the same try/except pattern to `routes/watchlist/watchlist.py` for consistency — a silent 500 on a duplicate-add wouldn't be an acceptable API response.

**How I verified:**
Wrote a standalone script that adds the same film twice for the same user and confirmed the second call raises `AlreadyOnWatchlistError` while the first succeeds, and that a nonexistent `film_id` still raises `FilmNotFoundError` as before. Also covered by the new tests in `test_watchlist.py` (Comment 3) and the full `pytest tests/ -v` run.

## Comment 3 — Missing test

**What I did:**
Created `tests/test_watchlist.py`, using `test_collection.py` as the template — same `app`, `sample_user`, and `sample_film` fixtures (in-memory SQLite, isolated per test). Added `test_add_to_watchlist_nonexistent_film_raises`, modeled directly on `test_add_to_collection_nonexistent_film_raises`, which asserts `FilmNotFoundError` is raised for a fake UUID-format `film_id`. I also added `test_add_to_watchlist_creates_entry` and `test_add_to_watchlist_duplicate_raises` so the new dedup logic from Comment 2 has direct test coverage too, rather than only being verified manually.

**How I verified:**
Ran `pytest tests/test_watchlist.py -v` (3 passed), then the full suite `pytest tests/ -v` (7 passed, including the pre-existing `test_collection.py` tests) to confirm no regressions.

## Comment 4 — Default visibility

**My position:** Watchlists should keep `public=True` as the default.

**Reasoning:** CineLog's watchlist is a social feature — the value of "here's what I want to watch" comes largely from other people being able to see it: friends browsing for a movie night, followers discovering films through what someone in their network is planning to watch, and so on. If new watchlists default to private, the vast majority of users won't go find a settings toggle to turn visibility on — they'll simply never experience the feature working as a social artifact, and CineLog loses the discovery loop it's likely counting on to drive engagement. Defaulting to public also matches CineLog's *existing* pattern: nothing else in this codebase treats user-generated content as private-by-default, so `public=True` is consistent with how the collection feature already behaves, not an arbitrary choice specific to watchlists.

**Tradeoff acknowledged:** The real cost here is that a public default can expose things a user didn't think carefully about sharing — someone might add a film that reveals something they'd rather not broadcast (taste in a sensitive genre, a film tied to a personal situation, etc.), and "opt out later" is a weaker protection than "opt in from the start," since most users never touch default settings at all. There's also a systemic version of this risk beyond individual embarrassment: if every user's watchlist is public by default, that data becomes trivially aggregatable — someone could scrape watchlists across the whole user base to build taste profiles at scale, which is a different and larger problem than any one person's list being visible. This is a genuine privacy tradeoff and not one I'm dismissing lightly. I think it's the right call for this feature given the social nature of a watchlist, but if CineLog later adds more sensitive user data (e.g. private notes, mood tags) or grows to a scale where aggregation becomes a realistic threat, that data should not inherit this default — visibility defaults need to be decided per data type and revisited as the product's risk profile changes, not applied globally and left alone.

## Comment 5 — Sort order

**My position:** Switched `get_watchlist()` to sort by `date_added` descending (newest first), matching the reviewer's preference.

**Reasoning:** A watchlist is fundamentally a "things I want to get to" list that grows opportunistically — someone hears about a film, adds it on the spot, and moves on. The most common thing a user wants to do when opening their watchlist is see what they *just* added (did that save work? what did I add last night?), which is exactly the mental model `date_added.desc()` supports. This also matches `get_collection()`'s existing sort order in this same codebase, so the two features now behave consistently instead of one being alphabetical and the other recency-based for no principled reason.

**Engagement with reviewer's point:** I agree with the reviewer's framing — "most users want to see what they added recently" is the right lens for a *watchlist* specifically, as opposed to a collection someone might browse/reference later. I considered pushing back in favor of alphabetical (useful if someone has a long watchlist and is scanning for a specific title), but decided that's a weaker argument than it first sounds: it assumes a search/filter feature exists to fall back on for that use case, and CineLog doesn't currently have one (I checked — `routes/films.py` has genre/year filtering, but there's no equivalent for watchlist or collection). So "alphabetical helps you scan for a title" is really just alphabetical order doing the job a search feature should be doing, for the minority of users with long lists, at the cost of the majority who want to see what's new. Date-added wins on balance. Implementing this also surfaced a real bug: `get_watchlist()` was calling `entry.film`, but no relationship connected `Film` and `WatchlistEntry` in `models.py` (only `Film`↔`CollectionEntry` existed), so the endpoint was broken regardless of sort order. I fixed the missing relationship in a separate commit before landing the sort-order change, and added a test (`test_get_watchlist_returns_newest_first`) that exercises both fixes together — it uses two films where the alphabetically-earlier title was added later, so a passing test can only mean the date-added sort (not a coincidental alphabetical match) is actually in effect.

## Comment 6 — Rebase

**What conflicted:** Two things, one obvious and one not.

1. *Textual conflict:* Both `main` and `feature/watchlist` independently added a `.gitignore` (add/add conflict). Main's version was a strict superset of mine (it also excludes `.pytest_cache/`), so I kept main's version and skipped my now-redundant `.gitignore` commit with `git rebase --skip`.
2. *Silent, non-textual conflict (the real one):* `main`'s `refactor: migrate film IDs from integer to UUID` commit didn't just change `Film.id` and `CollectionEntry.film_id` to `db.String(36)` — it also deleted the entire `WatchlistEntry` class from `models.py`. Because none of my branch's commits ever touched that part of the file (the model predated my branch's own commits in the shared history), git had no competing edit to flag as a conflict. The rebase completed cleanly with **zero conflict markers**, but the result was broken: `WatchlistEntry` no longer existed, so `tests/test_watchlist.py` failed at collection with `ImportError: cannot import name 'WatchlistEntry'`.

**How I resolved it:** For the `.gitignore`, I took main's version outright. For the deleted model, I re-added the `WatchlistEntry` class to `models.py`, this time with `film_id` typed as `db.String(36)` (UUID) instead of the original `db.Integer`, matching the now-UUID `Film.id` it references via foreign key. I committed this as its own `fix:` commit with a detailed message, since "the rebase auto-completed" would have been a misleading thing to tell a reviewer — the actual resolution required noticing and fixing something git didn't surface on its own.

**How I verified no conflict remains:** `git log --oneline origin/main..HEAD | grep -i merge` returns nothing — no merge commits in the branch. More importantly, since this conflict was silent, a clean rebase alone wasn't proof of correctness, so I ran the full test suite (`pytest tests/ -v`, all 8 passing) and then a manual end-to-end check hitting the actual Flask routes (`POST /watchlist/<id>/add`, a duplicate `POST` expecting `409`, and `GET /watchlist/<id>`) using a real UUID `film_id` generated by the app itself, to confirm the whole request path — not just the model definition — works correctly post-rebase.

## PR Description

### What this feature does

Adds a watchlist to CineLog — a list of films a user wants to watch later, distinct from their collection (films already watched). Includes:

- `WatchlistEntry` model (`user_id`, `film_id`, `date_added`, `public`)
- `add_to_watchlist(user_id, film_id)` — adds a film to a user's watchlist, raising `FilmNotFoundError` for a nonexistent film and `AlreadyOnWatchlistError` for a duplicate add
- `get_watchlist(user_id)` — returns a user's watchlist, sorted newest-added first
- `GET /watchlist/<user_id>` and `POST /watchlist/<user_id>/add` endpoints, with proper 404/409 error responses

### Design decisions

- **Default visibility (`public=True`):** Kept public-by-default, optimizing for the feature's social/discovery value (friends and followers can see what you plan to watch) and consistency with how the rest of the app treats user data. Full reasoning and the acknowledged privacy tradeoff (including an aggregation/scraping risk beyond individual oversharing) are in `pr-response.md` under Comment 4.
- **Sort order (date-added vs. alphabetical):** Switched to date-added, newest first, matching the reviewer's preference and `get_collection()`'s existing sort order. Full reasoning, including why the alphabetical counterargument didn't hold up (no search feature exists in this codebase to fall back on), is in `pr-response.md` under Comment 5.

### How to manually test

1. Set up the environment and run the app:
   ```
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   python app.py
   ```
2. Create a user and a film (via `python` shell or existing endpoints — there's no seed script), noting their generated UUIDs.
3. Add a film to the watchlist:
   ```
   curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "<film_id>"}'
   ```
   Expect `201` with the new entry (including `public: true`).
4. Repeat the same request — expect `409` with an "already on this user's watchlist" error.
5. Try a fake `film_id` (e.g. `00000000-0000-0000-0000-000000000000`) — expect `404` with a "no film found" error.
6. View the watchlist:
   ```
   curl http://127.0.0.1:5000/watchlist/<user_id>
   ```
   Add a second film and confirm it appears **first** in the response (newest-added-first sort).
7. Run the automated suite: `pytest tests/ -v` — all 8 tests (4 collection, 4 watchlist) should pass.

## Git Log Screenshot
x
![Git log screenshot](Screenshot/git-log.png)