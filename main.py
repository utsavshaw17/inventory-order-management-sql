from seed import init_and_seed
from inventory_service import list_products, add_product, restock_product, place_order
from reports import (
    top_selling_products,
    low_stock_alerts,
    monthly_sales_summary,
    customer_spend_leaderboard,
)


def print_products() -> None:
    print("\n--- Current Product Catalog ---")
    for p in list_products():
        print(
            f"[{p['product_id']}] {p['sku']} | {p['name']} ({p['category']}) "
            f"| Rs. {p['unit_price']:.2f} | Stock: {p['stock_qty']} (Reorder <= {p['reorder_lvl']})"
        )


def handle_add_product() -> None:
    sku = input("SKU (e.g., SKU-107): ").strip()
    name = input("Product Name: ").strip()
    category = input("Category: ").strip()
    price = float(input("Unit Price (Rs.): "))
    stock = int(input("Initial Stock Qty: "))
    reorder = int(input("Reorder Level: "))
    pid = add_product(sku, name, category, price, stock, reorder)
    print(f"Product added successfully (ID: {pid}).")


def handle_restock() -> None:
    print_products()
    pid = int(input("\nEnter Product ID to restock: "))
    qty = int(input("Quantity to add: "))
    restock_product(pid, qty)
    print("Stock updated and logged in stock_movements.")


def handle_place_order() -> None:
    print_products()
    cid = int(input("\nEnter Customer ID (1-4 for seeded customers): "))
    pid = int(input("Enter Product ID to buy: "))
    qty = int(input("Quantity: "))
    order_id = place_order(cid, [(pid, qty)])
    print(f"Order #{order_id} completed atomically.")


def print_reports() -> None:
    print("\n=== Top-Selling Products ===")
    for r in top_selling_products():
        print(f"{r['sku']} | {r['name']}: {r['units_sold']} units | Rs. {r['total_revenue']:.2f}")

    print("\n=== Low-Stock Alerts ===")
    alerts = low_stock_alerts()
    if not alerts:
        print("All items are above reorder levels.")
    for r in alerts:
        print(f"{r['sku']} | {r['name']}: stock={r['stock_qty']} (reorder={r['reorder_lvl']})")

    print("\n=== Monthly Sales Summary ===")
    for r in monthly_sales_summary():
        print(
            f"{r['sales_month']} | Orders: {r['total_orders']} "
            f"| Revenue: Rs. {r['monthly_revenue']:.2f} | AOV: Rs. {r['avg_order_value']:.2f}"
        )

    print("\n=== Customer Spend Leaderboard ===")
    for r in customer_spend_leaderboard():
        print(f"{r['full_name']} ({r['city']}): {r['order_count']} orders | Rs. {r['total_spent']:.2f}")


def main() -> None:
    init_and_seed()
    while True:
        print("\n=== Inventory & Order Management CLI ===")
        print("1. View Products")
        print("2. Add New Product")
        print("3. Restock Product")
        print("4. Place Customer Order (Transaction-Safe)")
        print("5. View SQL Sales & Inventory Reports")
        print("0. Exit")

        choice = input("Select an option: ").strip()
        try:
            if choice == "1":
                print_products()
            elif choice == "2":
                handle_add_product()
            elif choice == "3":
                handle_restock()
            elif choice == "4":
                handle_place_order()
            elif choice == "5":
                print_reports()
            elif choice == "0":
                print("Exiting.")
                break
            else:
                print("Invalid option. Choose 0-5.")
        except Exception as exc:
            print(f"Error: {exc}")


if __name__ == "__main__":
    main()