# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->
- I asked the AI to argue with my position that the default should be set to Public visibility, and I actually changed my mind. It was on my radar that having a public visibility could be bad, but the AI brought up that privacy regulations are leading a push towards a default private setting anyways and I thought that it was a good idea to make things private in the end.  

## Comment 1 — Rename
**What I did:** I used the refactor functionality in VScode to find all references and rename.
**How I verified:** Ran `grep -rn "save_to_watchlist"` across the repo after the rename to confirm no references were left. Also ran `pytest tests/ -v` to make sure nothing broke after the rename.

## Comment 2 — Deduplication
**What I did:** I mirrored the dedup logic in collection_service.py to check if the users list already contained the film they were trying to add to their watchlist.
**How I verified:** I wrote a test to that tries to add a film already in the watchlist to the watchlist again and that triggers the exception.

## Comment 3 — Missing test
**What I did:** Read test_add_to_collection_nonexistent_film_raises and associated fixtures. Gave AI the function and asked it to mirror a test for watchlist_service.py. Read to make sure it was accurate and used same format.
**How I verified:** Ran the tests and they passed as I expected. 

## Comment 4 — Default visibility
**My position:** I think that the default visibility for watchlists should be public=False.
**Reasoning:** I think that having the default as private is better because if users have controversial watchlists their data will be leaked. There may be social repercussions to this. And they won't realize until after the info is out.
**Tradeoff acknowledged:** Users may think that their friends can see their watchlists but they will actually have to flip over to Public. This might also be a slight impediment to socialization on the app.

## Comment 5 — Sort order
**My position:** I agree that films should be sorted by dates added.
**Reasoning:** Users often want to revisit what they have seen recently and maybe think a bit more about those films or refer them to people. They are probably not that interested in their longterm history alphabetically. 
**Engagement with reviewer's point:** I agree with that users want to see their films by date added (most recent).

## Comment 6 — Rebase
**What conflicted:** In models.py, WatchlistEntry.film_id was an int but main had changed Film.id to a UUID string, so my branch's model was using the previous schema, not the new one. 
**How I resolved it:** I changed film_id for WatchListEntry to a UUID string in models.py.
**How I verified no conflict remains:** I made sure there were no conflict markers still in models.py. And I ran git rebase --continue to finish the rebase, and re-ran all the tests passed including (my personal check of) the dedup and nonexistent-film tests.

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->
## Feature overview 
The PR adds watchlist functionality: now watchlist is sorted by most recently added first, there is a check to prevent adding a film that doesn't exist to a watchlist.

## Design Decisions:
- **Default visibility:** I argued for the default watchlist visibility to be private because we don't want to leak our user info which could include controversial films or something that is considered untasteful to some parties. 
- **Sort order:** Added sort watchlist by date added with the most recent first. I decided that I agreed that watchlist should be sorted by date added because people usually want to revisit what they have watched recently. 

### Manual testing

**How to manually test:**
1. Start the app with `python app.py`.
2. Add a film to a watchlist: curl -X POST http://127.0.0.1:5000/watchlist/<user_id>/add -H "Content-Type: application/json" -d '{"film_id": "<uuid>"}'. This came back `201 Created` with the new watchlist entry was in the response body.
3. I ran the same request again with the same film_id. Instead of a another entry, I got a 409 with {"error": "Film '<uuid> is already in this user's watchlist"} which means the dedup check is working.
4. Get the watchlist: `curl http://127.0.0.1:5000/watchlist/<user_id>`. This first threw a 500 because WatchlistEntry was missing a film relationship that get_watchlist() needs. I added the relationship to models.py, and after that it returned 200 with the films listed most recently added first, so the sort is correct. 
5. Try adding a film_id that doesn't exist. This returned 404 Not Found.

### Git commits
![Git commits](git-commits.png)