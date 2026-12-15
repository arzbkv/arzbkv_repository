# @arzbkv shop — My Online Shop

**Student code:** ____________________  
**My shop sells:** Sports equipment

A modern, minimalist online shop for practical sports and football training equipment.

## 1. My files

| File | Part | What it does |
|---|---|---|
| `index.html` | Frontend | Main shop page: navigation, product collection, search, categories and shopping bag. |
| `css/style.css` | Frontend | Controls colours, layout, typography, spacing and responsive design. |
| `js/shop-api.js` | Frontend | Loads products from the API, filters products, manages the shopping bag and sends registration/order requests. |
| `register.html` | Frontend | Shows the registration form for a new customer. |
| `server.py` | Backend | Runs the local web server, handles API requests, validates registration and processes orders. |
| `database.sql` | Database | Creates the five database tables and their relationships. |
| `shop.db` | Database | SQLite database file containing products, users, orders and other records. It is initialized automatically by `server.py`. |
| `database.png` | Documentation | Shows the five database tables and their relationships. |
| `diagram.png` | Documentation | Separate project diagram. |

### How to run the shop

1. Install Python 3 if it is not already installed.
2. Open Terminal in the project folder.
3. Run `python3 server.py`.
4. Open `http://127.0.0.1:8000` in your browser.
5. The server initializes the database and inserts sample sports products if the products table is empty.

## 2. Project architecture diagram

The architecture diagram should show these parts and four labelled arrows:

- **Frontend:** `index.html`, `css/style.css`, `js/shop-api.js`, `register.html`
- **Backend:** `server.py`
- **Database:** `database.sql`, `shop.db`

**Arrows:**
- Frontend → Backend: Request
- Backend → Database: SQL query
- Database → Backend: Rows / results
- Backend → Frontend: Response

**My diagram in words:** The frontend sends a request when a customer opens the shop, registers or places an order. The backend receives the request and uses SQL to read or change information in the database. The database returns the requested results, and the backend sends a response to the frontend.

## 3. Database

My database contains five tables:

1. `products`
2. `users`
3. `orders`
4. `order_items`
5. `admins`

### Database structure

```sql
Table products {
  id integer [primary key]
  name text
  description text
  price real
  category text
  stock integer
  image_url text
  tag text
}

Table users {
  id integer [primary key]
  name text
  email text [unique]
  password_hash text
  created_at text
}

Table orders {
  id integer [primary key]
  user_id integer [ref: > users.id]
  status text
  order_date text
}

Table order_items {
  id integer [primary key]
  order_id integer [ref: > orders.id]
  product_id integer [ref: > products.id]
  quantity integer
  unit_price real
}

Table admins {
  id integer [primary key]
  username text [unique]
  password_hash text
  created_at text
}
```

### 1. What does each table store?

- **products:** Stores the sports equipment sold in my shop, including its name, description, price, category, available stock and image.
- **users:** Stores customer account details, including name, unique email, password hash and registration date.
- **orders:** Stores each order, the customer who placed it, its status and order date.
- **order_items:** Stores the products included in each order, their quantities and their prices at the time of purchase.
- **admins:** Stores administrator account information, including username and password hash. The current project does not yet include an administrator login interface.

### 2. What is a primary key? Give an example from your tables.

A primary key is a column that gives every row a unique identity. For example, `products.id` identifies each product, while `users.id` identifies each customer.

### 3. What is a foreign key?

A foreign key is a column that connects one table to another table. For example, `orders.user_id` refers to `users.id`. It helps the database connect an order to the customer who placed it.

### 4. How do the tables connect?

- One user can place many orders.
- One order can contain many order items.
- One product can appear in many order items.
- The `admins` table is currently independent and has no foreign-key relationship.

The `order_items` table connects products and orders. This allows one order to contain multiple products.

## 4. SQL queries

| Task | SQL query |
|---|---|
| Show all products | `SELECT * FROM products;` |
| Show products cheaper than $30 | `SELECT * FROM products WHERE price < 30;` |
| Show products from cheap to expensive | `SELECT * FROM products ORDER BY price ASC;` |
| Show all customers | `SELECT * FROM users;` |
| Show all orders | `SELECT * FROM orders;` |
| Show products in each order | `SELECT * FROM order_items;` |
| Show all orders of user 1 | `SELECT * FROM orders WHERE user_id = 1;` |
| Count all products | `SELECT COUNT(*) FROM products;` |

The `sample_hash` in any example is placeholder text. The actual Python backend stores a password hash, not a plain-text password.

## 5. In my words

### 1. What does the frontend of my shop do?

The frontend is the part of my shop that customers see and use. It displays sports products, their pictures and prices. Customers can search and filter products, add them to the shopping bag, change quantities and open the registration page.

### 2. What does the backend of my shop do?

The backend is the part that works behind the website. My `server.py` receives requests from the frontend, checks the information, communicates with the database and sends a response. For example, it creates a customer account or saves an order.

### 3. Why does my shop need a database?

My shop needs a database to store information permanently. It stores products, customer accounts, orders, order items and administrator account information. Without a database, the shop would not have a reliable place to keep this information after the program stops.

### 4. What happens when a user clicks "Register"?

1. The customer fills in their name, email and password on `register.html`.
2. JavaScript in `js/shop-api.js` sends this information to the backend.
3. `server.py` checks that the information meets the validation rules.
4. The backend creates a password hash and sends an SQL `INSERT` command to the `users` table.
5. The database saves the new user and returns the new user ID.
6. The backend sends a success response to the frontend, and the customer sees a welcome message.

### 5. What happens when a customer places an order?

1. The customer adds products to the shopping bag.
2. The frontend sends the customer ID and selected products to the backend.
3. The backend checks whether the customer exists and whether enough stock is available.
4. A new record is created in the `orders` table.
5. The products and quantities are saved in the `order_items` table.
6. The product stock is updated.
7. The backend sends a confirmation response to the frontend.

### 6. What was the most difficult part? How did I solve it?

The most difficult part was understanding how the frontend, backend and database communicate. I solved it by separating the project into three parts and testing them one by one. First, I checked that the frontend could load products, then I tested registration and finally I tested how orders are saved in the database.

---

## 6. Extra feature

My extra feature is the shopping bag. A customer can add products, increase or decrease quantities and see the subtotal before placing an order. The bag is saved in the browser's local storage, so it remains after refreshing the page.

## 7. Important project notes

- The shop is a classroom demonstration, not a real commercial store.
- Product photos are loaded from Unsplash, so an internet connection is needed for those photos.
- Customer passwords are hashed by the backend before storage.
- The database uses five tables connected through primary and foreign keys.
- The shopping bag is stored in browser local storage.
- The current registration system checks the email's format but does not verify that the email inbox exists.
- The administrator table exists, but a complete administrator dashboard has not been implemented.
- The assignment requires at least five GitHub commits with clear messages.

### Suggested commit sequence

1. `Create shop homepage structure`
2. `Add responsive premium shop styling`
3. `Add product catalogue and shopping bag`
4. `Create registration and Python API`
5. `Add SQLite database and project README`
6. `Upgrade database to five-table structure`
7. `Update database relationship diagram`
