"""
Checkout and order-history endpoints.

Checkout:
- Takes the current user's cart
- Verifies stock
- Creates an order
- Supports KHQR and Cash on Delivery
- Generates a dynamic KHQR for KHQR payments
- Stores KHQR MD5 for payment verification
"""

import os

from datetime import datetime, timezone

from flask import Blueprint, request, jsonify, g

from bson import ObjectId
from bson.errors import InvalidId

from dotenv import load_dotenv

from bakong_khqr import KHQR

from db import carts_col, products_col, orders_col
from auth_utils import login_required, admin_required


load_dotenv()


orders_bp = Blueprint(
    "orders",
    __name__,
    url_prefix="/api/orders"
)


VALID_STATUSES = [
    "pending",
    "paid",
    "shipped",
    "delivered",
    "cancelled"
]


VALID_PAYMENT_METHODS = [
    "khqr",
    "cod"
]


# ============================================================
# BAKONG CONFIG
# ============================================================

BAKONG_TOKEN = os.getenv("BAKONG_TOKEN")
BAKONG_ACCOUNT_ID = os.getenv("BAKONG_ACCOUNT_ID")

BAKONG_MERCHANT_NAME = os.getenv(
    "BAKONG_MERCHANT_NAME",
    "Shirt & Co."
)

BAKONG_MERCHANT_CITY = os.getenv(
    "BAKONG_MERCHANT_CITY",
    "Phnom Penh"
)


def get_khqr():

    if not BAKONG_TOKEN:
        raise RuntimeError(
            "BAKONG_TOKEN is not configured"
        )

    if not BAKONG_ACCOUNT_ID:
        raise RuntimeError(
            "BAKONG_ACCOUNT_ID is not configured"
        )

    return KHQR(BAKONG_TOKEN)


# ============================================================
# SERIALIZE
# ============================================================

def _serialize(order):

    order["_id"] = str(order["_id"])

    return order


# ============================================================
# CHECKOUT
# ============================================================

@orders_bp.post("/checkout")
@login_required
def checkout():

    data = request.get_json(
        force=True,
        silent=True
    ) or {}


    # --------------------------------------------------------
    # SHIPPING ADDRESS
    # --------------------------------------------------------

    shipping_address = data.get(
        "shipping_address"
    )

    if not shipping_address:

        return jsonify({
            "error": "shipping_address is required"
        }), 400


    # --------------------------------------------------------
    # PAYMENT METHOD
    # --------------------------------------------------------

    payment_method = data.get(
        "payment_method",
        "cod"
    )


    if payment_method not in VALID_PAYMENT_METHODS:

        return jsonify({
            "error": (
                "payment_method must be one of "
                f"{VALID_PAYMENT_METHODS}"
            )
        }), 400


    # --------------------------------------------------------
    # GET CART
    # --------------------------------------------------------

    cart = carts_col.find_one({
        "user_id": g.user_id
    })


    if not cart or not cart.get("items"):

        return jsonify({
            "error": "Your cart is empty"
        }), 400


    # --------------------------------------------------------
    # VERIFY STOCK
    # --------------------------------------------------------

    for item in cart["items"]:

        try:

            product = products_col.find_one({
                "_id": ObjectId(
                    item["product_id"]
                )
            })

        except InvalidId:

            return jsonify({
                "error": "Cart contains an invalid product"
            }), 400


        if (
            not product
            or product["stock"] < item["qty"]
        ):

            name = (
                product["name"]
                if product
                else item["product_id"]
            )

            return jsonify({
                "error": (
                    f"'{name}' no longer has "
                    "enough stock"
                )
            }), 409


    # --------------------------------------------------------
    # CALCULATE TOTAL
    # --------------------------------------------------------

    total = round(
        sum(
            item["price"] * item["qty"]
            for item in cart["items"]
        ),
        2
    )


    # --------------------------------------------------------
    # INITIAL ORDER STATUS
    # --------------------------------------------------------

    if payment_method == "khqr":

        order_status = "pending"
        payment_status = "pending"

    else:

        order_status = "pending"
        payment_status = "unpaid"


    # --------------------------------------------------------
    # CREATE ORDER
    # --------------------------------------------------------

    order = {

        "user_id": g.user_id,

        "items": cart["items"],

        "total": total,

        "shipping_address": shipping_address,

        "payment_method": payment_method,

        "payment_status": payment_status,

        "status": order_status,

        "created_at": datetime.now(
            timezone.utc
        )

    }


    # --------------------------------------------------------
    # INSERT ORDER
    # --------------------------------------------------------

    result = orders_col.insert_one(order)

    order_id = result.inserted_id


    # --------------------------------------------------------
    # KHQR
    # --------------------------------------------------------

    if payment_method == "khqr":

        try:

            khqr = get_khqr()


            # Dynamic KHQR
            qr = khqr.create_qr(

                account_id=BAKONG_ACCOUNT_ID,

                merchant_name=BAKONG_MERCHANT_NAME,

                merchant_city=BAKONG_MERCHANT_CITY,

                amount=total,

                currency="USD",

                store_label="Shirt & Co.",

                bill_number=str(order_id),

                terminal_label="Online Store",

                static=False

            )


            # Generate MD5
            md5 = khqr.generate_md5(qr)


            # Generate QR image
            qr_image = khqr.qr_image(
                qr,
                format="base64_uri"
            )


            # Save payment information
            orders_col.update_one(

                {
                    "_id": order_id
                },

                {
                    "$set": {

                        "payment": {

                            "method": "khqr",

                            "status": "pending",

                            "qr": qr,

                            "md5": md5,

                            "qr_image": qr_image,

                            "created_at":
                                datetime.now(
                                    timezone.utc
                                )

                        }

                    }

                }

            )


            # Update local object
            order["payment"] = {

                "method": "khqr",

                "status": "pending",

                "qr": qr,

                "md5": md5,

                "qr_image": qr_image

            }


        except Exception as e:

            # Remove order if KHQR generation fails
            orders_col.delete_one({
                "_id": order_id
            })

            return jsonify({
                "error": (
                    "Unable to create KHQR payment: "
                    f"{str(e)}"
                )
            }), 500


    # --------------------------------------------------------
    # DECREMENT STOCK
    # --------------------------------------------------------

    for item in cart["items"]:

        products_col.update_one(

            {
                "_id": ObjectId(
                    item["product_id"]
                )
            },

            {
                "$inc": {
                    "stock": -item["qty"]
                }
            }

        )


    # --------------------------------------------------------
    # EMPTY CART
    # --------------------------------------------------------

    carts_col.update_one(

        {
            "user_id": g.user_id
        },

        {
            "$set": {

                "items": [],

                "updated_at":
                    datetime.now(
                        timezone.utc
                    )

            }
        }

    )


    # --------------------------------------------------------
    # RETURN ORDER
    # --------------------------------------------------------

    order["_id"] = str(order_id)

    return jsonify(order), 201


# ============================================================
# CHECK KHQR PAYMENT
# ============================================================

@orders_bp.get("/<order_id>/payment-status")
@login_required
def payment_status(order_id):

    # --------------------------------------------------------
    # VALIDATE ORDER ID
    # --------------------------------------------------------

    try:

        oid = ObjectId(order_id)

    except InvalidId:

        return jsonify({
            "error": "Invalid order id"
        }), 400


    # --------------------------------------------------------
    # FIND ORDER
    # --------------------------------------------------------

    order = orders_col.find_one({
        "_id": oid
    })


    if not order:

        return jsonify({
            "error": "Order not found"
        }), 404


    # --------------------------------------------------------
    # AUTHORIZATION
    # --------------------------------------------------------

    if (
        order["user_id"] != g.user_id
        and g.role != "admin"
    ):

        return jsonify({
            "error": "Not authorized"
        }), 403


    # --------------------------------------------------------
    # PAYMENT METHOD
    # --------------------------------------------------------

    if order.get("payment_method") != "khqr":

        return jsonify({

            "payment_method":
                order.get("payment_method"),

            "payment_status":
                order.get(
                    "payment_status",
                    "unpaid"
                ),

            "status":
                order.get("status")

        })


    payment = order.get(
        "payment",
        {}
    )


    md5 = payment.get("md5")


    if not md5:

        return jsonify({
            "error": "Payment MD5 not found"
        }), 500


    # --------------------------------------------------------
    # CHECK BAKONG
    # --------------------------------------------------------

    try:

        khqr = get_khqr()

        status = khqr.check_payment(md5)

    except Exception as e:

        return jsonify({
            "error": (
                "Unable to check payment: "
                f"{str(e)}"
            )
        }), 500


    # --------------------------------------------------------
    # PAID
    # --------------------------------------------------------

    if status == "PAID":

        orders_col.update_one(

            {
                "_id": oid
            },

            {
                "$set": {

                    "payment_status": "paid",

                    "status": "paid",

                    "payment.status": "paid",

                    "payment.paid_at":
                        datetime.now(
                            timezone.utc
                        )

                }

            }

        )

        return jsonify({

            "order_id": order_id,

            "payment_status": "paid",

            "status": "paid"

        })


    # --------------------------------------------------------
    # NOT PAID
    # --------------------------------------------------------

    return jsonify({

        "order_id": order_id,

        "payment_status":
            "pending",

        "status":
            order.get(
                "status",
                "pending"
            )

    })


# ============================================================
# MY ORDERS
# ============================================================

@orders_bp.get("")
@login_required
def my_orders():

    cursor = orders_col.find(
        {
            "user_id": g.user_id
        }
    ).sort(
        "created_at",
        -1
    )


    return jsonify([
        _serialize(o)
        for o in cursor
    ])


# ============================================================
# GET SINGLE ORDER
# ============================================================

@orders_bp.get("/<order_id>")
@login_required
def get_order(order_id):

    try:

        oid = ObjectId(order_id)

    except InvalidId:

        return jsonify({
            "error": "Invalid order id"
        }), 400


    order = orders_col.find_one({
        "_id": oid
    })


    if not order:

        return jsonify({
            "error": "Order not found"
        }), 404


    if (
        order["user_id"] != g.user_id
        and g.role != "admin"
    ):

        return jsonify({
            "error": "Not authorized to view this order"
        }), 403


    return jsonify(
        _serialize(order)
    )


# ============================================================
# ADMIN
# ============================================================

@orders_bp.get("/admin/all")
@admin_required
def all_orders():

    status = request.args.get(
        "status"
    )


    query = (
        {"status": status}
        if status
        else {}
    )


    cursor = orders_col.find(
        query
    ).sort(
        "created_at",
        -1
    )


    return jsonify([
        _serialize(o)
        for o in cursor
    ])


# ============================================================
# ADMIN UPDATE ORDER STATUS
# ============================================================

@orders_bp.put("/admin/<order_id>/status")
@admin_required
def update_status(order_id):

    data = request.get_json(
        force=True,
        silent=True
    ) or {}


    status = data.get(
        "status"
    )


    if status not in VALID_STATUSES:

        return jsonify({
            "error": (
                "status must be one of "
                f"{VALID_STATUSES}"
            )
        }), 400


    try:

        oid = ObjectId(order_id)

    except InvalidId:

        return jsonify({
            "error": "Invalid order id"
        }), 400


    result = orders_col.update_one(

        {
            "_id": oid
        },

        {
            "$set": {
                "status": status
            }
        }

    )


    if result.matched_count == 0:

        return jsonify({
            "error": "Order not found"
        }), 404


    return jsonify({

        "message":
            f"Order status updated to '{status}'"

    })