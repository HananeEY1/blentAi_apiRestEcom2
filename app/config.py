import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "dev-flask-secret")

    # Base SQLite dans un fichier digimarket.db à la racine du projet
    SQLALCHEMY_DATABASE_URI = (
        os.environ.get("DATABASE_URL")
        or "sqlite:///" + os.path.join(BASE_DIR, "..", "digimarket.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Clé de signature des JWT
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-jwt-secret")


class TestConfig(Config):
    """Configuration utilisée pendant les tests (base en mémoire)."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
