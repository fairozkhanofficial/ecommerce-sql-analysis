# Builds ecommerce.db and fills it with sample data.
# Standard library only. The random seed is fixed so anyone who runs this
# gets exactly the same database I analyzed.

import random
import sqlite3
from datetime import date, timedelta

random.seed(42)

FIRST = ["Aarav", "Vivaan", "Aditya", "Arjun", "Sai", "Ishaan", "Rohan", "Kabir",
         "Ananya", "Diya", "Saanvi", "Aadhya", "Kiara", "Meera", "Priya", "Zara",
         "John", "Emma", "Liam", "Olivia", "Noah", "Ava", "Lucas", "Mia"]
LAST = ["Sharma", "Verma", "Patel", "Reddy", "Khan", "Singh", "Gupta", "Nair",
        "Iyer", "Das", "Smith", "Brown", "Garcia", "Miller", "Davis", "Wilson"]
CITIES = ["Bangalore", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune", "Kolkata"]

CATALOG = {
    "Electronics": ["Wireless Mouse", "Mechanical Keyboard", "USB-C Hub", "Webcam",
                    "Bluetooth Speaker", "Power Bank", "Monitor 24in", "Earbuds",
                    "Laptop Stand", "External SSD 1TB"],
    "Clothing": ["Cotton T-Shirt", "Denim Jeans", "Hoodie", "Running Shorts",
                 "Rain Jacket", "Baseball Cap", "Ankle Socks 3pk", "Belt"],
    "Home & Kitchen": ["Chef Knife", "Non-stick Pan", "Coffee Maker", "Blender",
                       "Desk Lamp", "Storage Jars", "Bath Towel Set", "Wall Clock"],
    "Books": ["Data Analysis Basics", "SQL in Practice", "Mystery Novel",
              "Cookbook", "Self Help Guide", "History of Science"],
    "Sports": ["Yoga Mat", "Dumbbell 5kg Pair", "Skipping Rope", "Cricket Bat",
               "Football", "Water Bottle 1L"],
    "Beauty": ["Face Wash", "Sunscreen SPF50", "Shampoo 400ml", "Lip Balm",
               "Hair Oil", "Moisturizer"],
}

conn = sqlite3.connect("ecommerce.db")
cur = conn.cursor()
cur.executescript(open("schema.sql").read())

# --- customers ---
# about 1 in 12 skipped the city field, and 40 of them never place an order
customers = []
for cid in range(1, 501):
    name = random.choice(FIRST) + " " + random.choice(LAST)
    email = name.lower().replace(" ", ".") + str(cid) + "@example.com"
    city = None if random.random() < 0.08 else random.choice(CITIES)
    signup = date(2024, 1, 1) + timedelta(days=random.randint(0, 700))
    customers.append((cid, name, email, city, signup.isoformat()))
cur.executemany("INSERT INTO customers VALUES (?,?,?,?,?)", customers)

# --- products ---
products = []
pid = 1
for category, names in CATALOG.items():
    for pname in names:
        base = {"Electronics": (500, 6000), "Clothing": (250, 2200),
                "Home & Kitchen": (300, 4000), "Books": (150, 900),
                "Sports": (200, 2500), "Beauty": (100, 800)}[category]
        price = round(random.uniform(*base), 0)
        products.append((pid, pname, category, price))
        pid += 1
cur.executemany("INSERT INTO products VALUES (?,?,?,?)", products)
price_of = {p[0]: p[3] for p in products}

# --- orders and items ---
# customers 461-500 never order, so LEFT JOIN queries have something to find.
# a few products are never ordered either.
never_ordered_products = set(random.sample(range(1, pid), 4))
orderable = [p for p in range(1, pid) if p not in never_ordered_products]

orders, items = [], []
oid, iid = 1, 1
for _ in range(5000):
    cust = random.randint(1, 460)
    odate = date(2025, 1, 1) + timedelta(days=random.randint(0, 545))
    status = random.choices(["delivered", "shipped", "cancelled", "returned"],
                            weights=[78, 8, 8, 6])[0]
    orders.append((oid, cust, odate.isoformat(), status))
    for _ in range(random.randint(1, 4)):
        prod = random.choice(orderable)
        qty = random.randint(1, 3)
        items.append((iid, oid, prod, qty, price_of[prod]))
        iid += 1
    oid += 1

cur.executemany("INSERT INTO orders VALUES (?,?,?,?)", orders)
cur.executemany("INSERT INTO order_items VALUES (?,?,?,?,?)", items)
conn.commit()

print("customers:", len(customers))
print("products :", len(products))
print("orders   :", len(orders))
print("items    :", len(items))
conn.close()
