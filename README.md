# Small-Business Inventory & Order Management System

A lightweight **Python and SQLite** application for managing product catalogs, stock movements, transaction-safe customer orders, and SQL-based sales analytics.

## Database Design (3NF Normalized Schema)
- **`products`**: Stores SKU, pricing, live `stock_qty`, and `reorder_lvl` with database-level `CHECK (stock_qty >= 0)` guardrails.
- **`customers`**: Customer profiles with unique email constraints.
- **`orders`** & **`order_items`**: Separates order headers from line items, preserving historical `unit_price` at the time of sale.
- **`stock_movements`**: Immutable audit log tracking every `RESTOCK`, `SALE`, `ADJUSTMENT`, and `RETURN`.

## Key Features
- **Transaction-Safe Orders:** Order creation, line-item insertion, stock deduction, and audit logging execute atomically (`COMMIT` / `ROLLBACK`), preventing negative inventory or partial writes.
- **SQL Analytics (`reports.py`):**
  - Top-selling products by revenue (`INNER JOIN`, `GROUP BY`)
  - Low-stock reorder alerts
  - Monthly revenue and Average Order Value (`strftime`, aggregations)
  - Customer spend leaderboard including zero-order customers (`LEFT JOIN`, `COALESCE`, CTE)
- **Parameterized Queries:** All database operations use `?` placeholders to prevent SQL injection.

## How to Run
```bash
python seed.py    # Creates and seeds inventory.db
python main.py    # Launches the interactive CLI menu
