# @arzbkv shop — My Online Shop

**Student code:** ____________________  
**My shop sells:** Sports equipment

A modern, minimalist online shop for practical sports and football training equipment.

## 1. My files

| File | Part | What it does |
|---|---|---|
| `index.html` | Frontend | Main shop page: navigation, product collection, search, categories and shopping bag. |
| `css/style.css` | Frontend | Controls the colours, layout, typography, spacing and responsive design. |
| `js/shop-api.js` | Frontend | Loads products from the API, filters products, manages the shopping bag and sends registration/order requests. |
| `register.html` | Frontend | Shows the registration form for a new customer. |
| `server.py` | Backend | Runs the local web server, handles API requests, validates registration and saves orders. |
| `database.sql` | Database | Creates the products, users and orders tables and their relationships. |
| `shop.db` | Database | SQLite database file. It is created automatically when `server.py` first runs. |

### How to run the shop

1. Install Python 3 if it is not already installed.
2. Open Terminal in this project folder.
3. Run `python3 server.py`.
4. Open `http://127.0.0.1:8000` in your browser.
5. The server creates `shop.db` and inserts the sample sports products the first time it runs.

## 2. Diagram

The diagram should show these parts and four labelled arrows:

- **Frontend:** `index.html`, `css/style.css`, `js/shop-api.js`, `register.html`
- **Backend:** `server.py`
- **Database:** `database.sql`, `shop.db`
- **Arrows:** Frontend → Backend: request; Backend → Database: SQL query; Database → Backend: rows; Backend → Frontend: response.

The file `images/diagram.png` is a prepared draft diagram to help recreate the required diagram in Excalidraw. The assignment asks for an Excalidraw diagram screenshot, so replace this draft with your own screenshot from Excalidraw before submitting.

**My diagram in words:** The frontend sends a request when a customer opens the shop, registers or places an order. The backend receives the request and uses SQL to read or change information in the database. The database returns the requested rows, and the backend sends a response to the frontend.

## 3. Database

The database has three tables:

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
  product_id integer [ref: > products.id]
  quantity integer
  order_date text
}
```

`images/database.png` is a prepared database relationship diagram to help recreate the three tables in dbdiagram.io. The assignment asks for a dbdiagram.io screenshot, so replace this draft with your own screenshot from dbdiagram.io before submitting.

### 1. What does each table store?

- **products** stores the sports equipment sold in my shop, including its name, description, price, category, available stock and image.
- **users** stores customer account details: name, unique email, password hash and registration date.
- **orders** stores which user bought which product, how many units they ordered and the order date.

### 2. What is a primary key? Give an example from your tables.

A primary key is a column that gives every row a unique identity. For example, `products.id` identifies each product, and `users.id` identifies each customer. Two products cannot have the same product ID.

### 3. How does the table orders connect users and products?

The `orders` table contains `user_id` and `product_id`. `user_id` refers to `users.id`, while `product_id` refers to `products.id`. These foreign keys show which customer bought which product. The `quantity` column stores how many units were ordered.

## 4. SQL queries

| Task | SQL query |
|---|---|
| Show all products | `SELECT * FROM products;` |
| Show products cheaper than $30 | `SELECT * FROM products WHERE price < 30;` |
| Show products from cheap to expensive | `SELECT * FROM products ORDER BY price ASC;` |
| Add a new user | `INSERT INTO users (name, email, password_hash) VALUES ('Alex Smith', 'alex@example.com', 'sample_hash');` |
| Show all orders of user 1 | `SELECT * FROM orders WHERE user_id = 1;` |

The `sample_hash` in the example is placeholder text for demonstrating SQL only. The actual Python backend stores a password hash, not a plain-text password.

## 5. In my words

### 1. What does the frontend of my shop do?

The frontend is the part of my shop that customers see and use. It displays sports products, their pictures and prices. Customers can search and filter products, add them to the shopping bag, change quantities and open the registration page.

### 2. What does the backend of my shop do?

The backend is the part that works behind the website. My `server.py` receives requests from the frontend, checks the information, communicates with the database and sends a response. For example, it creates a customer account or saves an order.

### 3. Why does my shop need a database?

My shop needs a database to store information permanently. It stores the products, customer accounts and orders. Without a database, the shop would not have a reliable place to keep this information after the program stops.

### 4. What happens when a user clicks "Register"? Write the steps.

1. The customer fills in their name, email and password on `register.html`.
2. JavaScript in `js/shop-api.js` sends this information to the backend using a request.
3. `server.py` checks that the information is valid.
4. The backend creates a password hash and sends an SQL `INSERT` command to the `users` table.
5. The database saves the new user and returns the new user ID.
6. The backend sends a success response to the frontend, and the customer sees a welcome message.

### 5. What was the most difficult part? How did I solve it?

The most difficult part was understanding how the frontend, backend and database communicate. I solved it by separating the project into three parts and testing them one by one. First, I checked that the frontend could load products, then I tested registration and finally I tested how orders are saved in the database.

---

## Extra feature

My extra feature is the shopping bag. A customer can add products, increase or decrease quantities and see the subtotal before placing an order. The bag is saved in the browser's local storage, so it remains after refreshing the page.

## Important project notes

- The shop is a classroom demonstration, not a real commercial store.
- Product photos are loaded from Unsplash, so an internet connection is needed for those photos.
- Customer passwords are hashed by the backend before storage.
- The simple demonstration stores one row in `orders` for each product in an order.
- The assignment requires at least five GitHub commits with clear messages. Suggested commit sequence:
  1. `Create shop homepage structure`
  2. `Add responsive premium shop styling`
  3. `Add product catalogue and shopping bag`
  4. `Create registration and Python API`
  5. `Add SQLite database and project README`
