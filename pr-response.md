# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->
**Instance 1:**
I used Claude to develop my understanding of how custom exceptions propegate up to the calling function, which in this case is the routes layer.

**Instance 2:**
I used Claude to understand common git commands for checking conflict diffs (`git diff`, `git diff --ours`, `git diff --theirs`).

**Instance 3:**
I asked Claude to investigate my design decision for default visibility as a careful code reviwer would. It highlighted that my acknowledged tradeoff of defaulting to visibility to private isn't just avoiding the failure mode of a user sharing information they don't want to share, but that it is also introducing a failure mode of limiting users who are fine with sharing the experience of doing so. It is a subtle but important distinction that helped me see the tradeoff argument from the new user perspective I had not considered.

---

## Comment 1 — Rename
**What I did:** Changed `save_to_watchlist()` function name to `add_to_watchlist()` in `services/watchlist_service.py` and `routes/watchlist/watchlist.py` to comply with codebase naming conventions. <br>
**How I verified:** Used IDE search function to verify no instances of `save_to_watchlist()` remain after update.

## Comment 2 — Deduplication
**What I did:** Added logic to check if a film is already in a user's watchlist before adding a film to the watchlist. If the film is already in the user's watchlist, a `AlreadyInWatchListError` is raised. <br>
**How I verified:** Wrote a test `test_add_to_watchlist_duplicate_raises()` modeled on `test_add_to_collection_duplicate_raises()` to verify the `AlreadyInWatchlistError` is raised when attempting to add a film already in the watchlist. Ran the test to confirm it passes.


## Comment 3 — Missing test
**What I did:** Added `tests/test_watchlist.py` and `test_add_to_watchlist_nonexistent_film_raises()` to verify `FilmNotFoundError` is raised when `add_to_watchlist()` is called on a non-existat film. Modeled after `test_add_to_collection_nonexistent_film_raises()` in `tests/test_collection.py`. <br>
**How I verified:** Ran `tests/test_watchlist.py` to confirm test passes.

## Comment 4 — Default visibility
**My position:** Revising `public = True` default to `False` (private) for `WatchlistEntry` model attribute `public` in `models.py`. <br>
**Reasoning:** On reflection, a user's film preferences may be deeply personal, and therefore they might only wish to use CineLog for its logging feature and/or to follow other user's whose taste they admire. Defaulting watchlists to public could result in a user sharing film preferences that they don't wish to share. By defaulting to private, we give our users privacy protections and thus build trust. Trust is quicker to lose and harder to build back than engagement is to grow; a leaked private preference is irreversible once seen, whereas a quiet launch just delays growth. <br>
**Tradeoff acknowledged:** By defaulting list visibility to False (private), we inherently limit the community aspect of CineLog initially. With an opt-in approach, CineLog could appear more "quiet" to new users than an opt-out approach. Additionally, if users want to share their collections and watchlists with friends, they will have to opt-in on a list-by-list or global basis. Such opt-in features are not yet implemented so all user watchlists will be private until such features are implemented.

## Comment 5 — Sort order
**My position:** Stick with alphabetical sorting. <br>
**Reasoning:**  When the user goes to select a film to watch from the watchlist, sorting by date added could bias the user to more frequently select the most recently added film as people tend to gravitate towards the first or last item of a sequence. Over time, the most recently added film could get disproportionately selected meaning older watchlist entries could go unseen. This could stifle discovery and diminish the user's experience overall. Alphabetical order avoids this and film choice stays entirely driven by title rather than placement in the list. <br>
**Engagement with reviewer's point:** Date-added sorting is right for the collection, since a collection is a chronological log of films already watched. Users expect the most recent entry first, and it captures the moment a preference was recorded. I don't believe that reasoning transfers to a watchlist though since a watchlist is a set of pending choices, not a record of past events. Recency isn't meaningful the same way. For the bias reasons above, I'd keep watchlist sorting alphabetical.

## Comment 6 — Rebase
**What conflicted:** Film IDs were refactored to use UUIDS instead of integers. The `WatchlistEntry` model from the feature branch used the pre-refactor integer type instead of the new UUID. <br>
**How I resolved it:** Updated `film_id = db.Column(db.Integer, db.ForeignKey("film.id"), nullable=False)` to `film_id = db.Column(db.String(36), db.ForeignKey("film.id"), nullable=False)`. I also updated the docstring in `add_to_watchlist()` to reflect the updated data type. <br>
**How I verified no conflict remains:** 
- Checked for leftover conflict markers and found none. Confirmed with `git diff --check`. 
- After the initial conflict was found, I observed that `models.py` appeared under an "Unmerged paths" header after running `git status`. After making changes and staging `models.py` I observed `models.py` moved under the "Changes to be committed:" header.

---

## Stretch Feature - Second test
**Edge case covered:** `add_to_watchlist()` should raise an `AlreadyInWatchlistError` when attempting to add a film to a watchlist it already belongs to rather than silently create a duplicate entry. <br>
**Reasoning:** The deduplication logic added to address comment 3 in `add_to_watchlist()` contains two distinct pieces that are worthy of independent verification. The function should raise the appropriate error if the film to be added to the watchlist is already in the watchlist. Second, the error handling should take place before entry is added; it is not enough to just raise the error, the function must also not add the entry to the database. This test checks that the error was raised and that the entry is never added to the database. 

---

## Git Log Screenshot

[Git log screenshot.](git-log-screenshot.png)

**Note on `bbe206c` (merge commit visible in the screenshot):** This commit is an ancestor on `main`, merged before this branch existed. It was not introduced by this PR. `git log --oneline origin/main..HEAD` shows this branch's actual contribution is fully linear with no merge commits, consistent with `CONTRIBUTING.md`'s rule against merging `main` into a feature branch (I used `git rebase origin/main` as specified). Rewriting `bbe206c` itself would mean rewriting shared `main` history, which is outside a feature-branch author's scope.

---

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->

### What this feature does

Adds a watchlist to CineLog where users can keep track of films they want to watch. A watchlist is distinct from a collection, which is a list of films the user has already watched. Includes a new `WatchlistEntry` model in `models.py`, service functions in `services/watchlist_service.py` and the following REST endpoints:
- `GET /watchlist/<user_id>` returns the watchlist containing all the films the user wants to watch.
- `POST /watchlist/<user_id>/add` adds a film to the user's watchlist.

A film can only appear on a user's watchlist once; duplicates are rejected.

### Design decisions

#### Default Visibility

Watchlist visibility changed to `public = False` (private). A user's film preferences may be deeply personal, and therefore they might only wish to use CineLog for its logging feature and/or to follow other user's whose taste they admire. Defaulting watchlists to public could result in a user sharing film preferences that they don't wish to share. By defaulting to private, we give our users privacy protections and thus build trust. Trust is quicker to lose and harder to build back than engagement is to grow; a leaked private preference is irreversible once seen, whereas a quiet launch just delays growth. The tradeoff is that the community aspect of CineLog will feel more quiet until opt-in features are implemented, which may stifle platform growth. Additionally, users tend not to change defaults, so the opt-in approach could have negative long-term impacts even when such features are implemented.

#### Sort Order

`get_watchlist()` retains alphabetical (`asc`) sorting for films in the watchlist. Sorting by date added could bias the user to more frequently select the most recently added film as people tend to gravitate towards the first or last item of a sequence. Over time, this could stifle discovery. Recency isn't as meaningful for a watchlist as it is a collection, and it can introduce unconscious selection bias that in the long term could stifle discovery as older entrees go unwatched. By keeping the sort order alphabetical, we eliminate any list placement bias. 

### How to manually test

1. Start the app using `python app.py`.
2. Seed a new user and get a valid `film_id` from the database. Seed a film if the database is empty.
3. Add a film to the watchlist (enter the `user_id` and `film_id`). Expect 201 with the entry JSON.
```bash
curl -i -X POST http://localhost:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_id>"}'
```
4. Confirm the film appears in the watchlist (enter `user_id`). Expect one entry.
```bash
curl -s http://localhost:5000/watchlist/<user_id>
```
5. Confirm no duplicate entry is made (enter the `user_id` and `film_id`). Expect `409` with `{"error": "Film '<film_id>' is already in the user's watchlist"}`.
```bash
curl -i -X POST http://localhost:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "<film_id>"}'
```
6. Confirm no entry is made with a non-existent film (enter `user_id`). Expect `404` with `{"error": "No film found with id '00000000-0000-0000-0000-000000000000'"}`. 
```bash
curl -i -X POST http://localhost:5000/watchlist/<user_id>/add \
  -H "Content-Type: application/json" \
  -d '{"film_id": "00000000-0000-0000-0000-000000000000"}'
```
7. Confirm the film appears in the watchlist (enter `user_id`) and is the only film in the watchlist. Expect one entry.
```bash
curl -s http://localhost:5000/watchlist/<user_id>
```
