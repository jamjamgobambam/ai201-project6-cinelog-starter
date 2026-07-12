You'll fill it in as you work through each comment. This file is your written record of the code review — it documents what you changed, why, and your reasoning for the two design decisions.
---

# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename
**What I did:**
I went to global search and replaced all save_to_watchlist to add_to_watchlist. There were three total separate instances.
**How I verified:**
Did global search again.

## Comment 2 — Deduplication
**What I did:**
Looked over at collection_service.py and copy-pasted imports, as well as the specific function "add_to_collection" and renamed it to "add_to_watchlist". Then, I changed all words collection-> watchlist, which rewired it successfully.
**How I verified:**
Asked AI if there were any inconsistencies and empty routings.

## Comment 3 — Missing test
**What I did:**
Looked over at test_collection.py and copy-pasted imports, fixtures, as well as the specific function "test_add_to_watchlist_collection_film_raises" and renamed it to "test_add_to_watchlist_nonexistent_film_raises". Then, I changed all words collection-> watchlist, which rewired it successfully.
**How I verified:**
I verified by running "pytest tests/ -v" and it returned "5 passed in 0.21s" in green.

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