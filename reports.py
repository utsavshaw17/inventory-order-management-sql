import sqlite3
from typing import List
from seed import get_connection


def top_selling_products(limit: int = 5) -> List[sqlite3.Row]:
    """Returns top products ranked by total revenue across completed orders."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(
            """
            SELECT
                p.sku,
                p.name,
                p.category,
                SUM(oi.quantity) AS units_sold,
                ROUND(SUM(oi.quantity * oi.unit_price), 2) AS total_revenue
            FROM order_items oi
            INNER JOIN orders o ON o.order_id = oi.order_id
            INNER JOIN products p ON p.product_id = oi.product_id
            WHERE o.status = 'COMPLETED'
            GROUP BY p.product_id, p.sku, p.name, p.category
            ORDER BY total_revenue DESC
            LIMIT ?;
            """,
            (limit,),
        ).fetchall()
    finally:
        conn.close()


def low_stock_alerts() -> List[sqlite3.Row]:
    """Flags products at or below their reorder threshold."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(
            """
            SELECT
                product_id,
                sku,
                name,
                stock_qty,
                reorder_lvl,
                (reorder_lvl - stock_qty) AS deficit
            FROM products
            WHERE stock_qty <= reorder_lvl
            ORDER BY deficit DESC, stock_qty ASC;
            """
        ).fetchall()
    finally:
        conn.close()


def monthly_sales_summary() -> List[sqlite3.Row]:
    """Aggregates order volume and revenue by month."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(
            """
            SELECT
                strftime('%Y-%m', order_date) AS sales_month,
                COUNT(order_id) AS total_orders,
                ROUND(SUM(total_amount), 2) AS monthly_revenue,
                ROUND(AVG(total_amount), 2) AS avg_order_value
            FROM orders
            WHERE status = 'COMPLETED'
            GROUP BY sales_month
            ORDER BY sales_month DESC;
            """
        ).fetchall()
    finally:
        conn.close()


def customer_spend_leaderboard() -> List[sqlite3.Row]:
    """Ranks all customers by total spend (including 0-order customers via LEFT JOIN + CTE)."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(
            """
            WITH customer_totals AS (
                SELECT
                    c.customer_id,
                    c.full_name,
                    c.city,
                    COUNT(o.order_id) AS order_count,
                    COALESCE(ROUND(SUM(o.total_amount), 2), 0.0) AS total_spent
                FROM customers c
                LEFT JOIN orders o
                    ON o.customer_id = c.customer_id
                    AND o.status = 'COMPLETED'
                GROUP BY c.customer_id, c.full_name, c.city
            )
            SELECT
                customer_id,
                full_name,
                city,
                order_count,
                total_spent
            FROM customer_totals
            ORDER BY total_spent DESC, order_count DESC;
            """
        ).fetchall()
    finally:
        conn.close()


if __name__ == "__main__":
    print("--- Top-Selling Products ---")
    for row in top_selling_products():
        print(f"{row['sku']} | {row['name']}: {row['units_sold']} units | Rs. {row['total_revenue']}")

    print("\n--- Low-Stock Alerts ---")
    for row in low_stock_alerts():
        print(f"{row['sku']} | {row['name']}: stock={row['stock_qty']} (reorder={row['reorder_lvl']})")

    print("\n--- Monthly Sales Summary ---")
    for row in monthly_sales_summary():
        print(
            f"{row['sales_month']} | Orders: {row['total_orders']} "
            f"| Revenue: Rs. {row['monthly_revenue']} | AOV: Rs. {row['avg_order_value']}"
        )

    print("\n--- Customer Spend Leaderboard ---")
    for row in customer_spend_leaderboard():
        print(f"{row['full_name']} ({row['city']}): {row['order_count']} orders | Rs. {row['total_spent']}")