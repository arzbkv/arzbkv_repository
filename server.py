
"""
@arzbkv shop — Python backend
Run: python3 server.py
Open: http://127.0.0.1:8000

Uses Python standard library and SQLite.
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
    """Create tables and migrate the old three-table database safely."""

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        # Temporarily disable foreign-key checks during the table migration.
        connection.execute("PRAGMA foreign_keys = OFF")

        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }

        # Detect the old orders table, which stored product_id and quantity
        # directly inside each order.
        if "orders" in tables:
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(orders)")
            }

            if "product_id" in columns:
                if "orders_legacy" in tables:
                    raise RuntimeError(
                        "Both old and backup order tables exist. "
                        "Please contact the project developer before continuing."
                    )

                connection.execute(
                    "ALTER TABLE orders RENAME TO orders_legacy"
                )

        # Create the new tables using database.sql.
        schema = (ROOT / "database.sql").read_text(encoding="utf-8")
        connection.executescript(schema)

        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }

        # Move old orders into the new orders + order_items structure.
        if "orders_legacy" in tables:
            old_orders = connection.execute(
                "SELECT id, user_id, product_id, quantity, order_date "
                "FROM orders_legacy ORDER BY id"
            ).fetchall()

            connection.execute("BEGIN")

            for old_order in old_orders:
                product = connection.execute(
                    "SELECT price FROM products WHERE id = ?",
                    (old_order["product_id"],)
                ).fetchone()

                if product is None:
                    raise RuntimeError(
                        f"Product {old_order['product_id']} is missing. "
                        "Old orders were not migrated."
                    )

                connection.execute(
                    """
                    INSERT INTO orders (id, user_id, status, order_date)
                    VALUES (?, ?, 'Completed', ?)
                    """,
                    (
                        old_order["id"],
                        old_order["user_id"],
                        old_order["order_date"]
                    )
                )

                connection.execute(
                    """
                    INSERT INTO order_items
                    (order_id, product_id, quantity, unit_price)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        old_order["id"],
                        old_order["product_id"],
                        old_order["quantity"],
                        product["price"]
                    )
                )

            connection.execute("DROP TABLE orders_legacy")
            connection.commit()

        # Add sample products only if the products table is empty.
        count = connection.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        if count == 0:
            connection.executemany(
                """
                INSERT INTO products
                (name, description, price, category, stock, image_url, tag)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    ("Match Football", "A durable training football for passing, drills and match practice.", 29.00, "Football", 25, "https://images.unsplash.com/photo-1614632537423-1e6c2e7e0d6a?auto=format&fit=crop&w=900&q=85", "BESTSELLER"),
                    ("Goalkeeper Gloves", "Grip-focused gloves for confident saves and regular training.", 42.00, "Football", 18, "https://images.unsplash.com/photo-1521412644187-c49fa049e84d?auto=format&fit=crop&w=900&q=85", "PLAYER PICK"),
                    ("Training Cones Set", "Bright, lightweight cones for footwork and agility sessions.", 14.00, "Training", 40, "https://images.unsplash.com/photo-1517836357463-d25dfeac3438?auto=format&fit=crop&w=900&q=85", "ESSENTIAL"),
                    ("Resistance Bands", "A versatile set for warm-ups, mobility and strength work.", 19.00, "Training", 32, "https://images.unsplash.com/photo-1598289431512-b97b0917affc?auto=format&fit=crop&w=900&q=85", "TRAINING"),
                    ("Sports Water Bottle", "Reusable bottle to keep hydration close during every session.", 12.00, "Accessories", 50, "https://images.unsplash.com/photo-1602143407151-7111542de6e8?auto=format&fit=crop&w=900&q=85", "DAILY USE"),
                    ("Gym Duffel Bag", "A clean, practical carry bag for kit, shoes and essentials.", 48.00, "Accessories", 15, "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=900&q=85", "NEW"),
                    ("Agility Ladder", "Footwork training tool for coordination, speed and control.", 24.00, "Training", 20, "https://images.unsplash.com/photo-1534258936925-c58bed479fcb?auto=format&fit=crop&w=900&q=85", "COACH PICK"),
                    ("Shin Guards", "Lightweight protection for football training and match days.", 16.00, "Football", 28, "https://images.unsplash.com/photo-1517466787929-bc90951d0974?auto=format&fit=crop&w=900&q=85", "MATCH DAY"),
                ]
            )

        connection.commit()
        connection.execute("PRAGMA foreign_keys = ON")

        print("Database initialized successfully.")
        print("Five database tables are ready.")

    finally:
        connection.close()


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
    handler.send_header(
        "Content-Type", "application/json; charset=utf-8"
    )
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


def password_hash(password):
    salt = os.urandom(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        120000
    )

    return salt.hex() + ":" + digest.hex()


class ShopHandler(SimpleHTTPRequestHandler):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/api/products":
            db = connect_db()

            try:
                rows = db.execute(
                    """
                    SELECT id, name, description, price, category,
                           stock, image_url, tag
                    FROM products
                    ORDER BY id
                    """
                ).fetchall()

                return send_json(
                    self, 200,
                    {"products": [dict(row) for row in rows]}
                )

            finally:
                db.close()

        if path == "/api/health":
            return send_json(
                self, 200,
                {"status": "ok", "database": DB_PATH.name}
            )

        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path

        try:
            data = read_json(self)

            # USER REGISTRATION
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

                db = connect_db()

                try:
                    with db:
                        cursor = db.execute(
                            """
                            INSERT INTO users (name, email, password_hash)
                            VALUES (?, ?, ?)
                            """,
                            (name, email, password_hash(password))
                        )

                        user_id = cursor.lastrowid

                except sqlite3.IntegrityError:
                    return send_json(
                        self, 409,
                        {"error": "An account with this email already exists."}
                    )

                finally:
                    db.close()

                return send_json(
                    self, 201,
                    {
                        "user": {
                            "id": user_id,
                            "name": name,
                            "email": email
                        }
                    }
                )

            # ORDER CHECKOUT
            if path == "/api/orders":
                user_id = int(data.get("user_id", 0))
                items = data.get("items", [])

                if not isinstance(items, list) or not items:
                    return send_json(
                        self, 400,
                        {"error": "Your order is empty."}
                    )

                if len(items) > 50:
                    return send_json(
                        self, 400,
                        {"error": "Too many different products in one order."}
                    )

                db = connect_db()

                try:
                    with db:
                        user = db.execute(
                            "SELECT id FROM users WHERE id = ?",
                            (user_id,)
                        ).fetchone()

                        if not user:
                            return send_json(
                                self, 404,
                                {"error": "Account not found. Please register again."}
                            )

                        # Validate every item before changing the database.
                        validated_items = []

                        for item in items:
                            if not isinstance(item, dict):
                                return send_json(
                                    self, 400,
                                    {"error": "Invalid order item."}
                                )

                            product_id = int(item.get("product_id", 0))
                            quantity = int(item.get("quantity", 0))

                            if quantity < 1 or quantity > 20:
                                return send_json(
                                    self, 400,
                                    {"error": "Each item quantity must be between 1 and 20."}
                                )

                            product = db.execute(
                                """
                                SELECT id, price, stock
                                FROM products
                                WHERE id = ?
                                """,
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

                            validated_items.append(
                                (product, quantity)
                            )

                        # One checkout creates one order.
                        cursor = db.execute(
                            """
                            INSERT INTO orders (user_id, status)
                            VALUES (?, 'Pending')
                            """,
                            (user_id,)
                        )

                        order_id = cursor.lastrowid

                        # Each purchased product gets its own order_items row.
                        for product, quantity in validated_items:
                            db.execute(
                                """
                                INSERT INTO order_items
                                (order_id, product_id, quantity, unit_price)
                                VALUES (?, ?, ?, ?)
                                """,
                                (
                                    order_id,
                                    product["id"],
                                    quantity,
                                    product["price"]
                                )
                            )

                            db.execute(
                                """
                                UPDATE products
                                SET stock = stock - ?
                                WHERE id = ?
                                """,
                                (quantity, product["id"])
                            )

                finally:
                    db.close()

                return send_json(
                    self, 201,
                    {
                        "message": "Order placed.",
                        "order_ids": [order_id]
                    }
                )

            return send_json(
                self, 404,
                {"error": "API endpoint not found."}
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
        (HOST, PORT),
        ShopHandler
    ).serve_forever()
