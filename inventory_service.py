import sqlite3
from typing import List, Tuple
from seed import get_connection


def list_products() -> List[sqlite3.Row]:
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT product_id, sku, name, category, unit_price, stock_qty, reorder_lvl
            FROM products
            ORDER BY product_id;
            """
        ).fetchall()
        return rows
    finally:
        conn.close()


def add_product(
    sku: str,
    name: str,
    category: str,
    unit_price: float,
    stock_qty: int,
    reorder_lvl: int = 10,
) -> int:
    if unit_price < 0 or stock_qty < 0 or reorder_lvl < 0:
        raise ValueError("Price, stock quantity, and reorder level must be non-negative.")

    conn = get_connection()
    try:
        cur = conn.execute(
            """
            INSERT INTO products (sku, name, category, unit_price, stock_qty, reorder_lvl)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (sku.strip(), name.strip(), category.strip(), unit_price, stock_qty, reorder_lvl),
        )
        product_id = cur.lastrowid

        if stock_qty > 0:
            conn.execute(
                """
                INSERT INTO stock_movements (product_id, change_qty, reason)
                VALUES (?, ?, 'RESTOCK');
                """,
                (product_id, stock_qty),
            )

        conn.commit()
        return product_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def restock_product(product_id: int, qty: int) -> None:
    if qty <= 0:
        raise ValueError("Restock quantity must be greater than zero.")

    conn = get_connection()
    try:
        cur = conn.execute(
            "UPDATE products SET stock_qty = stock_qty + ? WHERE product_id = ?;",
            (qty, product_id),
        )
        if cur.rowcount == 0:
            raise ValueError(f"Product ID {product_id} not found.")

        conn.execute(
            """
            INSERT INTO stock_movements (product_id, change_qty, reason)
            VALUES (?, ?, 'RESTOCK');
            """,
            (product_id, qty),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def place_order(customer_id: int, items: List[Tuple[int, int]]) -> int:
    """
    Places an order atomically.
    items: list of (product_id, quantity) tuples.
    Rolls back the entire order if any product is missing or lacks stock.
    """
    if not items:
        raise ValueError("Order must contain at least one item.")

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    try:
        customer = conn.execute(
            "SELECT customer_id FROM customers WHERE customer_id = ?;",
            (customer_id,),
        ).fetchone()
        if not customer:
            raise ValueError(f"Customer ID {customer_id} not found.")

        validated_items = []
        total_amount = 0.0

        for product_id, qty in items:
            if qty <= 0:
                raise ValueError("Order quantity must be greater than zero.")

            product = conn.execute(
                "SELECT name, unit_price, stock_qty FROM products WHERE product_id = ?;",
                (product_id,),
            ).fetchone()
            if not product:
                raise ValueError(f"Product ID {product_id} not found.")
            if product["stock_qty"] < qty:
                raise ValueError(
                    f"Insufficient stock for '{product['name']}' "
                    f"(requested {qty}, available {product['stock_qty']})."
                )

            validated_items.append((product_id, qty, product["unit_price"]))
            total_amount += qty * product["unit_price"]

        cur = conn.execute(
            """
            INSERT INTO orders (customer_id, status, total_amount)
            VALUES (?, 'COMPLETED', ?);
            """,
            (customer_id, total_amount),
        )
        order_id = cur.lastrowid

        for product_id, qty, unit_price in validated_items:
            conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                VALUES (?, ?, ?, ?);
                """,
                (order_id, product_id, qty, unit_price),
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

        conn.commit()
        return order_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    print(f"Loaded {len(list_products())} products from inventory.db.")
    try:
        # Test rollback safety by requesting impossible stock
        place_order(customer_id=1, items=[(1, 99999)])
    except ValueError as err:
        print(f"Rollback test passed -> {err}")