"""
Shopping cart endpoints. Each user has exactly one cart document.
A cart line is uniquely identified by (product_id, size, color) so the same
shirt in a different size counts as a separate line.
"""
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, g
from bson import ObjectId
from bson.errors import InvalidId
from db import carts_col, products_col
from auth_utils import login_required

cart_bp = Blueprint("cart", __name__, url_prefix="/api/cart")


def _get_or_create_cart(user_id):
    cart = carts_col.find_one({"user_id": user_id})
    if not cart:
        cart = {"user_id": user_id, "items": [], "updated_at": datetime.now(timezone.utc)}
        carts_col.insert_one(cart)
    return cart


def _serialize(cart):
    cart["_id"] = str(cart["_id"])
    subtotal = sum(item["price"] * item["qty"] for item in cart["items"])
    cart["subtotal"] = round(subtotal, 2)
    return cart


@cart_bp.get("")
@login_required
def get_cart():
    cart = _get_or_create_cart(g.user_id)
    return jsonify(_serialize(cart))


@cart_bp.post("/items")
@login_required
def add_item():
    data = request.get_json(force=True, silent=True) or {}
    product_id = data.get("product_id")
    size = data.get("size")
    color = data.get("color")
    qty = int(data.get("qty", 1))

    if not product_id or not size or not color:
        return jsonify({"error": "product_id, size and color are required"}), 400
    if qty < 1:
        return jsonify({"error": "qty must be at least 1"}), 400

    try:
        product = products_col.find_one({"_id": ObjectId(product_id)})
    except InvalidId:
        return jsonify({"error": "Invalid product id"}), 400
    if not product:
        return jsonify({"error": "Product not found"}), 404
    if product["stock"] < qty:
        return jsonify({"error": f"Only {product['stock']} left in stock"}), 409

    cart = _get_or_create_cart(g.user_id)
    items = cart["items"]
    match = next((i for i in items if i["product_id"] == product_id and i["size"] == size and i["color"] == color), None)
    if match:
        match["qty"] += qty
    else:
        items.append({
            "product_id": product_id,
            "name": product["name"],
            "image_url": product["image_url"],
            "price": product["price"],
            "size": size,
            "color": color,
            "qty": qty,
        })

    carts_col.update_one({"user_id": g.user_id}, {"$set": {"items": items, "updated_at": datetime.now(timezone.utc)}})
    return jsonify(_serialize(_get_or_create_cart(g.user_id))), 201


@cart_bp.put("/items")
@login_required
def update_item():
    """Body: {product_id, size, color, qty}. Set qty=0 to remove the line."""
    data = request.get_json(force=True, silent=True) or {}
    product_id, size, color = data.get("product_id"), data.get("size"), data.get("color")
    qty = int(data.get("qty", 1))

    cart = _get_or_create_cart(g.user_id)
    items = cart["items"]
    if qty <= 0:
        items = [i for i in items if not (i["product_id"] == product_id and i["size"] == size and i["color"] == color)]
    else:
        for i in items:
            if i["product_id"] == product_id and i["size"] == size and i["color"] == color:
                i["qty"] = qty
                break
        else:
            return jsonify({"error": "Item not found in cart"}), 404

    carts_col.update_one({"user_id": g.user_id}, {"$set": {"items": items, "updated_at": datetime.now(timezone.utc)}})
    return jsonify(_serialize(_get_or_create_cart(g.user_id)))


@cart_bp.delete("/items")
@login_required
def remove_item():
    product_id = request.args.get("product_id")
    size = request.args.get("size")
    color = request.args.get("color")

    cart = _get_or_create_cart(g.user_id)
    items = [i for i in cart["items"] if not (i["product_id"] == product_id and i["size"] == size and i["color"] == color)]
    carts_col.update_one({"user_id": g.user_id}, {"$set": {"items": items, "updated_at": datetime.now(timezone.utc)}})
    return jsonify(_serialize(_get_or_create_cart(g.user_id)))


@cart_bp.delete("")
@login_required
def clear_cart():
    carts_col.update_one({"user_id": g.user_id}, {"$set": {"items": [], "updated_at": datetime.now(timezone.utc)}})
    return jsonify({"message": "Cart cleared"})
