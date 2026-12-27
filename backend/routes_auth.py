"""
Registration, login, and 'who am I' endpoints.
"""
import re
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, g
from pymongo.errors import DuplicateKeyError
from db import users_col
from auth_utils import hash_password, check_password, issue_token, login_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.post("/register")
def register():
    data = request.get_json(force=True, silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or not email or not password:
        return jsonify({"error": "name, email and password are all required"}), 400
    if not EMAIL_RE.match(email):
        return jsonify({"error": "Please provide a valid email address"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    doc = {
        "name": name,
        "email": email,
        "password_hash": hash_password(password),
        "role": "customer",
        "created_at": datetime.now(timezone.utc),
    }
    try:
        result = users_col.insert_one(doc)
    except DuplicateKeyError:
        return jsonify({"error": "An account with that email already exists"}), 409

    token = issue_token(str(result.inserted_id), doc["role"])
    return jsonify({
        "token": token,
        "user": {"id": str(result.inserted_id), "name": name, "email": email, "role": doc["role"]},
    }), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(force=True, silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = users_col.find_one({"email": email})
    if not user or not check_password(password, user["password_hash"]):
        return jsonify({"error": "Invalid email or password"}), 401

    token = issue_token(str(user["_id"]), user.get("role", "customer"))
    return jsonify({
        "token": token,
        "user": {
            "id": str(user["_id"]),
            "name": user["name"],
            "email": user["email"],
            "role": user.get("role", "customer"),
        },
    })


@auth_bp.get("/me")
@login_required
def me():
    user = g.user
    return jsonify({
        "id": str(user["_id"]),
        "name": user["name"],
        "email": user["email"],
        "role": user.get("role", "customer"),
    })
