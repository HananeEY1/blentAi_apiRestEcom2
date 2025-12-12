from flask import Blueprint, request, jsonify

from app.extensions import db
from app.models import Product, Category
from app.utils import admin_required, token_required

products_bp = Blueprint("products", __name__)


# ---------- Routes publiques (clients & visiteurs) ----------


@products_bp.route("", methods=["GET"])
def list_products():
    """
    Liste les produits.
    Query params facultatifs :
      - search : filtrer par nom contenant la chaîne
      - category_id : filtrer par id de catégorie
      - in_stock : "true" pour seulement les produits avec stock > 0
    """
    query = Product.query.filter_by(is_active=True)

    search = request.args.get("search")
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))

    category_id = request.args.get("category_id")
    if category_id:
        query = query.filter_by(category_id=category_id)

    in_stock = request.args.get("in_stock")
    if in_stock == "true":
        query = query.filter(Product.stock > 0)

    products = query.all()
    return jsonify([p.to_dict() for p in products])


@products_bp.route("/<int:product_id>", methods=["GET"])
def get_product(product_id: int):
    """Retourne les détails d'un produit."""
    product = Product.query.get_or_404(product_id)
    if not product.is_active:
        return jsonify({"error": "Produit inactif"}), 404
    return jsonify(product.to_dict())


# ---------- Routes admin (gestion du catalogue) ----------


@products_bp.route("", methods=["POST"])
@admin_required
def create_product():
    """
    Crée un produit (admin uniquement).
    JSON attendu :
    {
      "name": "...",
      "description": "...",
      "price": 999.99,
      "stock": 10,
      "category_name": "PC Portable" (facultatif)
    }
    """
    data = request.get_json() or {}

    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Le champ 'name' est obligatoire"}), 400

    price = data.get("price")
    stock = data.get("stock", 0)
    description = data.get("description")
    category_name = (data.get("category_name") or "").strip() or None

    if price is None:
        return jsonify({"error": "Le champ 'price' est obligatoire"}), 400

    category = None
    if category_name:
        category = Category.query.filter_by(name=category_name).first()
        if not category:
            category = Category(name=category_name)
            db.session.add(category)
            db.session.flush()  # pour obtenir l'id

    product = Product(
        name=name,
        description=description,
        price=float(price),
        stock=int(stock),
        category=category,
    )
    db.session.add(product)
    db.session.commit()

    return jsonify(product.to_dict()), 201


@products_bp.route("/<int:product_id>", methods=["PUT"])
@admin_required
def update_product(product_id: int):
    """
    Met à jour complètement un produit (admin).
    Tous les champs doivent être fournis.
    """
    product = Product.query.get_or_404(product_id)
    data = request.get_json() or {}

    try:
        product.name = data["name"]
        product.description = data.get("description")
        product.price = float(data["price"])
        product.stock = int(data.get("stock", product.stock))
    except KeyError:
        return jsonify({"error": "name et price sont obligatoires"}), 400

    category_name = (data.get("category_name") or "").strip()
    if category_name:
        category = Category.query.filter_by(name=category_name).first()
        if not category:
            category = Category(name=category_name)
            db.session.add(category)
            db.session.flush()
        product.category = category

    db.session.commit()
    return jsonify(product.to_dict())


@products_bp.route("/<int:product_id>", methods=["PATCH"])
@admin_required
def patch_product(product_id: int):
    """Mise à jour partielle d'un produit (admin)."""
    product = Product.query.get_or_404(product_id)
    data = request.get_json() or {}

    if "name" in data:
        product.name = data["name"]
    if "description" in data:
        product.description = data["description"]
    if "price" in data:
        product.price = float(data["price"])
    if "stock" in data:
        product.stock = int(data["stock"])
    if "is_active" in data:
        product.is_active = bool(data["is_active"])

    category_name = data.get("category_name")
    if category_name is not None:
        category_name = category_name.strip()
        if category_name == "":
            product.category = None
        else:
            category = Category.query.filter_by(name=category_name).first()
            if not category:
                category = Category(name=category_name)
                db.session.add(category)
                db.session.flush()
            product.category = category

    db.session.commit()
    return jsonify(product.to_dict())


@products_bp.route("/<int:product_id>", methods=["DELETE"])
@admin_required
def delete_product(product_id: int):
    """Supprime un produit (admin). Ici on le rend inactif plutôt que le supprimer physiquement."""
    product = Product.query.get_or_404(product_id)
    product.is_active = False
    db.session.commit()
    return jsonify({"message": "Produit supprimé (inactivé)"}), 200
