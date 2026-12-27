"""
Product catalog endpoints.
Public: browse, search, filter by gender (men/women) and category, view one product.
Admin only: create, update, delete.
"""
from flask import Blueprint, request, jsonify
from bson import ObjectId
from bson.errors import InvalidId
from db import products_col
from auth_utils import admin_required

products_bp = Blueprint("products", __name__, url_prefix="/api/products")


def serialize_product(p):
    p["_id"] = str(p["_id"])
    return p


@products_bp.get("")
def list_products():
    """
    Query params:
      gender=men|women|unisex
      category=casual|formal|t-shirt|polo|...
      search=keyword
      min_price, max_price
      sort=price_asc|price_desc|newest
      page, limit
    """
    query = {}
    gender = request.args.get("gender")
    category = request.args.get("category")
    search = request.args.get("search")
    min_price = request.args.get("min_price", type=float)
    max_price = request.args.get("max_price", type=float)

    if gender:
        query["gender"] = gender
    if category:
        query["category"] = category
    if min_price is not None or max_price is not None:
        price_filter = {}
        if min_price is not None:
            price_filter["$gte"] = min_price
        if max_price is not None:
            price_filter["$lte"] = max_price
        query["price"] = price_filter
    if search:
        query["$text"] = {"$search": search}

    sort_param = request.args.get("sort", "newest")
    sort_map = {
        "price_asc": [("price", 1)],
        "price_desc": [("price", -1)],
        "newest": [("created_at", -1)],
    }
    sort = sort_map.get(sort_param, sort_map["newest"])

    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 20, type=int)
    skip = (max(page, 1) - 1) * limit

    cursor = products_col.find(query).sort(sort).skip(skip).limit(limit)
    items = [serialize_product(p) for p in cursor]
    total = products_col.count_documents(query)

    return jsonify({
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit if limit else 1,
    })


@products_bp.get("/<product_id>")
def get_product(product_id):
    try:
        oid = ObjectId(product_id)
    except InvalidId:
        return jsonify({"error": "Invalid product id"}), 400
    product = products_col.find_one({"_id": oid})
    if not product:
        return jsonify({"error": "Product not found"}), 404
    return jsonify(serialize_product(product))


@products_bp.get("/meta/categories")
def get_categories():
    """Distinct categories/genders, useful for building filter menus in the UI."""
    return jsonify({
        "genders": products_col.distinct("gender"),
        "categories": products_col.distinct("category"),
    })


# ---------- Admin-only management ----------

REQUIRED_FIELDS = ["name", "gender", "category", "price", "sizes", "colors", "stock", "image_url"]


@products_bp.post("")
@admin_required
def create_product():
    data = request.get_json(force=True, silent=True) or {}
    missing = [f for f in REQUIRED_FIELDS if f not in data]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    from datetime import datetime, timezone
    doc = {
        "name": data["name"],
        "description": data.get("description", ""),
        "gender": data["gender"],          # "men" | "women" | "unisex"
        "category": data["category"],      # e.g. "casual", "formal", "t-shirt"
        "price": float(data["price"]),
        "sizes": data["sizes"],            # e.g. ["S","M","L","XL"]
        "colors": data["colors"],          # e.g. ["White","Black"]
        "stock": int(data["stock"]),
        "image_url": data["image_url"],
        "created_at": datetime.now(timezone.utc),
    }
    result = products_col.insert_one(doc)
    doc["_id"] = str(result.inserted_id)
    return jsonify(doc), 201


@products_bp.put("/<product_id>")
@admin_required
def update_product(product_id):
    try:
        oid = ObjectId(product_id)
    except InvalidId:
        return jsonify({"error": "Invalid product id"}), 400

    data = request.get_json(force=True, silent=True) or {}
    allowed = {"name", "description", "gender", "category", "price", "sizes", "colors", "stock", "image_url"}
    update = {k: v for k, v in data.items() if k in allowed}
    if not update:
        return jsonify({"error": "No valid fields to update"}), 400

    result = products_col.update_one({"_id": oid}, {"$set": update})
    if result.matched_count == 0:
        return jsonify({"error": "Product not found"}), 404
    return jsonify({"message": "Product updated"})


@products_bp.delete("/<product_id>")
@admin_required
def delete_product(product_id):
    try:
        oid = ObjectId(product_id)
    except InvalidId:
        return jsonify({"error": "Invalid product id"}), 400
    result = products_col.delete_one({"_id": oid})
    if result.deleted_count == 0:
        return jsonify({"error": "Product not found"}), 404
    return jsonify({"message": "Product deleted"})
