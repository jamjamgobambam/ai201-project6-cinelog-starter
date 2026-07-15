# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:**
I renamed save_to_watchList() to add_to_watchlist() which matches the verb_to_noun convention used in collection service. I also added my own function, avoiding deduplication code, by adding a new AlreadyInWatchListError exception. I also added a filter_by(user_id, film_id).first() guard which raises before inserting. This mirrors the collection service's pattern rather than reusing its code. Then, I updated the import and call site in add_film() to add_to_watchlist().
**How I verified:**
I verified my changes worked by running the test suite. 

## Comment 2 — Deduplication
**What I did:**
I added deduplication logic to add_to_watchlist() in services/watchlist_service.py. I made sure to follow the same pattern, which is to check the existence first, then a dedup guard before insert. I looked in services/watchlist_service.py:17 — the definition, routes/watchlist/watchlist.py:8 — the import, and routes/watchlist/watchlist.py:32 — the call in add_film() to find the call sites. 
**How I verified:**
I wrote a throwaway script and ran it against the project's .venv. This builds an in-memory SQLite app, and checked (all passed): first add succeeds, second add of the same (user_id, film_id) raises AlreadyInWatchListError, only one row persists after deduplication attempt, and a nonexistent film_id still raises FilmNotFoundError. The Test I used here is the test_add_to_collection_duplicate_raises. Since my verification replicates its structure, I can add once and assert the second add to raise the "already in error", then assert the count to 1. 

## Comment 3 — Missing test
**What I did:**
I created a new test file called test_watchlist.py, which contains the same logic as the test for add_to_watchlist(). In order to find the call sites, I looked across the repo for add_to_watchlist() and save_to_watchlist. The add_to_watchlist call sites are: the definition at services/watchlist_service.py:17, the import at routes/watchlist/watchlist.py:8, and the call at routes/watchlist/watchlist.py:32. No save_to_watchlist references remain (only a mention in your pr-response.md write-up, which is prose, not code). This test file adds one more call site — the test itself.
**How I verified:**
 How I verified the deduplication logic works is done in a previous step via a throwaway scratchpad script run against the .venv: first add succeeded, a duplicate (user_id, film_id) raised AlreadyInWatchlistError, the row count stayed at 1, and a nonexistent film raised FilmNotFoundError. This step's test doesn't re-check dedup — it covers the nonexistent-film path you asked for — and it now passes under pytest against the .venv (1 passed).
## Comment 4 — Default visibility
**My position:**
I believe that I should keep the code as it is now. This optimizes for: discovery and the social/sharing nature of the product. 
**Reasoning:**
Watchlists are more valuable when friends can see "what you're planning to watch," get recommendations, and compare lists. A public default maximizes the content that makes a social film app feel alive, and it matches user expectation on platforms like Letterboxd where lists are shared by default.
**Tradeoff acknowledged:**
I acknowledeg that it leaks user intent by default. Since a watchlist reveals what someone plans to do, which can be sensitive (a film about a diagnosis, a breakup, a religion they're exploring). Privacy-by-default is the safer ethical and regulatory posture — under a "privacy by design" principle (GDPR Art. 25), the least-surprising default for personal data is the private one. A public default means every user is exposed until they find a setting that, right now, doesn't even exist.

## Comment 5 — Sort order
**My position:**
I believe that we should keep the maintainer's preference, where watchlists are defaulted to date added/newest first. 
**Reasoning:**
This is because it optimizes for recency and momentum. A watchlist is a queue of intent — "stuff I recently decided I want to watch." The item a user just added is the one most likely on their mind, and the one they're most likely to act on next. Newest-first also gives immediate feedback: you add a film, you see it jump to the top. And it matches collection, so the whole app reads as one consistent product.
**Engagement with reviewer's point:**
With this decision, I acknowledeg that the list's order is unstable — it reshuffles every time something is added, so a film's position isn't a reliable landmark. For a long watchlist, "where was that movie?" becomes a scroll-and-scan rather than "it's under R." You're betting most users interact with the recent head of the list, not hunt the tail.

## Comment 6 — Rebase
**What conflicted:**
Two things conflicted when I ran `git rebase origin/main`. First, a trivial add/add conflict in `.gitignore` — both main and my branch had independently created the file, so the duplicate lines collided. Second, and the important one, was the integer-vs-UUID film ID conflict: main had refactored `Film.id` from an integer to a UUID (`String(36)`) in "refactor: migrate film IDs from integer to UUID," but my feature/watchlist branch still modeled `WatchlistEntry.film_id` as an integer. Because main had rewritten `models.py` and my branch added a whole new `WatchlistEntry` class to it, the two changes collided in the same file.

**How I resolved it:**
For `.gitignore` I deleted the conflict markers and kept the union of both sides' entries, then `git add .gitignore` and `git rebase --continue`. For the film ID conflict, I made the watchlist code consistent with main's UUID refactor: I restored the `WatchlistEntry` model with `film_id = db.Column(db.String(36), db.ForeignKey("film.id"))` (UUID, matching `Film.id` and `CollectionEntry.film_id`), and updated the stale integer references — the service and route docstrings (`int` → UUID) and the test's fake film id (`999999` → a UUID string). I captured these code changes in a dedicated commit, `fix: update film IDs to UUID format after main refactor`, so the UUID fix is easy to find in the history. I resolved the whole thing with rebase (not merge) so the branch history stays linear — no "Merge branch" commits.

**How I verified no conflict remains:**
I confirmed `git rebase` reported "Successfully rebased and updated refs/heads/feature/watchlist" with no remaining conflict markers. I checked history is linear: `git log --oneline --merges origin/main..HEAD` returns nothing (no merge commits), and `git log --graph origin/main..HEAD` is a straight line. I confirmed the UUID fix took: `WatchlistEntry.film_id` reports type `VARCHAR(36)`, `from models import WatchlistEntry` imports cleanly, the full test suite passes (5 passed) against the `.venv`, and an end-to-end `add_to_watchlist()` call with a real UUID film id creates an entry with a valid 36-char UUID `film_id`.

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->