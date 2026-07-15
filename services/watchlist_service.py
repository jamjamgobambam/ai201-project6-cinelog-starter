"""
services/watchlist_service.py — CineLog (feature/watchlist branch)

Business logic for the watchlist feature.
"""

from app import db
from models import Film, WatchlistEntry
from services.collection_service import FilmNotFoundError


class AlreadyInWatchlistError(Exception):
    """Raised when a film is already in the user's watchlist."""
    pass


def get_watchlist(user_id):
    """
    Return all films on a user's watchlist, sorted by date added, newest first.

    Args:
        user_id (str): UUID of the user.

    Returns:
        list[dict]: Film dictionaries with watchlist metadata attached.
    """
    rows = (
        db.session.query(WatchlistEntry, Film)
        .join(Film, WatchlistEntry.film_id == Film.id)
        .filter(WatchlistEntry.user_id == user_id)
        .order_by(WatchlistEntry.date_added.desc())
        .all()
    )

    result = []

    for entry, film in rows:
        film_dict = film.to_dict()
        film_dict["date_added"] = entry.date_added.isoformat()
        film_dict["public"] = entry.public
        result.append(film_dict)

    return result


def get_watchlist(user_id):
    """
    Return all films on a user's watchlist.

    Args:
        user_id (str): UUID of the user.

    Returns:
        list[dict]: List of film dicts with watchlist metadata attached.
    """
    entries = (
        WatchlistEntry.query
        .filter_by(user_id=user_id)
        .join(Film)
        .order_by(Film.title.asc())
        .all()
    )

    result = []
    for entry in entries:
        film_dict = entry.film.to_dict()
        film_dict["date_added"] = entry.date_added.isoformat()
        film_dict["public"] = entry.public
        result.append(film_dict)

    return result