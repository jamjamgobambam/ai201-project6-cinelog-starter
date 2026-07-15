

# PR Response Doc — CineLog Watchlist Feature

## AI Usage
Utilized Co-pilot to help write functions within test_watchlist, watchlist_service, and models.py. Utilized Gemini to help format git commit messages and formality / format, and investigate errors (Debugging)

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
**My position:** The default should be public = False.
**Reasoning:** Privacy is an important concern for users. The primary function of the app here isn't to be like a social media service but to act as an application to track a user's personal movie progress and interest. Defaulting to public = true allows this information to potentially serve as OSINT on our users, giving users the option to enable publicity on their profiles is enough. 
**Tradeoff acknowledged:** We are losing whatever potential "social discovery" or "social interaction" may be gained through having public profiles set as the default. 

## Comment 5 — Sort order
**My position:** I agree that the suggestion for date added makes more sense. 
**Reasoning:** This is also the current implementation for collections. Users want to see what they added to their watchlist recently. 
**Engagement with reviewer's point:** its correct that for a dynamic watchlist, current alphabetical sorting forces the user to scan the whole list to find recent additions. i implemented chronological sorting descending to prioritize newer items. 

## Comment 6 — Rebase
**What conflicted:** One function in the watchlist service was outdated using integer instead of UUID.
**How I resolved it:** It basically auto resolved, the changes weren't impacting mine so I just updated my code to match the new changes. 
**How I verified no conflict remains:** Ran test afterwards and confirmed everything ran smoothly. 

## PR Description
Feature Overview
This PR implements the watchlist feature, allowing users to save films for later viewing. It includes full CRUD functionality for watchlist entries, including deduplication logic and chronological sorting.

Design Decisions

    Sorting: Watchlist entries are sorted by date_added in descending order to ensure the most recently added films appear at the top.

    Deduplication: A constraint is enforced to prevent users from adding the same film to their watchlist multiple times, ensuring data integrity.

    Visibility: Watchlist entries default to public status, aligning with the project's social features.

Testing Steps

    Run the test suite: pytest tests/ -v.

    Verify that test_get_watchlist_returns_newest_first confirms chronological ordering.

    Confirm that attempting to add a duplicate entry to the watchlist raises the appropriate exception or is handled gracefully.