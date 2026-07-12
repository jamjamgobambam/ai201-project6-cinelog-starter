# PR (Pull Request) Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how you used AI tools during this project -->
I had mostly used AI to Clarify my Understanding, Exlain Concepts and Topics I do not Understand and implement the Codes on OParts it told me to use AI to do so.

## Comment 1 — Rename
<!--
[services/watchlist_service.py]
"""
from services.collection_service import FilmNotFoundError


def save_to_watchlist(user_id, film_id):
"""

"save_to_watchlist() should follow the project's naming convention. Compare with add_to_collection() — the pattern here is verb_to_noun. Please rename to add_to_watchlist() and update all call sites."
-->
**What I did:**
I renamed [save_to_watchlist()] to [add_to_watchlist()] in [services/watchlist_service.py] by first copying [add_to_watchlist()] and put it in the Find Tool and look through the the Files and Folders then rename them to [save_to_watchlist()]. Then Update all the Call Sites.
**How I verified:**
I first did the same thing, copying [save_to_watchlist()] then looking through the Files to see if there are I missed. Then asked Claude to check if there are others I missed.

## Comment 2 — Deduplication
<!--
[services/watchlist_service.py]
"""
    if film is None:
        raise FilmNotFoundError(f"No film found with id '{film_id}'")

    entry = WatchlistEntry(user_id=user_id, film_id=film_id)
"""

"What happens if a user calls this with a film that's already on their watchlist? The current implementation would add a duplicate entry. Please handle this case."
-->
**What I did:**
I first asked Claude to check my understanding of the Deduplication Logic of [add_to_collection()] Function. Then wrote my Deduplication Logic in [watchlist_service.py].
**How I verified:**
I verified that my Deduplication Logic is Correct by asking Claude if my Logic is Correct or if there are some Correction needed. There was actually, a Minor Spelling Mistake.

## Comment 3 — Missing test
<!--
"Please add a test for the case where film_id doesn't exist in the database. Look at the existing tests in test_collection.py — the pattern is there."
-->
**What I did:**
I first created the New File [test_watchlist.py] then find the function told to find in [test_collection.py]. I then asked Claude to Write the Equivalent Test for [add_to_watchlist()] with the same Fixture and Assertion Structure as it did in [test_collection.py].
**How I verified:**
I first compare the Two Functions Side by SIde to see if they are Equivalent/Similar. Then run the Command "pytest tests/test_watchlist.py -v" to ensure that the Test Passes.

## Comment 4 — Default visibility
<!--
"I notice watchlists default to public=True. We don't have a documented decision on default visibility for user lists. Before I can approve this, I need you to add a note to your PR description explaining your reasoning. I want to make sure we're being intentional here, not just inheriting a default."
-->
**My position:**
WatchlistEntry should default to [public=True].

**Reasoning:**
The Project, CineLog, is a Community Film Tracking Application. A Public Default shows the Community of discovering and sharing between Users. The type of User Behavior I'm optimizing for is the Discovery and the Sharing of the Films because it is the type of Behavior that makes a Community to be a Community.

**Tradeoff acknowledged:**
The Tradeoff of the WatchlistEntry default being set to [public=True] is the user's Privacy and Consent. For some Users, they prefer to keep their Watchlist as something Private. Something that is only for their Eyes to see for how it can reveal something about themselves that they feel uncomfortable sharing out and such. A Public Watchlist would force the Users into sharing their Watchlist with other Users they may or may not be familair with. To counter this, it would be a good idea to set up a feature that allows the User to toggle On or Off regarding their WatchlistEntry. Sort of like Instagram having a Private or Public Account and such.

## Comment 5 — Sort order
<!--
[services/watchlist_service.py]
"""
        WatchlistEntry.query
        .filter_by(user_id=user_id)
        .join(Film)
        .order_by(Film.title.asc())
"""

"I'd prefer watchlists to default to "date added" order rather than alphabetical. Most users want to see what they added recently. I'm open to discussion if you see it differently — but let's make a decision and document it."
-->
**My position:**
I agree with the Maintainer. Watchlists should default to "date added" (newest first).

**Reasoning:**
Watchlists are frequently used to Track Upcoming Viewing Plans, it films a User plan to watch. Ordering it by Date Added also allows the Recent Addition to be the Relevant Ordering Signal. Alphabetical Ordering just sorts by Film Titles, an Attribute that has nothing to do with how the User sees the Watchlists.

**Engagement with reviewer's point:**
I agree with the Maintainer's Review and Reasoning, especially with how most Users actually wanted to see what they Added recently. But, there are also some parts where I would suggest an Extension. The Extension being adding a Preference of the Films or the Priority of the Films the User wants to Watch like "Next Watch", "Interesting", "Upcoming" and such. Users like myself, often save or put many Films into my Watchlists that sometimes, I forgot the other Films I had saved up back then. So, adding a Priority to the Films would help so that old Films aren't Lost in the Watchlist.

## Comment 6 — Rebase
<!--
"A refactor merged to main that changed film IDs from integers to UUIDs. Your watchlist code still references integer IDs. Please rebase on main and update accordingly."
-->
**What conflicted:**
There were Two Conflicts that came up during the Rebase. First, it was with "git rebase origin/main", causing an Error due to [.gitignore] Content. The other was how the Project had been Refactored to used UUIDs instead of Integer Film Ids, so my Watchlsit Code was no Longer Consistent with the Updated [main] Branch.

**How I resolved it:**
First, I resolved the [.gitignore] Conflict by Combining the Ignore Rules from Both Versions and Continuing the Rebase. Second, I then Updated the Watchlist Feature to be able to use UUIDs thoughout by Restoring [WatchlistEntry] Model, Updating the [film_id] Type and the Documenation, Revising the ROute Documentation and the Test Data, and finnaly Restoring the Relationship between the [Film] and [WatchlistEntry].

**How I verified no conflict remains:**
I Checked that the all of the Watchlist Code now uses UUIDs. I also Confirmed the App imports Correctly without Errors and Ran the Full Test Successuflly. I also Verifed that the Branch has no Merrge Commits after the Rebase and such.

## PR Description
<!-- Written at the end — feature overview, design decisions, manual testing steps -->

### Feature Overview
This PR Adds a Watchlist Feature to CineLog, that allows the User to save the Fulms they want to Watch Separetly from their Watched Collection. It has [WatchlistEntry], Service Functions Functions to Add and Retrieve Watchlist Entries with Duplicate and Missing-Film Validation, and Rest Endpoints for Adding and Viewing a User's Watchlist.

### Design Decisions
The Wacthlist Defaults to [public] to support CineLog's Community Focused Experience, while also allowing Users to change their Preferences later. It is sorted by "Date Added" meaning Newest First to match the Maintainer's Preference and making Recetly Added Films Easier to Find.
