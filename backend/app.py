"""
Entry point for the Shirt & Co. E-commerce API.

Run with:
    python app.py
"""

import os

from flask import Flask, jsonify, send_file
from flask_cors import CORS
from dotenv import load_dotenv

from db import ensure_indexes
from routes_auth import auth_bp
from routes_products import products_bp
from routes_cart import cart_bp
from routes_orders import orders_bp


# =========================================================
# LOAD ENVIRONMENT VARIABLES
# =========================================================

load_dotenv()


# =========================================================
# CREATE APP
# =========================================================

def create_app():

    app = Flask(__name__)

    # =====================================================
    # CORS
    # =====================================================

    frontend_origin = os.getenv(
        "FRONTEND_ORIGIN",
        "*"
    )

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": frontend_origin
            }
        },
        supports_credentials=True
    )

    # =====================================================
    # DATABASE
    # =====================================================

    ensure_indexes()

    # =====================================================
    # API BLUEPRINTS
    # =====================================================

    app.register_blueprint(auth_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)

    # =====================================================
    # PAYMENT QR CODE
    # =====================================================

    @app.get("/payment-qr")
    def payment_qr():

        qr_path = os.path.join(
            os.path.dirname(
                os.path.dirname(
                    os.path.abspath(__file__)
                )
            ),
            "static",
            "images",
            "my-qr.png"
        )

        return send_file(
            qr_path,
            mimetype="image/png"
        )

    # =====================================================
    # API HEALTH CHECK
    # =====================================================

    @app.get("/api/health")
    def health():

        return jsonify({
            "status": "ok"
        })

    # =====================================================
    # 404 ERROR
    # =====================================================

    @app.errorhandler(404)
    def not_found(error):

        return jsonify({
            "error": "Not found"
        }), 404

    # =====================================================
    # 500 ERROR
    # =====================================================

    @app.errorhandler(500)
    def server_error(error):

        return jsonify({
            "error": "Internal server error"
        }), 500

    return app


# =========================================================
# CREATE FLASK APP
# =========================================================

app = create_app()


# =========================================================
# RUN SERVER
# =========================================================

if __name__ == "__main__":

    port = int(
        os.getenv(
            "PORT",
            5000
        )
    )

    app.run(
        host="0.0.0.0",
        port=port,
        debug=True
    )   