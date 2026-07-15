

# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end -->

## Comment 1 — Rename
**What I did:** Renamed save_to_watchlist() to add_to_watchlist() and updated all occurances.
**How I verified:** IDE is VScode, so I utilized VSCodes search function on the project codebase to find all occurances of the old function and updated them.

## Comment 2 — Deduplication
**What I did:** Implemented deduplication logic to add_to_watchlist following similar logic implemented for collection_service add_to_collection.
**How I verified:** Verified it works by attempting to add same film twice and confirmed appropriate behavior

## Comment 3 — Missing test
**What I did:** Implemented a new test for the watchlist service following the structure of the implemented test_collection. Added two tests, for invalid film_ids and add_to_watchlist deduplication. 
**How I verified:** Running the individual tests to confirm they work properly and then running the whole testing suite afterwards. 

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
<!-- Written at the end -->
