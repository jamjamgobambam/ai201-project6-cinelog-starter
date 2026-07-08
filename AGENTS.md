# Repository Guidelines

## Project Structure & Module Organization
- `app.py`: Flask app factory and blueprint registration.
- `models.py`: SQLAlchemy models (e.g., `Film`, `User`, `CollectionEntry`).
- `routes/`: HTTP endpoints (e.g., `routes/films.py`, `routes/collection.py`, `routes/watchlist/watchlist.py`).
- `services/`: business logic used by routes (e.g., `services/collection_service.py`, `services/watchlist_service.py`).
- `tests/`: pytest tests (e.g., `tests/test_collection.py`).
- `requirements.txt`: Python dependencies.

## Build, Test, and Development Commands
Create a virtualenv, then:
- Install deps: `pip install -r requirements.txt`
- Run locally: `python app.py` (serves `http://localhost:5000`, uses `sqlite:///cinelog.db` by default)
- Run tests: `pytest tests/`

Configuration is via env vars:
- `DATABASE_URL` (defaults to `sqlite:///cinelog.db`)
- `SECRET_KEY` (defaults to `dev-secret-key` for local dev)

## Coding Style & Naming Conventions
- Python formatting: follow PEP 8 with **4-space indentation**.
- Prefer clear, explicit names; keep route handlers thin and move logic into `services/`.
- Service function naming uses `verb_to_noun` (see `CONTRIBUTING.md`):
  - ✅ `add_to_collection()`, `remove_from_collection()`, `get_collection()`

## Testing Guidelines
- Framework: `pytest`.
- Follow existing patterns in `tests/test_collection.py`:
  - Use fixtures to create an in-memory DB (`sqlite:///:memory:`).
  - When adding a new service function, include:
    1) happy path, 2) duplicate/conflict handling, 3) nonexistent ID.
- Test naming: `test_<behavior>_<expected_result>` (e.g., `test_add_to_collection_duplicate_raises`).

## Commit & Pull Request Guidelines
- Commits must follow **Conventional Commits** (required): `feat: ...`, `fix: ...`, `test: ...`, `docs: ...`, `refactor: ...`, `chore: ...`.
- Keep **one logical change per commit**; avoid merge commits (rebase instead).
- PRs should include: what changed (2–3 sentences), key design decisions, and manual test steps.
