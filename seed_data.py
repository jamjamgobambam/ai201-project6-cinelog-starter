"""
seed_data.py — Helper script to seed the database with sample data.

Usage:
    python seed_data.py
"""

from app import create_app, db
from models import Film, User


def seed_database():
    """Populate the database with sample users and films."""
    app = create_app()

    with app.app_context():
        # Clear existing data
        db.drop_all()
        db.create_all()

        # Create sample users
        users = [
            User(username="alice", email="alice@example.com"),
            User(username="bob", email="bob@example.com"),
            User(username="charlie", email="charlie@example.com"),
        ]
        for user in users:
            db.session.add(user)

        # Create sample films
        films = [
            Film(
                title="The Shawshank Redemption",
                year=1994,
                director="Frank Darabont",
                genre="Drama",
                poster_url="https://example.com/shawshank.jpg",
                average_rating=9.3,
            ),
            Film(
                title="The Dark Knight",
                year=2008,
                director="Christopher Nolan",
                genre="Action",
                poster_url="https://example.com/darkknight.jpg",
                average_rating=9.0,
            ),
            Film(
                title="Inception",
                year=2010,
                director="Christopher Nolan",
                genre="Sci-Fi",
                poster_url="https://example.com/inception.jpg",
                average_rating=8.8,
            ),
            Film(
                title="Pulp Fiction",
                year=1994,
                director="Quentin Tarantino",
                genre="Crime",
                poster_url="https://example.com/pulpfiction.jpg",
                average_rating=8.9,
            ),
            Film(
                title="The Matrix",
                year=1999,
                director="Lana Wachowski, Lilly Wachowski",
                genre="Sci-Fi",
                poster_url="https://example.com/matrix.jpg",
                average_rating=8.7,
            ),
        ]
        for film in films:
            db.session.add(film)

        db.session.commit()

        # Print created data
        print("\n✓ Database seeded successfully!\n")
        print("Sample Users:")
        for user in users:
            print(f"  - {user.username} ({user.id})")

        print("\nSample Films:")
        for film in films:
            print(f"  - {film.title} ({film.id})")

        print("\nYou can now test the API:")
        alice = User.query.filter_by(username="alice").first()
        print(f"  curl -X POST http://localhost:5000/collection/{alice.id}/add \\")
        print(f'    -H "Content-Type: application/json" \\')
        print(f'    -d \'{{"film_id": 1, "rating": 5}}\'')


if __name__ == "__main__":
    seed_database()
