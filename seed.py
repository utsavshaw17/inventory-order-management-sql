import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "inventory.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_and_seed() -> None:
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    with get_connection() as conn:
        conn.executescript(schema_sql)

        existing = conn.execute("SELECT COUNT(*) FROM products;").fetchone()[0]
        if existing > 0:
            print("Database already seeded. Skipping duplicate insert.")
            return

        products = [
            ("SKU-101", "Wireless Mouse", "Electronics", 799.0, 25, 10),
            ("SKU-102", "Mechanical Keyboard", "Electronics", 2499.0, 12, 5),
            ("SKU-103", "USB-C Hub (6-in-1)", "Accessories", 1499.0, 8, 10),
            ("SKU-104", "Laptop Stand", "Accessories", 1199.0, 18, 8),
            ("SKU-105", "Noise-Cancelling Headphones", "Audio", 4999.0, 6, 5),
            ("SKU-106", "Desk LED Lamp", "Lighting", 899.0, 30, 10),
        ]
        conn.executemany(
            """
            INSERT INTO products (sku, name, category, unit_price, stock_qty, reorder_lvl)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            products,
        )

        customers = [
            ("Aarav Sen", "aarav.sen@example.com", "Kolkata"),
            ("Priya Das", "priya.das@example.com", "Howrah"),
            ("Rohan Mehta", "rohan.mehta@example.com", "Bengaluru"),
            ("Sneha Roy", "sneha.roy@example.com", "Kolkata"),
        ]
        conn.executemany(
            "INSERT INTO customers (full_name, email, city) VALUES (?, ?, ?);",
            customers,
        )

        # Seed initial restock log
        conn.execute(
            """
            INSERT INTO stock_movements (product_id, change_qty, reason)
            SELECT product_id, stock_qty, 'RESTOCK' FROM products;
            """
        )

        # Seed 3 historical completed orders for sales analytics
        sample_orders = [
            (1, "2026-10-12 11:30:00", [(1, 2, 799.0), (4, 1, 1199.0)]),
            (2, "2026-11-04 16:15:00", [(2, 1, 2499.0), (3, 2, 1499.0)]),
            (4, "2026-11-22 14:05:00", [(5, 1, 4999.0), (1, 1, 799.0)]),
        ]

        for customer_id, order_date, items in sample_orders:
            total = sum(qty * price for _, qty, price in items)
            cur = conn.execute(
                """
                INSERT INTO orders (customer_id, order_date, status, total_amount)
                VALUES (?, ?, 'COMPLETED', ?);
                """,
                (customer_id, order_date, total),
            )
            order_id = cur.lastrowid

            for product_id, qty, price in items:
                conn.execute(
                    """
                    INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                    VALUES (?, ?, ?, ?);
                    """,
                    (order_id, product_id, qty, price),
                )
                conn.execute(
                    "UPDATE products SET stock_qty = stock_qty - ? WHERE product_id = ?;",
                    (qty, product_id),
                )
                conn.execute(
                    """
                    INSERT INTO stock_movements (product_id, change_qty, reason, reference_id)
                    VALUES (?, ?, 'SALE', ?);
                    """,
                    (product_id, -qty, order_id),
                )

        print("Database initialized and seeded successfully.")


if __name__ == "__main__":
    init_and_seed()