# PR Response Doc — CineLog Watchlist Feature

## AI Usage

<!-- Fill in at the end — how you used AI tools during this project -->

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in `services/watchlist_service.py` and updated the one call site in `routes/watchlist/watchlist.py` (both the `from services.watchlist_service import ...` line and the call inside the `add_film` handler). This aligns the watchlist service with the project's `verb_to_noun` naming convention and mirrors the existing `add_to_collection()` in the collection service, so the two "add an item for this user" operations now read consistently.

**How I verified:** Ran a project-wide search (`grep -rn "save_to_watchlist"`, excluding `.venv`) and confirmed zero remaining references to the old name; the only occurrences are now the definition and the two call sites under the new name `add_to_watchlist`. Also imported both `routes.watchlist.watchlist` and `services.watchlist_service` in the interpreter to confirm the rename didn't break the import chain (no `ImportError`).

## Comment 2 — Deduplication

**What I did:** Added deduplication to `add_to_watchlist()` following the exact pattern used by `add_to_collection()` in `services/collection_service.py`. Concretely: (1) introduced an `AlreadyInWatchlistError` exception mirroring `AlreadyInCollectionError`; (2) before inserting, the service now checks for an existing `WatchlistEntry` with the same `(user_id, film_id)` and raises `AlreadyInWatchlistError` instead of silently creating a second row; (3) updated the `add_film` handler in `routes/watchlist/watchlist.py` to catch that error and return **409 Conflict**, matching how the collection route responds. While wiring the handler I also caught the already-imported `FilmNotFoundError` and returned **404** — the handler previously imported it but never caught it, so an invalid `film_id` would have surfaced as a 500. The endpoint's error contract now matches the collection endpoint's.

Note: unlike `CollectionEntry`, the `WatchlistEntry` model has no DB-level `UniqueConstraint`. I deliberately kept the fix at the service layer to mirror `add_to_collection` (which also relies on the service-level check) and to avoid touching `models.py`, which is the file affected by the incoming UUID rebase (Comment 6). Adding a DB constraint would be a reasonable follow-up but is out of scope for a behavior-matching dedup fix.

**How I verified:** Drove the endpoint end-to-end with the Flask test client against an in-memory DB: seeded a user and a film, then POSTed to `/watchlist/<user_id>/add` three times — first add returned **201**, an identical second add returned **409** with the "already on this user's watchlist" message, and a POST with a nonexistent `film_id` returned **404**. This confirms both the dedup guard and the corrected error responses.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py` and added `test_add_to_watchlist_nonexistent_film_raises`, the watchlist equivalent of `test_add_to_collection_nonexistent_film_raises` in `tests/test_collection.py`. It reuses the same fixture structure — an `app` fixture backed by an in-memory SQLite DB and a `sample_user` fixture — and the same assertion structure: call `add_to_watchlist` with a `film_id` that isn't in the DB and assert it raises `FilmNotFoundError` (rather than surfacing a raw database error). I used the same fake UUID sentinel (`00000000-0000-0000-0000-000000000000`) the collection test uses, so the test already matches the post-rebase UUID world (Comment 6).

**How I verified:** Ran `pytest tests/test_watchlist.py -v` — the new test passes. Also ran the full suite (`pytest tests/`) to confirm nothing else regressed: 5 passed.

## Comment 4 — Default visibility

**My position:** Keep `public=True` as the default for `WatchlistEntry`, but make it a *documented, intentional* default rather than an inherited one. The default stays, but the reasoning below is now the record of why.

**Reasoning:** CineLog is, by its own README, "a community film tracking app." The product's core value is social: seeing what other people are watching and want to watch, discovering films through other users, and the network effects that come from a large pool of visible activity. A watchlist is the most natural surface for that discovery — it's a forward-looking signal ("here's what I'm excited to see") that is genuinely useful to others, arguably more so than a backward-looking collection. If watchlists defaulted to private, the community/discovery features would start life empty: almost no one flips a default, so a private default effectively means "discovery is off unless users go out of their way to turn it on." That guts the feature we're actually building. So the behavior I'm optimizing for is **frictionless community discovery** — a new user's watchlist contributes to the shared experience immediately, without requiring them to find and toggle a setting first.

**Tradeoff acknowledged:** The real cost of a public default is that a "want to watch" list is *intent* data, and some users won't expect their intent to be visible — the classic principle-of-least-astonishment concern. A wrong-public default is also asymmetric: it discloses data that's awkward to un-disclose, whereas a wrong-private default only costs a little discovery reach. I'm accepting that tradeoff deliberately, on the condition that it's mitigated rather than ignored: (1) the field is per-entry, so a user can mark any individual film private; (2) the default must be surfaced honestly at the moment of first use (onboarding copy / an inline note on the add screen), so "public" is a disclosed choice, not a surprise; and (3) I'd support adding a one-time account-level "make my watchlist private by default" preference as a fast follow. If we later find that users are consistently surprised by visibility — or if we add features (e.g., private notes) that raise the stakes of disclosure — I'd revisit and flip the default to private. For now, given the community-first product goal and the mitigations above, an intentional public default is the right call.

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
