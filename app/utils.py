from datetime import datetime, timedelta
from functools import wraps

import jwt
from flask import current_app, request, jsonify, g

from .models import User


def create_access_token(user: User, expires_in_hours: int = 1) -> str:
    """Crée un JWT pour l'utilisateur donné."""
    payload = {
        "sub": user.id,
        "role": user.role,
        "exp": datetime.utcnow() + timedelta(hours=expires_in_hours),
        "iat": datetime.utcnow(),
    }
    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm="HS256",
    )
    if isinstance(token, bytes):
        token = token.decode("utf-8")
    return token


def decode_token(token: str):
    """Décode un token JWT et renvoie le payload ou None en cas d'erreur."""
    try:
        payload = jwt.decode(
            token,
            current_app.config["JWT_SECRET_KEY"],
            algorithms=["HS256"],
        )
        return payload
    except jwt.ExpiredSignatureError:
        return {"error": "Token expiré"}
    except jwt.InvalidTokenError:
        return {"error": "Token invalide"}


def token_required(f):
    """Décorateur : nécessite un token Bearer valide."""

    @wraps(f)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "En-tête Authorization manquant ou invalide"}), 401

        token = auth_header.split(" ", 1)[1].strip()
        payload = decode_token(token)
        if payload is None or "error" in payload:
            return jsonify({"error": payload.get("error", "Token invalide")}), 401

        user = User.query.get(payload.get("sub"))
        if not user:
            return jsonify({"error": "Utilisateur associé au token introuvable"}), 404

        # Stocker l'utilisateur courant dans g
        g.current_user = user
        return f(*args, **kwargs)

    return wrapper


def admin_required(f):
    """Décorateur : nécessite un user connecté ET admin."""

    @wraps(f)
    @token_required
    def wrapper(*args, **kwargs):
        user = g.current_user
        if user.role != "admin":
            return jsonify({"error": "Accès réservé aux administrateurs"}), 403
        return f(*args, **kwargs)

    return wrapper
