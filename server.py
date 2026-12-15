"""
@arzbkv shop — simple Python backend for a Grade 10 project.
Run: python3 server.py
Then open: http://127.0.0.1:8000
Uses only Python's standard library (no pip installation required).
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
    schema = (ROOT / "database.sql").read_text(encoding="utf-8")
    with connect_db() as connection:
        connection.executescript(schema)
        count = connection.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            connection.executemany(
                """INSERT INTO products (name, description, price, category, stock, image_url, tag)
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
            raise ValueError("Request is too large.")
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
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000)
    return salt.hex() + ":" + digest.hex()

class ShopHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/products":
            with connect_db() as db:
                rows = db.execute(
                    "SELECT id, name, description, price, category, stock, image_url, tag FROM products ORDER BY id"
                ).fetchall()
            return send_json(self, 200, {"products": [dict(row) for row in rows]})
        if path == "/api/health":
            return send_json(self, 200, {"status": "ok", "database": DB_PATH.name})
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
                    return send_json(self, 400, {"error": "Name must contain 2–80 characters."})
                if "@" not in email or len(email) > 120:
                    return send_json(self, 400, {"error": "Enter a valid email address."})
                if len(password) < 8 or len(password) > 128:
                    return send_json(self, 400, {"error": "Password must contain 8–128 characters."})
                with connect_db() as db:
                    try:
                        cursor = db.execute(
                            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                            (name, email, password_hash(password)),
                        )
                    except sqlite3.IntegrityError:
                        return send_json(self, 409, {"error": "An account with this email already exists."})
                    user_id = cursor.lastrowid
                return send_json(self, 201, {"user": {"id": user_id, "name": name, "email": email}})

            if path == "/api/orders":
                user_id = int(data.get("user_id", 0))
                items = data.get("items", [])
                if not isinstance(items, list) or not items:
                    return send_json(self, 400, {"error": "Your order is empty."})
                order_ids = []
                with connect_db() as db:
                    if not db.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone():
                        return send_json(self, 404, {"error": "Account not found. Please register again."})
                    for item in items:
                        product_id = int(item.get("product_id", 0))
                        quantity = int(item.get("quantity", 0))
                        if quantity < 1 or quantity > 20:
                            return send_json(self, 400, {"error": "Each item quantity must be between 1 and 20."})
                        product = db.execute("SELECT id, stock FROM products WHERE id = ?", (product_id,)).fetchone()
                        if not product:
                            return send_json(self, 404, {"error": "A product in your bag no longer exists."})
                        if product["stock"] < quantity:
                            return send_json(self, 409, {"error": "Not enough stock for one of the selected products."})
                        cursor = db.execute(
                            "INSERT INTO orders (user_id, product_id, quantity) VALUES (?, ?, ?)",
                            (user_id, product_id, quantity),
                        )
                        db.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (quantity, product_id))
                        order_ids.append(cursor.lastrowid)
                return send_json(self, 201, {"message": "Order placed.", "order_ids": order_ids})
            return send_json(self, 404, {"error": "API endpoint not found."})
        except (ValueError, TypeError):
            return send_json(self, 400, {"error": "Please check the information and try again."})
        except sqlite3.Error:
            return send_json(self, 500, {"error": "The database could not complete this request."})

    def log_message(self, format, *args):
        # Keep the terminal output short and readable for a beginner.
        print("%s - %s" % (self.log_date_time_string(), format % args))

if __name__ == "__main__":
    initialize_database()
    print(f"@arzbkv shop is running at http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop the server.")
    ThreadingHTTPServer((HOST, PORT), ShopHandler).serve_forever()
