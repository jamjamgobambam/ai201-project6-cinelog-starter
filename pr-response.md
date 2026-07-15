# PR Response Doc — CineLog Watchlist Feature

## AI Usage
I used Gemini to help orient me to the codebase architecture (understanding `models.py` and the collection service) before diving into the code. I also used it to stress-test my design decisions for Comments 4 and 5. 

For Comment 4 (visibility), I asked for a counterargument to my `public=False` decision. The AI pointed out the risk to organic discovery in a community app, which I incorporated into my tradeoff analysis. 

For Comment 5 (sort order), since I agreed with the maintainer's date-added preference, I asked the AI what tradeoff I was missing. It highlighted the friction of finding specific films in large lists without alphabetical sorting. I added this nuance to my final response to show I had considered the platform's long-term scale.

## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` to match the project's established `verb_to_noun` naming convention (mirroring `add_to_collection()`). To find all call sites, I used my code editor's project-wide search (Find in Files) for "save_to_watchlist". I found the single usage in `routes/watchlist/watchlist.py` and updated both the import statement and the function call.
**How I verified:** I ran the test suite and started the local application to verify there were no unresolved references or `ImportError` crashes after the rename.

## Comment 2 — Deduplication
**What I did:** Added a deduplication check inside `add_to_watchlist()`. I mirrored the exact pattern used in `add_to_collection()`, including creating a custom `AlreadyInWatchlistError` exception class at the top of the file. 
**How I verified:** I verified the logic works by proactively querying the database before making any changes. The code runs `WatchlistEntry.query.filter_by(user_id=user_id, film_id=film_id).first()`. If it detects an existing entry, it halts execution and raises the custom `AlreadyInWatchlistError`. This ensures the code never reaches `db.session.add()`, keeping the database clean of duplicate rows.

## Comment 3 — Missing test
**What I did:** Created a new file `tests/test_watchlist.py` to handle testing for the watchlist service. I used `test_add_to_collection_nonexistent_film_raises` from `tests/test_collection.py` as my exact model. I imported the same `app` and `sample_user` fixtures to set up the in-memory SQLite database.
**How I verified:** I ran `pytest tests/test_watchlist.py -v`. I verified that calling `add_to_watchlist()` with a fake integer `film_id` (like `99999`) correctly triggers a `with pytest.raises(FilmNotFoundError):` assertion, confirming the function handles nonexistent films exactly like the collection service does.

## Comment 4 — Default visibility
**My position:** I implemented a default of `public=False` (private by default) for watchlists, while exposing a `public` parameter on the endpoint so clients can explicitly set it to `True`.
**Reasoning:** I am optimizing for user trust and psychological safety. A watchlist often contains aspirational or guilty-pleasure films that a user might not feel ready to broadcast to their network. If users feel their uncurated interests are immediately public, they may hesitate to use the feature at all, reducing overall engagement. By making it private by default, we encourage users to freely add films without fear of judgment, while still giving them the agency to share the list when they are ready. 
**Tradeoff acknowledged:** Because CineLog is a community app, the major tradeoff here is social friction. By requiring an explicit opt-in for public sharing, we will likely see a lower total volume of public watchlists compared to a `public=True` default. This could temporarily reduce organic film discovery among peers. However, I believe the long-term user trust gained outweighs the short-term dip in social sharing.

## Comment 5 — Sort order
**My position:** I agree with changing the default sort order to "date added" (descending/newest first).
**Reasoning:** Functionally, a watchlist acts as a dynamic queue rather than a static library. When users open their list, the highest-intent action is usually to watch the film they most recently heard about and saved. Sorting alphabetically scatters these recent additions, creating unnecessary friction when a user is deciding what to watch tonight.
**Engagement with reviewer's point:** I completely agree with your assessment and have updated the `get_watchlist` query to use `.order_by(WatchlistEntry.date_added.desc())`. However, I want to acknowledge the tradeoff: as a user's watchlist grows past 50+ items, finding a *specific* older film becomes a scrolling chore without alphabetical predictability. While date-added is the right default for our core loop, we will likely need to introduce a frontend sorting toggle or search bar as the platform scales.

## Comment 6 — Rebase
**What conflicted:** The `main` branch refactored the application to use UUID strings for film IDs, but my `feature/watchlist` branch was originally written using integer IDs. When rebasing, this created a conflict in `models.py` where the branches diverged on the `WatchlistEntry` schema, eventually causing an `ImportError` because the class failed to load. Furthermore, my type hints and test data still assumed integers.
**How I resolved it:** I ran `git fetch origin` followed by `git rebase origin/main`. I manually updated `models.py` so the `film_id` column in `WatchlistEntry` correctly used `db.String(36)` instead of `db.Integer`. I also updated the parameter documentation in `services/watchlist_service.py` and changed the hardcoded `99999` integer to a standard UUID string in `tests/test_watchlist.py`. After staging the fixed files, I finalized the process with `git rebase --continue`.
**How I verified no conflict remains:** I ran `pytest tests/test_watchlist.py -v` to confirm the application could successfully import the updated model and that the code correctly handled nonexistent UUIDs without throwing type errors. Finally, I verified the git tree using `git status` and checked my commit history to ensure my commits were placed cleanly on top of `main` without any merge commits.

## Commit History
![git log --oneline Screenshot](Screenshot-git-log--oneline.png)

## PR Description
## Feature Overview
This PR introduces the Watchlist feature, allowing users to save films they intend to watch later. It includes the new `WatchlistEntry` database model, core service logic in `services/watchlist_service.py`, and the corresponding REST API endpoints. 

## Design Decisions
* **Visibility (Comment 4):** Watchlists default to `public=False` to prioritize user privacy and trust, though the endpoint accepts a `public` parameter to explicitly override this.
* **Sort Order (Comment 5):** The `get_watchlist` function returns films sorted by `date_added` descending (newest first) rather than alphabetically, optimizing for the common user journey of finding recently queued films.

## Manual Testing Steps
1. Start the local server by running `python app.py`.
2. Use an API client (like cURL or Postman) to make a POST request to `/watchlist/<user_id>/add` with a valid JSON payload containing a `film_id` (UUID).
3. Make a GET request to `/watchlist/<user_id>` to verify the film was successfully added and the data is returned in the correct descending date order.
4. Verify backend stability by running the complete automated test suite: `pytest tests/test_watchlist.py -v`.