# Shirt & Co. — Men's & Women's Shirt Store

A full e-commerce site: **Python (Flask) + MongoDB** backend, **TailwindCSS** frontend
(plain HTML/JS, no build step). Covers the whole flow: browse → filter/search →
product detail → cart → checkout → order history, plus an admin dashboard for
managing products and order status.

## Project structure

```
ecommerce-app/
├── backend/
│   ├── app.py              # Flask app + blueprint registration
│   ├── db.py                # MongoDB connection + indexes
│   ├── auth_utils.py        # password hashing, JWT, @login_required/@admin_required
│   ├── routes_auth.py       # /api/auth/register, /login, /me
│   ├── routes_products.py   # /api/products (list/search/filter, CRUD for admin)
│   ├── routes_cart.py       # /api/cart (view/add/update/remove/clear)
│   ├── routes_orders.py     # /api/orders (checkout, history, admin management)
│   ├── seed_data.py         # sample men's/women's shirts + an admin account
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── index.html           # home + catalog with filters
    ├── product.html         # product detail, size/color/qty, add to cart
    ├── cart.html            # view/edit/remove cart lines
    ├── checkout.html        # shipping form + order placement
    ├── login.html / register.html
    ├── orders.html          # order history
    ├── admin.html           # add/delete products, update order status
    ├── css/theme.css        # shared design tokens (colors, fonts, components)
    └── js/api.js, nav.js    # fetch wrapper, auth storage, navbar rendering
```

## 1. Set up MongoDB

Easiest option: a free [MongoDB Atlas](https://www.mongodb.com/atlas) cluster —
create one, grab its connection string. Or run MongoDB locally:

```bash
# macOS (Homebrew)
brew install mongodb-community
brew services start mongodb-community
# Docker (any OS)
docker run -d -p 27017:27017 --name mongo mongo:7
```

## 2. Run the backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # then edit MONGO_URI / JWT_SECRET if needed

python seed_data.py              # loads sample shirts + an admin account
python app.py                    # starts the API on http://127.0.0.1:5000
```

Health check: `GET http://127.0.0.1:5000/api/health` → `{"status": "ok"}`

Demo admin login (created by the seed script): **admin@shirtsstore.com / Admin123!**

## 3. Run the frontend

No build tools needed — it's static HTML/JS with Tailwind loaded from a CDN.
Just serve the `frontend/` folder so the browser doesn't hit file:// CORS issues:

```bash
cd frontend
python -m http.server 5500
# open http://127.0.0.1:5500
```

If you serve the frontend from a different port/origin, update `FRONTEND_ORIGIN`
in `backend/.env` and `API_BASE` at the top of `frontend/js/api.js` to match.

## How the pieces fit together

- **Auth**: JWT issued on register/login, stored in `localStorage`, sent as
  `Authorization: Bearer <token>` on protected requests. `role` is `customer`
  or `admin`; admin-only routes are protected server-side too, not just hidden in the UI.
- **Products**: one collection, filterable by `gender` (men/women/unisex),
  `category`, free-text `search` (Mongo text index), and price range, with pagination.
- **Cart**: one document per user; a line is keyed by (product_id, size, color)
  so the same shirt in different sizes stacks as separate lines.
- **Checkout**: re-validates stock at the moment of purchase, decrements stock,
  writes an immutable order record, and empties the cart.
- **Admin dashboard**: add/delete products and move orders through
  `pending → paid → shipped → delivered` (or `cancelled`).

## Extending it

- Add real payment processing (Stripe/PayPal) inside `routes_orders.py::checkout`.
- Add product image upload instead of pasting image URLs.
- Add product reviews, wishlists, or size-guide content.
- Swap the plain HTML/JS frontend for React if you want componentized state
  management — the API is already a clean REST layer.
