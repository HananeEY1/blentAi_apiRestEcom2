from flask import Blueprint, request, jsonify

from app.extensions import db
from app.models import User
from app.utils import create_access_token, token_required

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Inscription d'un utilisateur.
    JSON attendu :
    {
      "email": "...",
      "password": "...",
      "full_name": "...",
      "role": "client" ou "admin" (optionnel, par défaut client)
    }
    """
    data = request.get_json() or {}

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    full_name = (data.get("full_name") or "").strip()
    role = data.get("role") or "client"

    if not email or not password or not full_name:
        return (
            jsonify(
                {"error": "email, password et full_name sont obligatoires"},
            ),
            400,
        )

    if role not in ("client", "admin"):
        return jsonify({"error": "role doit être 'client' ou 'admin'"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Un utilisateur avec cet email existe déjà"}), 409

    user = User(email=email, full_name=full_name, role=role)
    user.set_password(password)

    db.session.add(user)
    db.session.commit()

    return (
        jsonify(
            {
                "message": "Utilisateur créé avec succès",
                "user": user.to_dict(),
            }
        ),
        201,
    )


@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Connexion d'un utilisateur.
    JSON attendu :
    {
      "email": "...",
      "password": "..."
    }
    """
    data = request.get_json() or {}

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "email et password sont obligatoires"}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Identifiants invalides"}), 401

    token = create_access_token(user)

    return jsonify({"access_token": token, "token_type": "Bearer", "user": user.to_dict()})


@auth_bp.route("/me", methods=["GET"])
@token_required
def me():
    """Retourne les infos de l'utilisateur connecté."""
    from flask import g

    return jsonify(g.current_user.to_dict())
