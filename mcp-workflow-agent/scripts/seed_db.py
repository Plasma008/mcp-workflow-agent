"""Create data/shop.db with a deterministic demo dataset (customers, products, orders)."""
from __future__ import annotations

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "data" / "shop.db"

FIRST = ["Ava", "Liam", "Noah", "Mia", "Zoe", "Ethan", "Ivy", "Leo", "Nina", "Omar",
         "Priya", "Raj", "Sara", "Tom", "Uma", "Vik", "Wen", "Yara", "Zane", "Hana"]
LAST = ["Shah", "Patel", "Kim", "Lopez", "Nguyen", "Brown", "Rossi", "Khan", "Silva", "Meyer"]
PRODUCTS = [
    ("Laptop Pro 14", "electronics", 1299.00), ("Wireless Mouse", "electronics", 29.00),
    ("Mechanical Keyboard", "electronics", 119.00), ("4K Monitor", "electronics", 449.00),
    ("Noise-Cancelling Headphones", "electronics", 249.00), ("Standing Desk", "furniture", 599.00),
    ("Ergonomic Chair", "furniture", 379.00), ("Desk Lamp", "furniture", 45.00),
    ("Notebook Pack", "stationery", 12.00), ("Fountain Pen", "stationery", 38.00),
    ("Backpack", "accessories", 89.00), ("Water Bottle", "accessories", 22.00),
]
STATUSES = ["placed", "shipped", "delivered", "delivered", "delivered", "refunded", "cancelled"]


def main() -> None:
    rng = random.Random(42)
    DB.parent.mkdir(parents=True, exist_ok=True)
    DB.unlink(missing_ok=True)
    conn = sqlite3.connect(DB)
    conn.executescript(
        """
        CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, email TEXT, tier TEXT);
        CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, order_date TEXT, status TEXT, total REAL);
        CREATE TABLE order_items (order_id INTEGER, product_id INTEGER, quantity INTEGER, unit_price REAL);
        """
    )
    for i in range(1, 41):
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        conn.execute("INSERT INTO customers VALUES (?,?,?,?)",
                     (i, name, f"user{i}@example.com", rng.choice(["bronze", "bronze", "silver", "gold"])))
    for i, (name, cat, price) in enumerate(PRODUCTS, 1):
        conn.execute("INSERT INTO products VALUES (?,?,?,?)", (i, name, cat, price))
    start = date(2026, 1, 1)
    for oid in range(1, 201):
        items = rng.sample(range(1, len(PRODUCTS) + 1), rng.randint(1, 3))
        total = 0.0
        for pid in items:
            qty = rng.randint(1, 3)
            price = PRODUCTS[pid - 1][2]
            total += qty * price
            conn.execute("INSERT INTO order_items VALUES (?,?,?,?)", (oid, pid, qty, price))
        conn.execute("INSERT INTO orders VALUES (?,?,?,?,?)",
                     (oid, rng.randint(1, 40), (start + timedelta(days=rng.randint(0, 180))).isoformat(),
                      rng.choice(STATUSES), round(total, 2)))
    conn.commit()
    conn.close()
    print(f"Seeded {DB}")


if __name__ == "__main__":
    main()
