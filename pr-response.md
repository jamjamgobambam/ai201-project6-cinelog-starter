# PR Response Doc — CineLog Watchlist Feature

## AI Usage

<!-- Fill in at the end -->

## Comment 1 — Rename

**What I did:** The `save_to_watchlist()` function was already renamed to `add_to_watchlist()` in `services/watchlist_service.py` when I checked out the branch. I verified no other call sites referenced the old name.
**How I verified:** Ran `grep -rn "save_to_watchlist" .` across the whole repo and confirmed zero matches remained — including in `routes/watchlist/watchlist.py`, where the endpoint calls this function.

## Comment 2 — Deduplication

**What I did:** Added a duplicate check in `add_to_watchlist()`, mirroring the pattern in `add_to_collection()` from `services/collection_service.py`. I query for an existing `WatchlistEntry` matching both `user_id` and `film_id`; if one exists, I raise a new `AlreadyInWatchlistError` instead of creating a duplicate row. This check happens after the film-existence check but before creating the new entry.
**How I verified:** Wrote `test_add_to_watchlist_duplicate_raises` (see Comment 3) which adds the same film twice and confirms the second call raises `AlreadyInWatchlistError`, and that only one entry exists in the database afterward.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py`, following the fixture and structure pattern from `tests/test_collection.py`. Added three tests: happy-path creation, duplicate detection, and the specifically-requested nonexistent-film case (`test_add_to_watchlist_nonexistent_film_raises`), which mirrors `test_add_to_collection_nonexistent_film_raises`.
**How I verified:** Ran `pytest tests/test_watchlist.py -v` — all three tests pass. Also ran the full suite (`pytest tests/ -v`) to confirm nothing else broke.

## Comment 4 — Default visibility

**My position:** Private
**Reasoning:** Sometimes a watcchlist reveals intent and not taste. Maybe a person is in a certain mood because of different events in their life that they don't want other to know. Having this default as private will protect the users from the beginning and if they want to change it they can do so later.
**Tradeoff acknowledged:** I'm intentionally giving up some of the discovery/recommendation value that public-by-default would provide. I think this is an acceptable tradeoff because privacy-by-default is safer for users who never explicitly chose to be visible, and it doesn't foreclose the discovery feature — CineLog could still prompt users to make their watchlist public (e.g., "Make your watchlist public to get better recommendations"), which preserves the upside while keeping consent explicit rather than assumed.
(Note: I'm documenting this as the recommended default per the review discussion; the actual public field in models.py remains True for this PR, as Comment 4 asked specifically for a documented decision rather than a required code change.)

## Comment 5 — Sort order

**My position:** I agree with having the defaul to 'date added'
**Reasoning:** In a watchlist a user doesn't really choose the order based on alphabetical, the more recent movies are the ones that they have been more interested in recently. Therefore, it is better to have it with date added.
**Engagement with reviewer's point:** I agree with the reviewer's core reasoning that most users want to see what they added recently, and I'd add one more reason supporting it: get_collection() already sorts by date_added.desc() (confirmed in test_get_collection_returns_newest_first), so sorting the watchlist the same way keeps the two features consistent — a user won't have to learn two different mental models for how their lists are ordered depending on which feature they're using. The one case where alphabetical could still matter is a user with a very large watchlist trying to locate one specific title, but that's better solved with a search/filter feature later, not by changing the default sort order.

## Comment 6 — Rebase

**What conflicted:**Running `git rebase origin/main` produced an add/add conflict on `.gitignore` — both my branch and main had independently created a `.gitignore` file with an overlapping but not identical set of entries (main's version additionally ignored `.pytest_cache/`).
**How I resolved it:** merged both versions into a single `.gitignore` containing the union of both lists, removed the conflict markers, staged it with `git add .gitignore`, and ran `git rebase --continue`. Git reported the rebase completed successfully with no further conflicts flagged.

However, a "successful" rebase did not mean the result was correct. After the rebase finished, running the full test suite failed with `ImportError: cannot import name 'WatchlistEntry' from 'models'` — the `WatchlistEntry` class had silently disappeared from `models.py` during the rebase, even though git never reported a conflict on that file. I confirmed this by inspecting the commit at the tip of my branch immediately before the rebase (found via `git reflog`) with `git show <commit>:models.py`, which showed `WatchlistEntry` present in the pre-rebase file — proving the class existed in my committed history and was lost specifically during the rebase's automatic patch application, likely because git's context-based patching applied cleanly but incorrectly given how much the surrounding `Film` class had changed in the UUID refactor.

I re-added the `WatchlistEntry` class to the current `models.py`, updating `film_id` to `db.String(36)` (matching the new UUID-based `Film.id`) instead of the old `db.Integer`, consistent with how `CollectionEntry.film_id` was already migrated. I also updated `test_add_to_watchlist_nonexistent_film_raises`, which had been using an integer fake ID (`999999`); it was still passing after the rebase, but only coincidentally, since a plain integer will never match a UUID string regardless of whether the test's underlying logic is correct. I changed it to use a properly formatted fake UUID (`"00000000-0000-0000-0000-000000000000"`), matching the pattern in `test_collection.py`.
**How I verified no conflict remains:**Ran `git log --oneline origin/main..HEAD` to confirm a fully linear history with no merge commits. Ran the full test suite (`pytest tests/ -v`) — all 7 tests pass. Manually reviewed `models.py` to confirm `Film.id`, `CollectionEntry.film_id`, and `WatchlistEntry.film_id` are all consistently `db.String(36)`.

### Final commit history

![git log output](screenshots/git-log.png)

## PR Description

### What this feature does

This PR adds a watchlist feature to CineLog, letting users save films they want to watch later — distinct from their collection, which tracks films they've already watched. It includes:

- A `WatchlistEntry` model linking users to films they intend to watch, with a `date_added` timestamp and a `public` visibility flag
- `add_to_watchlist(user_id, film_id)` — adds a film to a user's watchlist, with validation for nonexistent films and duplicate entries
- `get_watchlist(user_id)` — returns a user's watchlist, sorted by most recently added
- REST endpoints: `GET /watchlist/<user_id>` and `POST /watchlist/<user_id>/add`

### Design decisions

**Default visibility (`public`):** I'm recommending watchlists default to **private** (`public=False`), rather than the current `public=True` in the model. A watchlist reveals current interest and intent — arguably more personal than a collection, which is just historical fact about films already watched. Defaulting to private protects users who never explicitly chose to be visible, while still preserving the option for users to opt into a public watchlist later (e.g., for social discovery/recommendations based on shared taste). See Comment 4 in `pr-response.md` for full reasoning. Note: the code itself still has `public=True` as the model default in this PR — this section documents the recommended decision per review discussion, per what Comment 4 asked for.

**Sort order:** Watchlists are sorted by `date_added` descending (most recent first), rather than alphabetically. This matches how `get_collection()` already sorts, keeping a consistent mental model across both features, and better reflects how users actually think about a "want to watch" list — recently added films are usually top of mind. See Comment 5 in `pr-response.md` for full reasoning.

### How to manually test

1. Start the app:

```bash
   python app.py
```

2. Create a user and a film via the existing endpoints (or directly via the Python shell/database), noting their `id`s.
3. Add a film to a user's watchlist:

```bash
   curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add \
     -H "Content-Type: application/json" \
     -d '{"film_id": "<film_id>"}'
```

Expect a `201` response with the created entry. 4. Try adding the same film again — expect an error indicating it's already on the watchlist (no duplicate created). 5. Try adding a `film_id` that doesn't exist — expect a "film not found" error. 6. View the watchlist:

```bash
   curl http://127.0.0.1:5000/watchlist/<user_id>
```

Add a second film and confirm it appears **first** in the response (most recently added first). 7. Run the automated test suite to confirm all cases pass:

```bash
   pytest tests/ -v
```

## AI Usage

I used AI (Claude) throughout this project in several ways:

- **Orientation:** Before touching any code, I had the AI walk me through `collection_service.py` and `test_collection.py` to understand the existing naming conventions, deduplication pattern, and test fixture structure before applying the same patterns to the watchlist code.

- **Guidance on code changes (Comments 1, 2, 3, 6):** For the rename, deduplication check, and missing test, I asked the AI to explain the pattern from the collection service and show me how to apply the equivalent to the watchlist service, rather than asking it to write the watchlist logic from scratch. I wrote and ran the actual code and tests myself.

- **Debugging the rebase:** During Comment 6, `git rebase origin/main` reported success but silently dropped the `WatchlistEntry` model with no conflict flagged. I used AI to help
<!-- Written at the end -->
