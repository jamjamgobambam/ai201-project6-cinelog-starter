\# PR Response Doc — CineLog Watchlist Feature



\## AI Usage

<!-- Fill in at the end — how you used AI tools during this project -->



## Comment 1 — Rename
**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` (function definition and docstring), and updated the one call site in `routes/watchlist/watchlist.py` (both the import statement and the function call in `add_film()`), following the project's `verb_to_noun` naming convention already used by `add_to_collection()`.

**How I verified:** Ran `git grep -n "save_to_watchlist"` before making changes to find every reference (3 matches: definition + import + call site, both in `watchlist_service.py` and `watchlist.py`). After editing, reran the same grep and got zero matches, confirming no call sites were missed. Also ran `pytest tests/ -v` to confirm the existing test suite (4 tests in `test_collection.py`) still passed after the change.



\## Comment 2 — Deduplication

\*\*What I did:\*\*

\*\*How I verified:\*\*



\## Comment 3 — Missing test

\*\*What I did:\*\*

\*\*How I verified:\*\*



\## Comment 4 — Default visibility

\*\*My position:\*\*

\*\*Reasoning:\*\*

\*\*Tradeoff acknowledged:\*\*



\## Comment 5 — Sort order

\*\*My position:\*\*

\*\*Reasoning:\*\*

\*\*Engagement with reviewer's point:\*\*



\## Comment 6 — Rebase

\*\*What conflicted:\*\*

\*\*How I resolved it:\*\*

\*\*How I verified no conflict remains:\*\*



\## PR Description

<!-- Written at the end — feature overview, design decisions, manual testing steps -->

