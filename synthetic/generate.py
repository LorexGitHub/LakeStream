"""Generate SYNTHETIC transactions for the showcase (not from the original video).

Same schema and product catalog as transactions/, with stores worldwide (prices read as EUR).
customer_id is drawn from the user_ids in users_dirty.csv so transactions join to users.
Each week also gets a _dirty.csv with broken and duplicate rows for silver to reject.
Seeded, so reruns produce identical files. Run: python synthetic/generate.py
"""

import csv
import datetime as dt
import pathlib
import random

OUT = pathlib.Path(__file__).parent / "transactions"
WEEKS = 12
START = dt.date(2025, 1, 6)
USERS = pathlib.Path(__file__).parent.parent / "users_dirty.csv"

PRODUCTS = [
    ("P001", "Wireless Mouse", "Electronics", 24.99),
    ("P002", "USB-C Cable", "Electronics", 12.50),
    ("P003", "Mechanical Keyboard", "Electronics", 89.99),
    ("P004", "Notebook", "Office Supplies", 6.75),
    ("P005", "Ballpoint Pen Pack", "Office Supplies", 8.49),
    ("P006", "Coffee Mug", "Kitchen", 14.99),
    ("P007", "Water Bottle", "Kitchen", 19.99),
    ("P008", "Desk Lamp", "Home", 34.50),
    ("P009", "Phone Charger", "Electronics", 16.99),
    ("P010", "Backpack", "Accessories", 49.99),
    ("P011", "T-Shirt", "Apparel", 18.00),
    ("P012", "Running Shoes", "Apparel", 79.99),
    ("P013", "Yoga Mat", "Fitness", 29.99),
    ("P014", "Protein Bar", "Food", 2.49),
    ("P015", "Headphones", "Electronics", 59.99),
]
# city: (lon, lat, relative store traffic)
CITIES = {
    "London": (-0.13, 51.51, 2.0),
    "Paris": (2.35, 48.86, 1.8),
    "Berlin": (13.40, 52.52, 1.5),
    "Madrid": (-3.70, 40.42, 1.3),
    "Barcelona": (2.17, 41.39, 1.2),
    "Rome": (12.50, 41.90, 1.2),
    "Milan": (9.19, 45.46, 1.1),
    "Amsterdam": (4.90, 52.37, 1.1),
    "Brussels": (4.35, 50.85, 0.8),
    "Vienna": (16.37, 48.21, 0.9),
    "Prague": (14.44, 50.08, 0.8),
    "Warsaw": (21.01, 52.23, 0.9),
    "Munich": (11.58, 48.14, 1.0),
    "Hamburg": (9.99, 53.55, 0.9),
    "Zurich": (8.54, 47.38, 0.8),
    "Copenhagen": (12.57, 55.68, 0.7),
    "Stockholm": (18.07, 59.33, 0.8),
    "Oslo": (10.75, 59.91, 0.6),
    "Dublin": (-6.26, 53.35, 0.7),
    "Lisbon": (-9.14, 38.72, 0.7),
    "Budapest": (19.04, 47.50, 0.7),
    "Athens": (23.73, 37.98, 0.7),
    "Helsinki": (24.94, 60.17, 0.5),
    "Lyon": (4.84, 45.76, 0.6),
    "New York": (-74.01, 40.71, 1.6),
    "Los Angeles": (-118.24, 34.05, 1.3),
    "Chicago": (-87.63, 41.88, 1.0),
    "Toronto": (-79.38, 43.65, 0.9),
    "Mexico City": (-99.13, 19.43, 0.9),
    "Sao Paulo": (-46.63, -23.55, 1.1),
    "Buenos Aires": (-58.38, -34.60, 0.7),
    "Tokyo": (139.69, 35.69, 1.6),
    "Seoul": (126.98, 37.57, 1.0),
    "Shanghai": (121.47, 31.23, 1.3),
    "Singapore": (103.82, 1.35, 0.9),
    "Mumbai": (72.88, 19.08, 1.0),
    "Dubai": (55.27, 25.20, 0.8),
    "Sydney": (151.21, -33.87, 0.9),
    "Cape Town": (18.42, -33.92, 0.6),
    "Lagos": (3.38, 6.52, 0.6),
    "Istanbul": (28.98, 41.01, 0.9),
}
PAYMENTS = ["Debit Card"] * 5 + ["Credit Card"] * 2 + ["Mobile Pay"] * 3 + ["Cash"]
HOURS = [8, 9, 10, 11, 12, 12, 13, 14, 15, 16, 17, 17, 18, 18, 19, 19, 20, 21]
FIELDS = [
    "transaction_id",
    "transaction_date",
    "customer_id",
    "product_id",
    "product_name",
    "category",
    "quantity",
    "unit_price",
    "total_amount",
    "store_location",
    "payment_method",
]


def region_of(lon, lat):
    if lon < -30:
        return "North America" if lat > 12 else "South America"
    if lon > 110 and lat < -10:
        return "Oceania"
    if lon < 40 and lat > 35:
        return "Europe"
    if lon < 52 and lat < 35:
        return "Africa"
    return "Asia"


# One bad value per silver rule: (column, replacement values taken in turn).
DEFECTS = [
    ("transaction_id", ["", "", ""]),
    ("transaction_date", ["2025-13-45 99:00:00", "yesterday", "31/12/2025"]),
    ("quantity", ["0", "-1", "-2"]),
    ("total_amount", ["0.01", "1.00", "9999.00"]),
    ("store_location", ["Atlantis", "Londn", "Store 404"]),
]
DIRTY_SEED = 7
BROKEN_PER_WEEK = 60
DUPLICATES_PER_WEEK = 25


def write_dirty(clean, first_id):
    """Write <week>_dirty.csv next to a clean weekly file: rows that each break one silver rule, plus exact
    copies of clean rows. Silver rejects all of them, so the clean totals do not change."""
    with clean.open(newline="") as f:
        sample = random.sample(list(csv.DictReader(f)), BROKEN_PER_WEEK + DUPLICATES_PER_WEEK)
    for i, row in enumerate(sample[:BROKEN_PER_WEEK]):
        column, values = DEFECTS[i % len(DEFECTS)]
        row["transaction_id"] = f"SDX{first_id + i:06d}"
        row[column] = values[i // len(DEFECTS) % len(values)]
    random.shuffle(sample)
    with clean.with_name(f"{clean.stem}_dirty.csv").open("w", newline="") as f:
        out = csv.DictWriter(f, FIELDS)
        out.writeheader()
        out.writerows(sample)


def main():
    random.seed(42)
    OUT.mkdir(exist_ok=True)
    names, weights = list(CITIES), [c[2] for c in CITIES.values()]
    with open(USERS, newline="") as f:
        customers = sorted({r["user_id"].strip() for r in csv.DictReader(f)})
    n = 0
    for w in range(WEEKS):
        week = START + dt.timedelta(weeks=w)
        rows = []
        for d in range(7):
            day = week + dt.timedelta(days=d)
            volume = int(random.gauss(90, 9) * (1.4 if day.weekday() >= 5 else 1) * (1 + w * 0.03))
            for _ in range(volume):
                pid, name, cat, price = random.choice(PRODUCTS)
                qty = random.choices([1, 2, 3, 4, 5], [50, 25, 12, 8, 5])[0]
                ts = dt.datetime.combine(day, dt.time(random.choice(HOURS), random.randrange(60), random.randrange(60)))
                rows.append(
                    [
                        ts,
                        random.choice(customers),
                        pid,
                        name,
                        cat,
                        qty,
                        price,
                        round(qty * price, 2),
                        random.choices(names, weights)[0],
                        random.choice(PAYMENTS),
                    ]
                )
        rows.sort(key=lambda r: r[0])
        with open(OUT / f"synthetic_transactions_{week:%Y_%m_%d}.csv", "w", newline="") as f:
            out = csv.writer(f)
            out.writerow(FIELDS)
            for r in rows:
                n += 1
                out.writerow([f"STX{n:06d}", r[0].strftime("%Y-%m-%d %H:%M:%S"), *r[1:]])
    with open(OUT.parent / "stores.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["store_location", "longitude", "latitude", "region"])
        for city, (lon, lat, _) in CITIES.items():
            out.writerow([city, lon, lat, region_of(lon, lat)])
    random.seed(DIRTY_SEED)
    for w in range(WEEKS):
        week = START + dt.timedelta(weeks=w)
        write_dirty(OUT / f"synthetic_transactions_{week:%Y_%m_%d}.csv", first_id=1 + w * BROKEN_PER_WEEK)
    print(f"wrote {n} rows across {WEEKS} weeks and {len(CITIES)} stores to {OUT}")


if __name__ == "__main__":
    main()
