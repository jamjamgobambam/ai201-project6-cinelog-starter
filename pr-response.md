# PR Response Doc — CineLog Watchlist Feature

## AI Usage
1. I asked AI: Can you explain the project structure's flow? Looking at app.py, I don't see it calling watchlist_service.py or collection_service.py. How does the app start?

This is the response I got back from Claude:

Great question — and the answer is that app.py never calls the services directly, and it's not supposed to. This is a classic layered Flask architecture where each layer only talks to the one directly below it. Here's the shape:

The layers

app.py                    ← application factory: wires everything together
  │  registers blueprints
  ▼
routes/*.py               ← HTTP layer: URLs, request parsing, status codes
  │  calls service functions
  ▼
services/*_service.py     ← business logic: rules, validation, dedup
  │  queries/commits via
  ▼
models.py + db            ← data layer: SQLAlchemy models & the database
The services are called by the routes, not by app.py. That's the link you were missing.

How the app actually starts
Entry point — app.py:37–39. Running python app.py hits the if __name__ == "__main__": block, which calls create_app() and then app.run(debug=True). (In tests, create_app(config=...) is called instead — same factory, different config.)

The factory builds the app — create_app():

Creates the Flask app and sets config (DB URL, secret key) — lines 11–19
db.init_app(app) binds the shared SQLAlchemy instance (defined at app.py:7) to this app — line 21
Imports and registers the three blueprints — lines 23–29. This is where the route modules get connected, each under a URL prefix:
films_bp → /films
collection_bp → /collection
watchlist_bp → /watchlist
db.create_all() creates any missing tables — line 32
Blueprints pull in the services — when app.py imports a route module, that module imports its service at the top. For example routes/collection.py:8–14 imports add_to_collection, remove_from_collection, etc. So the service does get loaded — transitively, through the route module, not through app.py.

2. I also encountered errors when running Flask. 

![alt text](<instance/images/flask error.png>)

It helped me to resolve the errors so I could test the endpoints. 

3. When I moved to correct the test file, I received this error. 

![alt text](<instance/images/testing errros.png>)

Somehow the changes I had made to change add_to_watchlist() had been reverted to save_to_watchlist(). Claude helped me identify the error and fix them.  

## Comment 1 — Rename

**What I did:**

As suggested by the PR reviewer, I changed the name of save_to_watchlist() to add_to_watchlist(). I also changed the references to this function throughout the repository, so that I could test the endpoints.

**How I verified:**

I submitted a post request with a film id in body and user id in url to add a film_id to user's watchlist.

![alt text](instance/images/add_to_watchlist.png)

I then verified that it was in user's watchlist:

![alt text](<instance/images/users watchlist.png>)


## Comment 2 — Deduplication
**What I did:**

I added in an AlreadyInWatchlistError in watchlist_service.py, imported it in to watchlist.py, and added a try except block to catch FilmNotFoundError and AlreadyInWatchlistError in same file. 

**How I verified:**

I sent a post request to endpoint to add to user's watchlist, then sent again and received this error message back. 

![alt text](<instance/images/already in watchlist.png>)

## Comment 3 — Missing test
**What I did:**

Added condition to existing text that if FilmNotFoundError was raised, the film was not persisted to database. 

**How I verified:**

I ran tests and verified that they are all passing. 
![alt text](<instance/images/tests passed.png>)


## Comment 4 — Default visibility
**My position:**

Watchlist entries should default to `public=False` (private). I changed the model default from `True` to `False`.

**Reasoning:**

The cost of the two possible wrong defaults is asymmetric. A wrongly-public list leaks personal data irreversibly — once a list has been seen, indexed, or cached, flipping it to private later doesn't un-expose it. A wrongly-private list only costs the user one click to share, and is fully reversible. When one failure mode leaks data permanently and the other just adds a click, the safe default is private.

Watchlist data is also *intent* data (what someone *wants* to watch, not just what they watched), which can reveal sensitive things about a person. And privacy-by-default is the regulatory/industry norm — GDPR Art. 25 ("data protection by default") treats sharing personal data as something users should opt *into*, not out of. `public=True` read as an inherited default rather than an intentional choice, which is exactly what the reviewer flagged.

**Tradeoff acknowledged:**

If CineLog is meant to be a social/discovery-first product, private-by-default adds friction to the core sharing loop and dampens network effects. I accept this because sharing can always be enabled later via an explicit opt-in (a "Make public" action or an onboarding prompt), whereas trust lost from exposing users' data by default cannot be recovered. Separately worth revisiting later: `public` is a per-entry flag, so visibility currently lives on each film rather than on the list/user as a whole.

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