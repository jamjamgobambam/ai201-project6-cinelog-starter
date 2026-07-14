# PR Response Doc — CineLog Watchlist Feature

## AI Usage
<!-- Fill in at the end — how AI tools were used and what was verified manually. -->

## Comment 1 — Rename

**What I did:**  
I renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` so the function follows CineLog's existing `verb_to_noun` naming convention, consistent with functions such as `add_to_collection()`. I also updated the import and function call in `routes/watchlist/watchlist.py`.

**How I verified:**  
I used a project-wide search for `save_to_watchlist` across the `services`, `routes`, and `tests` directories. Before the change, the search identified the function definition, one route import, and one route call. After the rename, the old name returned no results, while `add_to_watchlist` appeared in all three expected locations. I then ran `pytest tests/ -v` and confirmed the existing test suite still passed.

## Comment 2 — Deduplication

**What I did:**

**How I verified:**

## Comment 3 — Missing Test

**What I did:**

**How I verified:**

## Comment 4 — Default Visibility

**My position:**

**Reasoning:**

**Tradeoff acknowledged:**

## Comment 5 — Sort Order

**My position:**

**Reasoning:**

**Engagement with the reviewer's point:**

## Comment 6 — Rebase

**What conflicted:**

**How I resolved it:**

**How I verified no conflict remains:**

## PR Description

<!-- Add the final feature overview, design decisions, and manual testing steps here. -->
