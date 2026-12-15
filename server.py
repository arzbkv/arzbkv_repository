
"""
@arzbkv shop — Python backend
Run: python3 server.py
Open: http://127.0.0.1:8000
Uses Python standard library only.
"""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import sqlite3
import json
import hashlib
import os

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "shop.db"
HOST, PORT = "127.0.0.1", 8000


def connect_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    # Detect and preserve the original three-table order structure.
    with sqlite3.connect(DB_PATH) as db:
        columns = {
            row[1] for row in db.execute("PRAGMA table_info(orders)")
        }

        if columns and "product_id" in columns:
            db.execute("PRAGMA foreign_keys = OFF")
            db.execute("BEGIN")
            db.execute(
                "ALTER TABLE orders RENAME TO orders_legacy"
            )
            db.commit()

    # Create the new five-table structure.
    schema = (ROOT / "database.sql").read_text(encoding="utf-8")

    with sqlite3.connect(DB_PATH) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(schema)

    # Migrate old orders into the new relational structure.
    with connect_db() as db:
        tables = {
            row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }

        if "orders_legacy" in tables:
            old_orders = db.execute(
                """SELECT id, user_id, product_id, quantity, order_date
                   FROM orders_legacy ORDER BY id"""
            ).fetchall()

            for old in old_orders:
                db.execute(
                    """INSERT OR IGNORE INTO orders
                       (id, user_id, status, order_date)
                       VALUES (?, ?, 'Pending', ?)""",
                    (old["id"], old["user_id"], old["order_date"]),
                )

                db.execute(
                    """INSERT INTO order_items
                       (order_id, product_id, quantity, unit_price)
                       VALUES (?, ?, ?, ?)""",
                    (
                        old["id"],
                        old["product_id"],
                        old["quantity"],
                        db.execute(
                            "SELECT price FROM products WHERE id = ?",
                            (old["product_id"],)
                        ).fetchone()["price"],
                    ),
                )

            db.execute("DROP TABLE orders_legacy")

        # Add sample products only when the catalog is empty.
        count = db.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        if count == 0:
            db.executemany(
                """INSERT INTO products
                   (name, description, price, category, stock, image_url, tag)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [
                    ("Match Football", "A durable training football for passing, drills and match practice.", 29.00, "Football", 25, "https://images.unsplash.com/photo-1614632537423-1e6c2e7e0d6a?auto=format&fit=crop&w=900&q=85", "BESTSELLER"),
                    ("Goalkeeper Gloves", "Grip-focused gloves for confident saves and regular training.", 42.00, "Football", 18, "https://images.unsplash.com/photo-1521412644187-c49fa049e84d?auto=format&fit=crop&w=900&q=85", "PLAYER PICK"),
                    ("Training Cones Set", "Bright, lightweight cones for footwork and agility sessions.", 14.00, "Training", 40, "https://images.unsplash.com/photo-1517836357463-d25dfeac3438?auto=format&fit=crop&w=900&q=85", "ESSENTIAL"),
                    ("Resistance Bands", "A versatile set for warm-ups, mobility and strength work.", 19.00, "Training", 32, "https://images.unsplash.com/photo-1598289431512-b97b0917affc?auto=format&fit=crop&w=900&q=85", "TRAINING"),
                    ("Sports Water Bottle", "Reusable bottle to keep hydration close during every session.", 12.00, "Accessories", 50, "https://images.unsplash.com/photo-1602143407151-7111542de6e8?auto=format&fit=crop&w=900&q=85", "DAILY USE"),
                    ("Gym Duffel Bag", "A clean, practical carry bag for kit, shoes and essentials.", 48.00, "Accessories", 15, "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=900&q=85", "NEW"),
                    ("Agility Ladder", "Footwork training tool for coordination, speed and control.", 24.00, "Training", 20, "https://images.unsplash.com/photo-1534258936925-c58bed479fcb?auto=format&fit=crop&w=900&q=85", "COACH PICK"),
                    ("Shin Guards", "Lightweight protection for football training and match days.", 16.00, "Football", 28, "https://images.unsplash.com/photo-1517466787929-bc90951d0974?auto=format&fit=crop&w=900&q=85", "MATCH DAY"),
                ],
            )


def read_json(handler):
    try:
        length = int(handler.headers.get("Content-Length", "0"))
        if length > 20000:
            raise ValueError()
        return json.loads(handler.rfile.read(length) or b"{}")
    except (json.JSONDecodeError, ValueError):
        raise ValueError("Please send valid form information.")


def send_json(handler, status, payload):
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


def password_hash(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 120000
    )
    return salt.hex() + ":" + digest.hex()


class ShopHandler(SimpleHTTPRequestHandler):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/api/products":
            with connect_db() as db:
                rows = db.execute(
                    """SELECT id, name, description, price, category,
                              stock, image_url, tag
                       FROM products ORDER BY id"""
                ).fetchall()

            return send_json(
                self, 200, {"products": [dict(row) for row in rows]}
            )

        if path == "/api/health":
            return send_json(
                self, 200, {"status": "ok", "database": DB_PATH.name}
            )

        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path

        try:
            data = read_json(self)

            if path == "/api/register":
                name = str(data.get("name", "")).strip()
                email = str(data.get("email", "")).strip().lower()
                password = str(data.get("password", ""))

                if len(name) < 2 or len(name) > 80:
                    return send_json(
                        self, 400,
                        {"error": "Name must contain 2–80 characters."}
                    )

                if "@" not in email or len(email) > 120:
                    return send_json(
                        self, 400,
                        {"error": "Enter a valid email address."}
                    )

                if len(password) < 8 or len(password) > 128:
                    return send_json(
                        self, 400,
                        {"error": "Password must contain 8–128 characters."}
                    )

                with connect_db() as db:
                    try:
                        cursor = db.execute(
                            """INSERT INTO users
                               (name, email, password_hash)
                               VALUES (?, ?, ?)""",
                            (name, email, password_hash(password)),
                        )
                    except sqlite3.IntegrityError:
                        return send_json(
                            self, 409,
                            {"error": "An account with this email already exists."}
                        )

                    user_id = cursor.lastrowid

                return send_json(
                    self, 201,
                    {"user": {
                        "id": user_id,
                        "name": name,
                        "email": email
                    }}
                )

            if path == "/api/orders":
                user_id = int(data.get("user_id", 0))
                items = data.get("items", [])

                if not isinstance(items, list) or not items:
                    return send_json(
                        self, 400, {"error": "Your order is empty."}
                    )

                # Combine duplicate product IDs safely.
                quantities = {}

                for item in items:
                    product_id = int(item.get("product_id", 0))
                    quantity = int(item.get("quantity", 0))

                    if product_id < 1 or quantity < 1:
                        return send_json(
                            self, 400,
                            {"error": "Invalid product or quantity."}
                        )

                    quantities[product_id] = (
                        quantities.get(product_id, 0) + quantity
                    )

                if any(q > 20 for q in quantities.values()):
                    return send_json(
                        self, 400,
                        {"error": "Maximum quantity is 20 per product."}
                    )

                with connect_db() as db:
                    user = db.execute(
                        "SELECT id FROM users WHERE id = ?",
                        (user_id,)
                    ).fetchone()

                    if not user:
                        return send_json(
                            self, 404,
                            {"error": "Account not found. Please register again."}
                        )

                    # Validate all products before creating the order.
                    products = {}

                    for product_id, quantity in quantities.items():
                        product = db.execute(
                            "SELECT id, price, stock FROM products WHERE id = ?",
                            (product_id,)
                        ).fetchone()

                        if not product:
                            return send_json(
                                self, 404,
                                {"error": "A product in your bag no longer exists."}
                            )

                        if product["stock"] < quantity:
                            return send_json(
                                self, 409,
                                {"error": "Not enough stock for one of the selected products."}
                            )

                        products[product_id] = product

                    # One order for the entire checkout.
                    cursor = db.execute(
                        "INSERT INTO orders (user_id) VALUES (?)",
                        (user_id,)
                    )

                    order_id = cursor.lastrowid

                    for product_id, quantity in quantities.items():
                        product = products[product_id]

                        db.execute(
                            """INSERT INTO order_items
                               (order_id, product_id, quantity, unit_price)
                               VALUES (?, ?, ?, ?)""",
                            (
                                order_id,
                                product_id,
                                quantity,
                                product["price"]
                            )
                        )

                        db.execute(
                            "UPDATE products SET stock = stock - ? WHERE id = ?",
                            (quantity, product_id)
                        )

                return send_json(
                    self, 201,
                    {
                        "message": "Order placed.",
                        "order_ids": [order_id]
                    }
                )

            return send_json(
                self, 404, {"error": "API endpoint not found."}
            )

        except (ValueError, TypeError):
            return send_json(
                self, 400,
                {"error": "Please check the information and try again."}
            )

        except sqlite3.Error:
            return send_json(
                self, 500,
                {"error": "The database could not complete this request."}
            )

    def log_message(self, format, *args):
        print(
            "%s - %s" %
            (self.log_date_time_string(), format % args)
        )


if __name__ == "__main__":
    initialize_database()
    print(f"@arzbkv shop is running at http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop the server.")

    ThreadingHTTPServer(
        (HOST, PORT), ShopHandler
    ).serve_forever()
