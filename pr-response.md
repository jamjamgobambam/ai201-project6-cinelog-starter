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
I think it should be kept to public.
**Reasoning:**
This is a social platform at the end of the day. We want users to exchange film watchlists, recommendations, and histories with each other. To encourage this, it should be defaulted to Public unless the user decides to change it by themselves (which there will be an option to). We expect there to be a mass-followed influencer, who will help discovery & sharing to new films, and help with visibility to lesser-known films.
**Tradeoff acknowledged:**
The tradeoff of course is the safer, privacy-friendly aspect of an app. However, by the nature of films, these are not usually required by the users to be kept private. Since this is more a social app for sharing with other users, this tradeoff of privacy is stumped by the social aspect.

## Comment 5 — Sort order
**My position:**
I changed it to sort by date added, newest first.
**Reasoning:**
That matches how most users expect to review a watchlist: the most recent additions are usually the ones they want to see first.
**Engagement with reviewer's point:**
I understand alphabetical order is better for lookup, but recency is more useful for this feature as a default. If needed, title sorting can be added later as an option.

## Comment 6 — Rebase
**What conflicted:**
.gitignore had an add/add conflict when rebasing onto origin/main.
**How I resolved it:**
I combined the ignore rules, kept the needed entries, and continued the rebase.
**How I verified no conflict remains:**
The rebase completed successfully, and `git log --oneline` showed the rebased feature branch in the expected order.

## PR Description
This PR adds the watchlist feature to CineLog, including adding films to a user's watchlist, checking for duplicates, and returning a user's watchlist in recency order. I kept the default visibility public and changed the watchlist sort order to newest first. I verified the feature by running `pytest tests/test_watchlist.py -v`, which passed.


<img src="Screenshot 2026-07-13 at 12.26.52 PM.png" width="300" alt="Screenshot of Log">
