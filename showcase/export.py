"""Export the Store Atlas tables as weekly snapshots for the showcase site (showcase/site/data/).

One batch is one week of source files. Databricks computes every number: each batch file holds the week's
rows plus the totals as they stood after that week, so the page only displays them. Customer ids stay out.
Uses your Databricks CLI login. Run: python showcase/export.py [--warehouse <id>]
"""

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "pulse"))

from warehouse import default_warehouse, fetch_rows

DATA = pathlib.Path(__file__).resolve().parent / "site" / "data"
TOP_STORES = 5

STORES = """
SELECT store_location, longitude, latitude, region
FROM workspace.default.pulse_dim_stores
ORDER BY store_location
"""

# Every bronze row once: the kept ones from silver, the others from gold_pulse_rejects.
# The hash order mixes stores and rejects, so a replayed batch does not arrive sorted.
ROWS = """
WITH all_rows AS (
    SELECT source_file, transaction_id, date_format(transaction_ts, 'yyyy-MM-dd HH:mm:ss') AS transaction_date,
           product_name, CAST(quantity AS STRING) AS quantity, CAST(total_amount AS STRING) AS total_amount,
           store_location, region, CAST(NULL AS STRING) AS reason
    FROM workspace.default.pulse_transactions_silver
    UNION ALL
    SELECT source_file, transaction_id, transaction_date, product_name, quantity, total_amount,
           store_location, region, reason
    FROM workspace.default.gold_pulse_rejects
)
SELECT to_date(regexp_extract(source_file, '[0-9]{4}_[0-9]{2}_[0-9]{2}', 0), 'yyyy_MM_dd') AS week,
       transaction_id, transaction_date, product_name, quantity, total_amount, store_location,
       region IS NOT NULL AS known_store, reason
FROM all_rows
ORDER BY week, xxhash64(transaction_id, transaction_date, total_amount, reason)
"""

# Rows per table and week, and the running total after that week.
LAYERS = """
WITH counted AS (
    SELECT 'bronze' AS layer, source_file, NULL AS week_start, 1 AS n
    FROM workspace.default.pulse_transactions_bronze
    UNION ALL
    SELECT 'validated', source_file, NULL, 1 FROM workspace.default.pulse_transactions_validated
    UNION ALL
    SELECT 'silver', source_file, NULL, 1 FROM workspace.default.pulse_transactions_silver
    UNION ALL
    SELECT 'rejects', source_file, NULL, 1 FROM workspace.default.gold_pulse_rejects
    UNION ALL
    SELECT 'events', NULL, CAST(date_trunc('WEEK', transaction_ts) AS DATE), 1
    FROM workspace.default.gold_pulse_events
    UNION ALL
    SELECT 'fact_rows', NULL, week_start, 1 FROM workspace.default.gold_pulse_sales_fact
    UNION ALL
    SELECT 'fact_orders', NULL, week_start, orders FROM workspace.default.gold_pulse_sales_fact
),
weekly AS (
    SELECT layer,
           coalesce(week_start,
                    to_date(regexp_extract(source_file, '[0-9]{4}_[0-9]{2}_[0-9]{2}', 0), 'yyyy_MM_dd')) AS week,
           sum(n) AS n
    FROM counted GROUP BY ALL
)
SELECT week, layer, n, sum(n) OVER (PARTITION BY layer ORDER BY week) AS total
FROM weekly ORDER BY week, layer
"""

# Running sales totals after each week, for every breakdown the page shows. `dim` names the breakdown;
# store_product keeps only each store's best seller by units.
SALES = """
WITH running AS (
    SELECT w.week_start AS week, f.region, f.store_location, f.category, f.product_name,
           f.orders, f.units, f.revenue
    FROM (SELECT DISTINCT week_start FROM workspace.default.gold_pulse_sales_fact) AS w
    JOIN workspace.default.gold_pulse_sales_fact AS f ON f.week_start <= w.week_start
),
rollup AS (
    SELECT week, 'total' AS dim, NULL AS store, NULL AS name,
           sum(orders) AS orders, sum(units) AS units, sum(revenue) AS revenue
    FROM running GROUP BY week
    UNION ALL
    SELECT week, 'region', NULL, region, sum(orders), sum(units), sum(revenue) FROM running GROUP BY week, region
    UNION ALL
    SELECT week, 'category', NULL, category, sum(orders), sum(units), sum(revenue) FROM running GROUP BY week, category
    UNION ALL
    SELECT week, 'store', store_location, NULL, sum(orders), sum(units), sum(revenue)
    FROM running GROUP BY week, store_location
    UNION ALL
    SELECT week, 'store_category', store_location, category, sum(orders), sum(units), sum(revenue)
    FROM running GROUP BY week, store_location, category
    UNION ALL
    SELECT * FROM (
        SELECT week, 'store_product', store_location, product_name, sum(orders), sum(units) AS units, sum(revenue)
        FROM running GROUP BY week, store_location, product_name
    )
    QUALIFY row_number() OVER (PARTITION BY week, store_location ORDER BY units DESC, product_name) = 1
)
SELECT week, dim, store, name, orders, units, CAST(revenue AS DOUBLE), CAST(revenue / orders AS DOUBLE)
FROM rollup ORDER BY week, dim, revenue DESC, store, name
"""

# Running reject counts after each week, overall and per known store, by reason and in total (reason NULL).
REJECTS = """
WITH rejects AS (
    SELECT to_date(regexp_extract(source_file, '[0-9]{4}_[0-9]{2}_[0-9]{2}', 0), 'yyyy_MM_dd') AS week,
           if(region IS NULL, NULL, trim(store_location)) AS store, reason
    FROM workspace.default.gold_pulse_rejects
),
running AS (
    SELECT w.week, r.store, r.reason
    FROM (SELECT DISTINCT week_start AS week FROM workspace.default.gold_pulse_sales_fact) AS w
    JOIN rejects AS r ON r.week <= w.week
)
SELECT week, NULL AS store, reason, count(*) AS n FROM running GROUP BY week, reason
UNION ALL
SELECT week, NULL, NULL, count(*) FROM running GROUP BY week
UNION ALL
SELECT week, store, reason, count(*) FROM running WHERE store IS NOT NULL GROUP BY week, store, reason
UNION ALL
SELECT week, store, NULL, count(*) FROM running WHERE store IS NOT NULL GROUP BY week, store
ORDER BY week, store, n DESC, reason
"""


def by_week(rows):
    """Group rows on their first column, the week, and drop that column."""
    weeks = {}
    for week, *rest in rows:
        weeks.setdefault(week, []).append(rest)
    return weeks


def named(sales, dim):
    return [[name, float(revenue)] for d, _, name, _, _, revenue, _ in sales if d == dim]


def store_snapshots(sales, rejects):
    """What the inspect card shows per store: running totals after the week."""
    stores = {}
    for dim, store, name, orders, units, revenue, basket in sales:
        if store is None:
            continue
        snap = stores.setdefault(store, {"categories": []})
        if dim == "store":
            snap |= {"orders": int(orders), "revenue": float(revenue), "basket": float(basket)}
        elif dim == "store_category":
            snap["categories"].append([name, float(revenue)])
        else:
            snap["best"] = [name, int(units)]
    for store, reason, n in rejects:
        if store is None:
            continue
        snap = stores.setdefault(store, {"categories": []})
        if reason is None:
            snap["rejected"] = int(n)
        else:
            snap.setdefault("reasons", []).append([reason, int(n)])
    return stores


def to_batch(week, rows, layers, sales, rejects):
    """One batch file: the week's rows and every total as it stood after the week."""
    orders, revenue = next((int(r[3]), float(r[5])) for r in sales if r[0] == "total")
    top = [[store, float(revenue)] for dim, store, _, _, _, revenue, _ in sales if dim == "store"]
    return {
        "week": week,
        "rows": [
            [tid, ts, product, qty, total, store, known in (True, "true"), reason]
            for tid, ts, product, qty, total, store, known, reason in rows
        ],
        "layers": {layer: [int(n), int(total)] for layer, n, total in layers},
        "orders": orders,
        "revenue": revenue,
        "regions": named(sales, "region"),
        "categories": named(sales, "category"),
        "top_stores": top[:TOP_STORES],
        "reasons": [[reason, int(n)] for store, reason, n in rejects if store is None and reason is not None],
        "stores": store_snapshots(sales, rejects),
    }


def mismatches(batch, kept, seen):
    """Totals that do not agree after a week: the page may only show numbers that the tables confirm."""
    total = {layer: running for layer, (_, running) in batch["layers"].items()}
    rejected = total.get("rejects", 0)
    checks = {
        "bronze = exported rows": (total["bronze"], seen),
        "bronze = silver + rejects": (total["bronze"], total["silver"] + rejected),
        "silver = exported kept rows": (total["silver"], kept),
        "silver = gold_pulse_events": (total["silver"], total["events"]),
        "silver = gold_pulse_sales_fact orders": (total["silver"], total["fact_orders"]),
        "sales total = fact orders": (batch["orders"], total["fact_orders"]),
        "rejects = sum of reasons": (rejected, sum(n for _, n in batch["reasons"])),
    }
    return [f"{batch['week']}: {name}: {a} != {b}" for name, (a, b) in checks.items() if a != b]


def verify(batches):
    kept = seen = 0
    problems = []
    for batch in batches:
        seen += len(batch["rows"])
        kept += sum(row[-1] is None for row in batch["rows"])
        problems += mismatches(batch, kept, seen)
    if problems:
        raise SystemExit("tables disagree, nothing written:\n" + "\n".join(problems))


def write(stores, batches, out):
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("batch-*.json"):
        old.unlink()
    names = [f"batch-{b['week']}.json" for b in batches]
    index = {
        "stores": [
            {"name": n, "lon": float(lon), "lat": float(lat), "region": region} for n, lon, lat, region in stores
        ],
        "batches": names,
        "top_revenue": batches[-1]["top_stores"][0][1],
        "tables": {layer: running for layer, (_, running) in batches[-1]["layers"].items()},
    }
    for name, content in [("index.json", index), *zip(names, batches, strict=True)]:
        text = json.dumps(content, separators=(",", ":"), ensure_ascii=False)
        (out / name).write_text(text + "\n", encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--warehouse", help="SQL warehouse id (default: first running warehouse)")
    warehouse = ap.parse_args().warehouse or default_warehouse()
    stores = fetch_rows(warehouse, STORES)
    rows, layers, sales, rejects = (by_week(fetch_rows(warehouse, q)) for q in (ROWS, LAYERS, SALES, REJECTS))
    if None in rows or set(rows) != set(sales):
        raise SystemExit(f"weeks of the source files and of the sales fact differ: {set(rows) ^ set(sales)}")
    batches = [to_batch(w, rows[w], layers[w], sales[w], rejects.get(w, [])) for w in sorted(rows)]
    verify(batches)
    write(stores, batches, DATA)
    last = batches[-1]
    print(f"{len(batches)} batches -> {DATA}")
    print(
        f"tables: { ({layer: running for layer, (_, running) in last['layers'].items()}) }, revenue {last['revenue']}"
    )


if __name__ == "__main__":
    main()
