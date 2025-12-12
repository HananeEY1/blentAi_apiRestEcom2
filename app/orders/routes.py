from flask import Blueprint, request, jsonify, g

from app.extensions import db
from app.models import Order, OrderLine, Product
from app.utils import token_required, admin_required

orders_bp = Blueprint("orders", __name__)


# --------- Création d'une commande (client) ---------


@orders_bp.route("", methods=["POST"])
@token_required
def create_order():
    """
    Crée une nouvelle commande pour l'utilisateur connecté.
    JSON attendu :
    {
      "shipping_address": "...",
      "items": [
        {"product_id": 1, "quantity": 2},
        {"product_id": 3, "quantity": 1}
      ]
    }
    """
    data = request.get_json() or {}
    shipping_address = (data.get("shipping_address") or "").strip()
    items = data.get("items") or []

    if not shipping_address:
        return jsonify({"error": "shipping_address est obligatoire"}), 400

    if not items:
        return jsonify({"error": "La liste 'items' ne peut pas être vide"}), 400

    # Vérifier les produits, les quantités et le stock
    product_map = {}
    for item in items:
        try:
            product_id = int(item["product_id"])
            quantity = int(item["quantity"])
        except (KeyError, ValueError):
            return jsonify({"error": "Chaque item doit contenir product_id et quantity"}), 400

        if quantity <= 0:
            return jsonify({"error": "quantity doit être > 0"}), 400

        product = Product.query.get(product_id)
        if not product or not product.is_active:
            return jsonify({"error": f"Produit {product_id} introuvable ou inactif"}), 404

        if product.stock < quantity:
            return jsonify({"error": f"Stock insuffisant pour le produit {product.name}"}), 400

        product_map[product_id] = (product, quantity)

    # Créer la commande
    order = Order(
        user_id=g.current_user.id,
        shipping_address=shipping_address,
        status="pending",
    )
    db.session.add(order)
    db.session.flush()  # pour obtenir order.id

    # Créer les lignes + mettre à jour le stock
    for product_id, (product, quantity) in product_map.items():
        line = OrderLine(
            order_id=order.id,
            product_id=product_id,
            quantity=quantity,
            unit_price=product.price,
        )
        db.session.add(line)
        product.stock -= quantity

    db.session.commit()

    return jsonify(order.to_dict(include_lines=True)), 201


# --------- Consultation des commandes ---------


@orders_bp.route("", methods=["GET"])
@token_required
def list_orders():
    """
    Liste les commandes.
    - Admin : toutes les commandes
    - Client : uniquement ses commandes
    """
    user = g.current_user
    if user.role == "admin":
        orders = Order.query.order_by(Order.created_at.desc()).all()
    else:
        orders = Order.query.filter_by(user_id=user.id).order_by(Order.created_at.desc()).all()

    return jsonify([o.to_dict() for o in orders])


@orders_bp.route("/<int:order_id>", methods=["GET"])
@token_required
def get_order(order_id: int):
    """Détail d'une commande. Client : seulement ses commandes."""
    user = g.current_user
    order = Order.query.get_or_404(order_id)

    if user.role != "admin" and order.user_id != user.id:
        return jsonify({"error": "Vous ne pouvez voir que vos propres commandes"}), 403

    return jsonify(order.to_dict(include_lines=True))


@orders_bp.route("/<int:order_id>/lignes", methods=["GET"])
@token_required
def get_order_lines(order_id: int):
    """Retourne les lignes d'une commande."""
    user = g.current_user
    order = Order.query.get_or_404(order_id)
    if user.role != "admin" and order.user_id != user.id:
        return jsonify({"error": "Vous ne pouvez voir que vos propres commandes"}), 403

    return jsonify([line.to_dict() for line in order.lines])


# --------- Mise à jour du statut (admin) ---------


@orders_bp.route("/<int:order_id>", methods=["PATCH"])
@admin_required
def update_order_status(order_id: int):
    """
    Met à jour le statut d'une commande (admin uniquement).
    JSON attendu : { "status": "pending|validated|shipped|cancelled" }
    """
    order = Order.query.get_or_404(order_id)
    data = request.get_json() or {}
    status = data.get("status")

    allowed = {"pending", "validated", "shipped", "cancelled"}
    if status not in allowed:
        return jsonify({"error": f"status doit être parmi {allowed}"}), 400

    order.status = status
    db.session.commit()
    return jsonify(order.to_dict())
