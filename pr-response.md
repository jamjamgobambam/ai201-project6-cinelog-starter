# PR Response Doc — CineLog Watchlist Feature

## AI Usage

I used Codex to orient myself in the repository by comparing the collection and
watchlist services, identify all references to `save_to_watchlist`, run the test
suite, and check the final commit messages. I also used it as a devil's advocate
for the visibility and ordering decisions. That review highlighted the privacy
cost of a public default and the discoverability cost of newest-first ordering;
both tradeoffs are addressed below rather than treated as universal defaults.

## Comment 1 — Rename

**What I did:** Renamed `save_to_watchlist()` to `add_to_watchlist()` in
`services/watchlist_service.py` and updated the import and call in
`routes/watchlist/watchlist.py`. This matches the existing
`add_to_collection()` verb-to-noun convention.

**How I verified:** I searched the entire repository for both names. The old
name has no remaining references, and the route imports and calls the new name.

## Comment 2 — Deduplication

**What I did:** Added an `AlreadyInWatchlistError` and a `(user_id, film_id)`
lookup before insertion, following `add_to_collection()`. I also added a database
unique constraint for protection against duplicate writes that bypass the service.

**How I verified:** `test_add_to_watchlist_duplicate_raises` adds the same film
twice, asserts the domain error, and confirms that only one row exists.

## Comment 3 — Missing test

**What I did:** Created `tests/test_watchlist.py` and modeled the requested
nonexistent-film test on `test_add_to_collection_nonexistent_film_raises`.

**How I verified:** The test passes a valid UUID that is absent from the database
and confirms that `FilmNotFoundError` is raised. The complete suite passes.

## Comment 4 — Default visibility

**My position:** Keep `public=True` as the current default for this contribution.

**Reasoning:** CineLog is a community film-tracking app, and a visible watchlist
supports its social discovery use case without requiring an extra choice during
the common add-film action. Keeping the existing default also avoids silently
changing the behavior of callers that already omit `public`.

**Tradeoff acknowledged:** Public-by-default is not the privacy-maximizing choice.
A private default would better protect users who do not realize their watchlist is
visible. Before a production launch, the product should make visibility explicit
in the interface and account settings. In this narrowly reviewed service change,
I prefer backward-compatible behavior, but I would revisit the default with product
and privacy stakeholders rather than treating it as only an implementation detail.

## Comment 5 — Sort order

**My position:** I changed the watchlist to newest-added first.

**Reasoning:** A watchlist is usually updated incrementally, so recently expressed
intent is more useful than title order when a user returns to decide what to watch.
Newest-first also matches `get_collection()`, giving CineLog one predictable ordering
rule across the two film lists.

**Engagement with reviewer's point:** The maintainer is right that date-added order
preserves user activity context that alphabetical ordering discards. Alphabetical
order remains better for locating a known title in a long list, but that need is
better handled by search or an explicit sort control. Until CineLog has those
controls, consistency and recency provide the stronger default.

## Comment 6 — Rebase

**What conflicted:** Rebasing onto `origin/main` brought in the integer-to-UUID
film ID migration. Both branches had also added `.gitignore` rules. Main's model
rewrite no longer contained the watchlist model relationships, so they had to be
restored while applying the feature.

**How I resolved it:** I kept the combined ignore rules, restored
`WatchlistEntry` with a string UUID `film_id`, updated the service and route
documentation to describe UUIDs, and restored the user/film relationships.

**How I verified no conflict remains:** `git status` reports no unmerged paths,
the branch is based on `origin/main`, the history contains no merge commits, and
all seven tests pass.

## PR Description

### Feature overview

This PR adds CineLog watchlists: callers can add an existing film to a user's
watchlist and retrieve that user's saved films. Duplicate additions raise a clear
domain error, nonexistent films are rejected, and watchlist data uses the UUID film
IDs now used by `main`.

### Design decisions

- Visibility remains public by default to preserve the community-discovery behavior
  and compatibility with current callers; the privacy tradeoff is documented above.
- Watchlists are returned newest-added first, matching collections and prioritizing
  a user's most recent intent.

### Manual testing

1. Install dependencies with `python -m pip install -r requirements.txt`.
2. Start the API with `python app.py`.
3. Create or identify a user UUID and film UUID in the database.
4. Send `POST /watchlist/<user_uuid>/add` with JSON
   `{ "film_id": "<film_uuid>" }`; expect HTTP 201 and a watchlist entry.
5. Repeat the same request; expect duplicate protection rather than a second row.
6. Send `GET /watchlist/<user_uuid>`; expect films ordered newest-added first.
7. Run `python -m pytest tests/ -v`; all tests should pass.

## Commit History Screenshot

![Conventional, merge-free feature branch history](docs/git-log.png)
