import mysql.connector


def connect_db(use_db=True):
    try:
        config = {
            "host": "localhost",
            "user": "root",
            "password": "",
            "port": 3306
        }
        if use_db:
            config["database"] = "fastfood_db"

        return mysql.connector.connect(**config)
    except mysql.connector.Error as error:
        print("Database connection failed:", error)
        return None


def init_db():
    """Automatically creates or updates the database, tables, and sample menu."""
    conn = connect_db(use_db=False)
    if conn is None:
        return

    cursor = conn.cursor()
    cursor.execute("CREATE DATABASE IF NOT EXISTS fastfood_db")
    cursor.execute("USE fastfood_db")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS menu_items (
            id INT AUTO_INCREMENT PRIMARY KEY,
            item_name VARCHAR(100) NOT NULL,
            price DECIMAL(10, 2) NOT NULL,
            category VARCHAR(50) NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id INT AUTO_INCREMENT PRIMARY KEY,
            order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            total_amount DECIMAL(10, 2) NOT NULL
        )
    """)

    # Fix existing orders table if it used an older schema without order_id/total_amount
    cursor.execute("SHOW COLUMNS FROM orders LIKE 'order_id'")
    has_order_id = cursor.fetchone() is not None
    cursor.execute("SHOW COLUMNS FROM orders LIKE 'total_amount'")
    has_total_amount = cursor.fetchone() is not None

    if not (has_order_id and has_total_amount):
        cursor.execute("DROP TABLE IF EXISTS order_items")
        cursor.execute("DROP TABLE orders")
        cursor.execute("""
            CREATE TABLE orders (
                order_id INT AUTO_INCREMENT PRIMARY KEY,
                order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                total_amount DECIMAL(10, 2) NOT NULL
            )
        """)

    # Recreate order_items cleanly without strict FK type clashes
    cursor.execute("DROP TABLE IF EXISTS order_items")
    cursor.execute("""
        CREATE TABLE order_items (
            id INT AUTO_INCREMENT PRIMARY KEY,
            order_id INT NOT NULL,
            menu_item_id INT NOT NULL,
            quantity INT NOT NULL,
            subtotal DECIMAL(10, 2) NOT NULL
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM menu_items")
    if cursor.fetchone()[0] == 0:
        sample_menu = [
            ('Classic Cheeseburger', 85.00, 'Burgers'),
            ('Double Bacon Burger', 145.00, 'Burgers'),
            ('Spicy Chicken Sandwich', 110.00, 'Burgers'),
            ('1-pc Fried Chicken w/ Rice', 99.00, 'Chicken'),
            ('2-pc Fried Chicken w/ Rice', 165.00, 'Chicken'),
            ('Regular Fries', 45.00, 'Sides'),
            ('Large Cheesy Fries', 75.00, 'Sides'),
            ('Iced Tea (Regular)', 35.00, 'Drinks'),
            ('Cola (Large)', 50.00, 'Drinks'),
            ('Chocolate Sundae', 40.00, 'Desserts')
        ]
        cursor.executemany(
            "INSERT INTO menu_items (item_name, price, category) VALUES (%s, %s, %s)",
            sample_menu
        )

    conn.commit()
    cursor.close()
    conn.close()


def get_menu_items(category="All"):
    connection = connect_db()
    if connection is None:
        return []

    cursor = connection.cursor()
    if category == "All":
        cursor.execute("SELECT id, item_name, price, category FROM menu_items")
    else:
        cursor.execute(
            "SELECT id, item_name, price, category FROM menu_items WHERE category = %s",
            (category,)
        )

    items = cursor.fetchall()
    cursor.close()
    connection.close()
    return items


def save_order(cart_items, total_amount):
    connection = connect_db()
    if connection is None:
        return None

    try:
        cursor = connection.cursor()
        cursor.execute("INSERT INTO orders (total_amount) VALUES (%s)", (total_amount,))
        order_id = cursor.lastrowid

        for item_id, details in cart_items.items():
            subtotal = details["price"] * details["qty"]
            cursor.execute(
                """
                INSERT INTO order_items (order_id, menu_item_id, quantity, subtotal)
                VALUES (%s, %s, %s, %s)
                """,
                (order_id, item_id, details["qty"], subtotal)
            )

        connection.commit()
        cursor.close()
        connection.close()
        return order_id

    except mysql.connector.Error as error:
        print("Failed to save order:", error)
        connection.rollback()
        connection.close()
        return None