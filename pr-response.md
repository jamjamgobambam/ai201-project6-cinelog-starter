# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:**
I used ctrl+shift+f to find all occurances of `save_to_watchlist` then went to where it was defined and selected it then pressed f2 to refactor its name across all calls within the project. 

**How I verified:**
Did a ctrl+shif+f to search for any instances of `save_to_watchlist` none was found, repeated for `add_to_watchlist` and found that refactor was successful. 


## Comment 2 — Deduplication
**What I did:**
Looked at the implementation of `add_to_collection` in the `collection_service` then added a similar Exception class `AlreadyInWatchListError` to the watchlist service and raised it whenever an entry was found before atterming to add it in the `add_to_watchlist`. Also added additional exception handling in the routes/watchlist POST route to make sure that the dedup 409 and film not exist 404 codes are correctly returned from API

**How I verified:**
Used `curl` command to add the same `POST /watchlist/<user_id>/add` with `Body: { "film_id": <int> }` twice and verified that the second time, 

![alt text](image.png)

## Comment 3 — Missing test
**What I did:**
**How I verified:**

## Comment 4 — Default visibility
**My position:**
**Reasoning:**
**Tradeoff acknowledged:**

## Comment 5 — Sort order
**My position:**
**Reasoning:**
**Engagement with reviewer's point:**

## Comment 6 — Rebase
**What conflicted:**
**How I resolved it:**
**How I verified no conflict remains:**

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->