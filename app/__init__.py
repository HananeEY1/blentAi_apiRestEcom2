from flask import Flask

from .config import Config
from .extensions import db


def create_app(config_class: type = Config) -> Flask:
    """Factory qui crée et configure l'application Flask."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialiser les extensions
    db.init_app(app)

    # Enregistrer les blueprints
    from .main.routes import main_bp
    from .auth.routes import auth_bp
    from .products.routes import products_bp
    from .orders.routes import orders_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(products_bp, url_prefix="/api/products")
    app.register_blueprint(orders_bp, url_prefix="/api/orders")

    # Créer les tables si elles n'existent pas
    with app.app_context():
        from . import models  # noqa : pour que SQLAlchemy voit les modèles
        db.create_all()

    return app
