import pytest

from app import create_app, db
from models import Film, User, WatchlistEntry
from services.watchlist_service import (
    AlreadyInWatchListError,
    FilmNotFoundError,
    add_to_watchlist,
    get_watchlist,
)


@pytest.fixture
def app():
    """Create an isolated test app with an in-memory database."""
    app = create_app(
        config={
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        }
    )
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
def sample_film(app):
    """A film to use in tests."""
    with app.app_context():
        film = Film(title="Paddington 2", year=2017, genre="Comedy")
        db.session.add(film)
        db.session.commit()
        return film.id


def test_add_to_watchlist_creates_entry(app, sample_user, sample_film):
    """
    Adding a valid film should create a WatchListEntry in the database.
    """
    with app.app_context():
        entry = add_to_watchlist(user_id=sample_user, film_id=sample_film)

        assert entry is not None
        assert entry.user_id == sample_user
        assert entry.film_id == sample_film

        # Verify it persisted
        in_db = WatchlistEntry.query.filter_by(
            user_id=sample_user, film_id=sample_film
        ).first()
        assert in_db is not None


def test_add_to_watchlist_duplicate_raises(app, sample_user, sample_film):
    """
    Adding the same film twice should raise AlreadyInWatchListError,
    not silently create a duplicate entry.
    """

    with app.app_context():
        add_to_watchlist(user_id=sample_user, film_id=sample_film)

        with pytest.raises(AlreadyInWatchListError):
            add_to_watchlist(user_id=sample_user, film_id=sample_film)

        count = WatchlistEntry.query.filter_by(
            user_id=sample_user, film_id=sample_film
        ).count()

        assert count == 1


# ── Nonexistent film ─────────────────────────────────────────────────────────


def test_add_to_watchlist_nonexistent_film_raises(app, sample_user):
    """
    Adding a film_id that doesn't exist in the database should raise
    FilmNotFoundError, not a database integrity error.
    """
    with app.app_context():
        fake_film_id = 99999

        with pytest.raises(FilmNotFoundError):
            add_to_watchlist(user_id=sample_user, film_id=fake_film_id)


# ── get_watchlist ───────────────────────────────────────────────────────────


def test_get_watchlist_returns_films(app, sample_user):
    """
    get_watchlist() should return all films in a user's watchlist.
    """
    with app.app_context():
        film_a = Film(title="Alien", year=1979, genre="Horror")
        film_b = Film(title="Blade Runner", year=1982, genre="Sci-Fi")
        db.session.add_all([film_a, film_b])
        db.session.commit()

        add_to_watchlist(user_id=sample_user, film_id=film_a.id)
        add_to_watchlist(user_id=sample_user, film_id=film_b.id)

        watchlist = get_watchlist(sample_user)

        assert len(watchlist) == 2
        titles = [f["title"] for f in watchlist]
        assert "Alien" in titles
        assert "Blade Runner" in titles


def test_get_watchlist_returns_empty_for_no_entries(app, sample_user):
    """
    get_watchlist() should return an empty list if the user has no films.
    """
    with app.app_context():
        watchlist = get_watchlist(sample_user)
        assert watchlist == []


def test_get_watchlist_sorted_by_title(app, sample_user):
    """
    get_watchlist() should return films sorted alphabetically by title.
    """
    with app.app_context():
        film_a = Film(title="Zebra", year=2000, genre="Drama")
        film_b = Film(title="Apple", year=2001, genre="Comedy")
        film_c = Film(title="Monkey", year=2002, genre="Action")
        db.session.add_all([film_a, film_b, film_c])
        db.session.commit()

        add_to_watchlist(user_id=sample_user, film_id=film_a.id)
        add_to_watchlist(user_id=sample_user, film_id=film_b.id)
        add_to_watchlist(user_id=sample_user, film_id=film_c.id)

        watchlist = get_watchlist(sample_user)
        titles = [f["title"] for f in watchlist]

        assert titles == ["Apple", "Monkey", "Zebra"]
