"""
MongoDB connection singleton.
Reads connection info from environment variables (see .env.example).
"""
import os
from pymongo import MongoClient, ASCENDING, TEXT
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "shirt_store")

_client = MongoClient(MONGO_URI)
db = _client[DB_NAME]

# Collections
users_col = db["users"]
products_col = db["products"]
carts_col = db["carts"]
orders_col = db["orders"]


def ensure_indexes():
    """Create indexes needed for correctness and search performance."""
    users_col.create_index([("email", ASCENDING)], unique=True)
    products_col.create_index([("name", TEXT), ("description", TEXT)])
    products_col.create_index([("category", ASCENDING)])
    products_col.create_index([("gender", ASCENDING)])
    carts_col.create_index([("user_id", ASCENDING)], unique=True)
    orders_col.create_index([("user_id", ASCENDING)])
