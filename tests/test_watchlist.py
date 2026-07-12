"""
tests/test_watchlist.py — CineLog

Tests for the watchlist service. Follows the fixture and assertion patterns
established in tests/test_collection.py.
"""

import pytest
from app import create_app, db
from models import User, Film, WatchlistEntry
from services.watchlist_service import (
    add_to_watchlist,
    remove_from_watchlist,
    get_watchlist,
    AlreadyInWatchlistError,
    NotInWatchlistError,
)
from services.collection_service import FilmNotFoundError


@pytest.fixture
def app():
    """Create an isolated test app with an in-memory database."""
    app = create_app(config={
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def sample_user(app):
    """A user to use in tests."""
    with app.app_context():
        user = User(username="testuser", email="test@example.com")
        db.session.add(user)
        db.session.commit()
        return user.id


@pytest.fixture
def second_user(app):
    """A second, unrelated user — used to prove watchlists don't bleed together."""
    with app.app_context():
        user = User(username="otheruser", email="other@example.com")
        db.session.add(user)
        db.session.commit()
        return user.id


@pytest.fixture
def sample_film(app):
    """A film to use in tests."""
    with app.app_context():
        film = Film(title="Paddington 2", year=2017, genre="Comedy")
        db.session.add(film)
        db.session.commit()
        return film.id


# ── Nonexistent film ─────────────────────────────────────────────────────────

def test_add_to_watchlist_nonexistent_film_raises(app, sample_user):
    """
    Adding a film_id that doesn't exist in the database should raise
    FilmNotFoundError, not a database integrity error.
    """
    with app.app_context():
        fake_film_id = "00000000-0000-0000-0000-000000000000"

        with pytest.raises(FilmNotFoundError):
            add_to_watchlist(user_id=sample_user, film_id=fake_film_id)


# ── Remove ───────────────────────────────────────────────────────────────────

def test_remove_from_watchlist_deletes_entry(app, sample_user, sample_film):
    """
    Removing a film that is on the watchlist should delete the entry
    and return True.
    """
    with app.app_context():
        add_to_watchlist(user_id=sample_user, film_id=sample_film)

        result = remove_from_watchlist(user_id=sample_user, film_id=sample_film)

        assert result is True

        # Verify it is gone from the database
        in_db = WatchlistEntry.query.filter_by(
            user_id=sample_user, film_id=sample_film
        ).first()
        assert in_db is None


def test_remove_from_watchlist_not_on_watchlist_raises(app, sample_user, sample_film):
    """
    Removing a film that isn't on the user's watchlist should raise
    NotInWatchlistError, mirroring remove_from_collection's behavior.
    """
    with app.app_context():
        with pytest.raises(NotInWatchlistError):
            remove_from_watchlist(user_id=sample_user, film_id=sample_film)


# ── Visibility toggle ────────────────────────────────────────────────────────

def test_add_to_watchlist_defaults_to_public(app, sample_user, sample_film):
    """
    Callers who don't pass `public` should get a public entry — the documented
    default (see Comment 4).
    """
    with app.app_context():
        entry = add_to_watchlist(user_id=sample_user, film_id=sample_film)

        assert entry.public is True


def test_add_to_watchlist_respects_explicit_public_false(app, sample_user, sample_film):
    """
    Passing public=False should store a private entry, so callers can opt out
    of the public default rather than being stuck with it.
    """
    with app.app_context():
        entry = add_to_watchlist(
            user_id=sample_user, film_id=sample_film, public=False
        )

        assert entry.public is False

        # Verify the value actually persisted, not just set on the instance
        in_db = WatchlistEntry.query.filter_by(
            user_id=sample_user, film_id=sample_film
        ).first()
        assert in_db.public is False


# ── Deduplication is per-user, not global (my chosen extra edge case) ─────────

def test_deduplication_is_scoped_per_user(app, sample_user, second_user, sample_film):
    """
    Two different users must both be able to watchlist the SAME film.

    The dedup check filters on (user_id, film_id). If it ever regressed to
    filtering on film_id alone, the first user to add a popular film would
    block everyone else from adding it — a silent, cross-user bug. This test
    pins the scope of the check.
    """
    with app.app_context():
        entry_one = add_to_watchlist(user_id=sample_user, film_id=sample_film)
        entry_two = add_to_watchlist(user_id=second_user, film_id=sample_film)

        assert entry_one.user_id == sample_user
        assert entry_two.user_id == second_user

        # Both entries exist for the same film
        total = WatchlistEntry.query.filter_by(film_id=sample_film).count()
        assert total == 2

        # And the duplicate guard still fires within a single user
        with pytest.raises(AlreadyInWatchlistError):
            add_to_watchlist(user_id=sample_user, film_id=sample_film)

        # Each user still sees exactly one copy on their own list
        assert len(get_watchlist(sample_user)) == 1
        assert len(get_watchlist(second_user)) == 1
