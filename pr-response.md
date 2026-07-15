# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:** Renamed the function save_to_watchlist() to add_to_watchlist() and changed all function references in the codebase.
**How I verified:** I created a new test file test_watchlist_service.py and ask Claude to create the a test to verify that the name change didn't break the code. All of the tests passed.

## Comment 2 — Deduplication
**What I did:** Followed the deduplication logic that already exists in the add_to_collection function and added that same logic to add_to_watchlist.
**How I verified:** I added asked CLAUDE to add another test in test_watchlist_service.py to make sure that the deduplication logic fires when adding two of the same films and the test passed.

## Comment 3 — Missing test
**What I did:** Added a new test case for test_watchlist.py (previously test_watchlist_service.py) that follows the same assertion structure as test_collection.py for the test "test_add_to_collection_nonexistent_film_raises".
**How I verified:** Ran the pytest and the test passed.

## Comment 4 — Default visibility
**My position:** Keep the current default of public=True on WatchlistEntry.
**Reasoning:** I think for this app specifically a watchlist is meant to be discoverable to drive engagement. Defaulting to public also makes everything much easier and if they want to make their watchlist private, they can do so on their own accord. The discovery/social activity is a core part of what makes a watchlist valuable similar to what youtube has. Playlists are default to public.
**Tradeoff acknowledged:** A watchlist has intent. Someone could be added to a watchlist and unknowingly have that visible before they'd choose to share it themselves. I'm outweighing this exposure in favor of discoverability. If user feedback shows this creates real privacy concerns, I would add an explicit option to make a watchlist public or private before the watchlist is created

## Comment 5 — Sort order
**My position:** I agree to sort by date added by default.
**Reasoning:** I want to see what I added recently as opposed to what I added a year ago. Maybe I forgot to update my watchlist and It's still there. But in general If my youtube song playlist didn't sort by date added It would be a major inconvenience from my point of view. Songs that I added I would want to listen to it more than songs I added longer ago and sometime I'll be pleasantly surprised a song popped up in my shuffle play.
**Engagement with reviewer's point:** I agree that user's would want to see what they add recently. If someone added something that day and want to recall what they added, the sort could make the user scroll all the way down worst case which is a big inonvenience. I asked CLAUDE for some counterarguments and the major one is lookups. While lookups are more optimized if a watchlist is sorted alphabetically, I don't think a watchlist is that extensive that we need to optimize watchlist lookups.

## Comment 6 — Rebase
**What conflicted:** Ran git fetch origin then git rebase origin/main. .gitignore conflicted twice across two different commits because both branches had independently added/modified the file. More importantly, main had merged a refactor commit that rewrote models.py to use UUID strings for Film.id instead of integers my watchlist commits were built against the old integer-ID version of that file.
**How I resolved it:** For the .gitignore conflicts, I merged both sets of ignore rules by hand and removed the conflict markers. The UUID conflict didn't have any issues at first which was confusing but I found that git's dropped WatchlistEntry entirely in the rebase. I caught this by manually checking models.py for the class after the rebase finished. I restored WatchlistEntry, changing film_id from db.Integer to db.String(36) to match the new Film.id type. I also fixed updated tests/test_watchlist.py that used an integer placeholder (`999999`) for a nonexistent film ID, replacing it with a fake UUID string to match the convention used in test_collection.py.
**How I verified no conflict remains:** I confirmed using git status which showed a clean working tree with no rebase in progress, and git log --oneline --graph showed a single linear line of commits on top of main. I manually grepped for class definitions in models.py and confirmed WatchlistEntry was present again with the correct UUID column type. Finally, I ran the full test suite and all 8 tests passed.

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->