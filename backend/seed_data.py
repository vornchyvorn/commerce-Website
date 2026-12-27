"""
Populates the database with sample shirts and one admin account.
Run once with:  python seed_data.py
"""
from datetime import datetime, timezone
from db import products_col, users_col, ensure_indexes
from auth_utils import hash_password

ensure_indexes()

SAMPLE_PRODUCTS = [
    {"name": "Classic Oxford Button-Down", "description": "A crisp cotton oxford shirt, tailored for everyday wear.",
     "gender": "men", "category": "formal", "price": 45.00, "sizes": ["S", "M", "L", "XL", "XXL"],
     "colors": ["White", "Light Blue", "Pink"], "stock": 60,
     "image_url": "https://images.unsplash.com/photo-1602810318383-e386cc2a3ccf?w=600"},
    {"name": "Linen Short-Sleeve Shirt", "description": "Breathable linen blend, perfect for warm days.",
     "gender": "men", "category": "casual", "price": 38.00, "sizes": ["S", "M", "L", "XL"],
     "colors": ["Beige", "Olive", "White"], "stock": 45,
     "image_url": "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=600"},
    {"name": "Slim-Fit Denim Shirt", "description": "Washed denim shirt with a modern slim cut.",
     "gender": "men", "category": "casual", "price": 52.00, "sizes": ["M", "L", "XL"],
     "colors": ["Denim Blue", "Black"], "stock": 30,
     "image_url": "https://images.unsplash.com/photo-1618886614638-80e3c103d31a?w=600"},
    {"name": "Flannel Check Shirt", "description": "Soft brushed flannel in a classic check pattern.",
     "gender": "men", "category": "casual", "price": 40.00, "sizes": ["S", "M", "L", "XL", "XXL"],
     "colors": ["Red Check", "Green Check"], "stock": 50,
     "image_url": "https://images.unsplash.com/photo-1516826957135-700dedea698c?w=600"},
    {"name": "Silk Blouse", "description": "Lightweight silk blouse with a relaxed drape.",
     "gender": "women", "category": "formal", "price": 58.00, "sizes": ["XS", "S", "M", "L"],
     "colors": ["Ivory", "Blush", "Black"], "stock": 40,
     "image_url": "https://images.unsplash.com/photo-1551803091-e20673f15770?w=600"},
    {"name": "Tailored Poplin Shirt", "description": "Structured poplin shirt with a tapered waist.",
     "gender": "women", "category": "formal", "price": 48.00, "sizes": ["XS", "S", "M", "L", "XL"],
     "colors": ["White", "Sky Blue"], "stock": 35,
     "image_url": "https://images.unsplash.com/photo-1564257631407-4deb1f99d992?w=600"},
    {"name": "Oversized Cotton Shirt", "description": "Relaxed, oversized fit in soft brushed cotton.",
     "gender": "women", "category": "casual", "price": 42.00, "sizes": ["S", "M", "L"],
     "colors": ["White", "Sage", "Black"], "stock": 55,
     "image_url": "https://images.unsplash.com/photo-1598554747436-c9293d6a588f?w=600"},
    {"name": "Printed Chiffon Shirt", "description": "Flowy chiffon with a subtle botanical print.",
     "gender": "women", "category": "casual", "price": 46.00, "sizes": ["XS", "S", "M", "L"],
     "colors": ["Floral Print"], "stock": 25,
     "image_url": "https://images.unsplash.com/photo-1485462537746-965f33f7f6a7?w=600"},
    {"name": "Basic Crew-Neck Tee", "description": "Everyday soft cotton tee, unisex fit.",
     "gender": "unisex", "category": "t-shirt", "price": 20.00, "sizes": ["S", "M", "L", "XL", "XXL"],
     "colors": ["White", "Black", "Grey"], "stock": 100,
     "image_url": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=600"},
    {"name": "Polo Shirt", "description": "Pique cotton polo with ribbed collar.",
     "gender": "men", "category": "polo", "price": 34.00, "sizes": ["S", "M", "L", "XL"],
     "colors": ["Navy", "White", "Maroon"], "stock": 70,
     "image_url": "https://images.unsplash.com/photo-1586363104862-3a5e2ab60d99?w=600"},
]

for p in SAMPLE_PRODUCTS:
    p["created_at"] = datetime.now(timezone.utc)

if products_col.count_documents({}) == 0:
    products_col.insert_many(SAMPLE_PRODUCTS)
    print(f"Inserted {len(SAMPLE_PRODUCTS)} sample products.")
else:
    print("Products collection already has data, skipping product seed.")

if not users_col.find_one({"email": "admin@shirtsstore.com"}):
    users_col.insert_one({
        "name": "Store Admin",
        "email": "admin@shirtsstore.com",
        "password_hash": hash_password("Admin123!"),
        "role": "admin",
        "created_at": datetime.now(timezone.utc),
    })
    print("Created admin user: admin@shirtsstore.com / Admin123!")
else:
    print("Admin user already exists, skipping.")
