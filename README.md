# @arzbkv shop  My Online Shop

**Student code:** ____________________  
**My shop sells:** Sports equipment

A modern, minimalist online shop for practical sports and football training equipment.

## 1. Project files

| File | Part | What it does |
|---|---|---|
| `index.html` | Frontend | Main shop page with navigation, products, search, categories and shopping bag. |
| `css/style.css` | Frontend | Controls colours, layout, typography and responsive design. |
| `js/shop-api.js` | Frontend | Loads products, filters products, manages the shopping bag and sends API requests. |
| `register.html` | Frontend | Registration form for new customers. |
| `server.py` | Backend | Runs the local server, handles API requests and communicates with the database. |
| `database.sql` | Database | Creates the five database tables and their relationships. |
| `shop.db` | Database | SQLite database containing the shop's data. Created automatically. |
| `database.png` | Diagram | Database relationship diagram. |
| `diagram.png` | Diagram | Project architecture diagram. |

## 2. How to run the shop

1. Install Python 3.
2. Open Terminal in the project folder.
3. Run `python3 server.py`.
4. Open `http://127.0.0.1:8000` in your browser.
5. The server initializes the database and adds sample products if the products table is empty.

## 3. Database design

My database contains five tables:

### Table 1  products

Stores the sports equipment available in the shop.

- `id`  primary key
- `name`  product name
- `description`  product description
- `price`  product price
- `category`  product category
- `stock`  available quantity
- `image_url`  product image
- `tag`  product label

### Table 2  users

Stores customer account information.

- `id`  primary key
- `name`  customer's name
- `email`  unique email address
- `password_hash`  hashed password
- `created_at`  registration date

### Table 3  orders

Stores the main information about each order.

- `id`  primary key
- `user_id`  foreign key referencing `users.id`
- `status`  order status
- `order_date`  date of the order

### Table 4  order_items

Stores the individual products included in each order.

- `id`  primary key
- `order_id`  foreign key referencing `orders.id`
- `product_id`  foreign key referencing `products.id`
- `quantity`  number of units ordered
- `unit_price`  product price when the order was placed

### Table 5  admins

Stores administrator account information.

- `id`  primary key
- `username`  unique administrator username
- `password_hash`  hashed password
- `created_at`  creation date

**Note:** The admins table stores administrator account data. The project does not currently include a complete administrator login or dashboard.

## 4. Database relationships

- One user can have many orders.
- One order can contain many order items.
- One product can appear in many order items.
- The `order_items` table connects products with orders.

This structure allows one order to contain several different products.

## 5. SQL queries

| Task | SQL query |
|---|---|
| Show all products | `SELECT * FROM products;` |
| Show products cheaper than $30 | `SELECT * FROM products WHERE price < 30;` |
| Sort products by price | `SELECT * FROM products ORDER BY price ASC;` |
| Show all customers | `SELECT * FROM users;` |
| Show all orders | `SELECT * FROM orders;` |
| Show all items in an order | `SELECT * FROM order_items WHERE order_id = 1;` |
| Show orders belonging to user 1 | `SELECT * FROM orders WHERE user_id = 1;` |

### Example: Show the products in each order

```sql
SELECT
    orders.id AS order_id,
    users.name AS customer,
    products.name AS product,
    order_items.quantity,
    order_items.unit_price
FROM orders
JOIN users ON orders.user_id = users.id
JOIN order_items ON orders.id = order_items.order_id
JOIN products ON order_items.product_id = products.id;
```

## 6. Understanding the project

### 1. What does the frontend do?

The frontend is the part of the shop that customers see and use. It displays products, pictures and prices. Customers can search and filter products, add items to their shopping bag and register an account.

### 2. What does the backend do?

The backend works behind the website. My `server.py` receives requests from the frontend, validates information, communicates with the database and sends responses.

### 3. Why does the shop need a database?

The database stores information permanently, including products, customer accounts and orders. It allows the shop to keep information even after the server stops.

### 4. What happens when a customer registers?

1. The customer enters their name, email and password.
2. JavaScript sends the information to the backend.
3. The backend validates the information.
4. The password is hashed.
5. The backend inserts the new customer into the `users` table.
6. The database saves the account and returns its ID.
7. The frontend displays a welcome message.

### 5. What happens when a customer places an order?

1. The customer adds products to the shopping bag.
2. The frontend sends the order information to the backend.
3. The backend checks the customer account and product availability.
4. A new record is created in the `orders` table.
5. Each purchased product is saved in `order_items`.
6. Product stock is updated.
7. The backend sends a confirmation to the frontend.

### 6. What was the most difficult part?

The most difficult part was understanding how the frontend, backend and database communicate. I solved this by separating the project into three parts and testing them individually. I tested product loading, registration and order placement.

## 7. Extra feature  Shopping bag

My extra feature is the shopping bag. Customers can add products, increase or decrease quantities and see the subtotal before placing an order.

The shopping bag is saved in the browser's local storage, so its contents remain after refreshing the page.

## 8. Important project notes

- This is a classroom demonstration, not a commercial online store.
- Product photos are loaded from Unsplash and require an internet connection.
- Customer passwords are hashed before being stored.
- The database uses five tables.
- The project uses Python's standard library and SQLite.
- The administrator table exists, but an administrator dashboard has not been implemented.
