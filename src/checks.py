"""Independent checks for Mini #26 — Power BI DAX Measures Pack.

Recomputes EVERY headline number from data/raw/*_SAMPLE.csv with
the standard library only (no pandas), re-implementing the SQL
mart in Python (net = qty x price x (1 - discount), cost from the
catalogue). Then it rebuilds the database from scratch, re-runs
all 10 .sql files, and compares their output row-for-row against
the shipped measure CSVs. It verifies every DAX measure's expected
value against its SQL cross-check in outputs/measure_results.csv,
checks that dax/measures.dax and outputs/powerbi_build_guide.md
carry the same verified values, and verifies the generator is
deterministic and the build is reproducible.

Run: python3 src/checks.py
Exit code 0 = all checks pass. Any failure is a build bug — fix the
build, never weaken the check.
"""

import csv
import hashlib
import json
import re
import sqlite3
import struct
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "outputs"
SQL = ROOT / "sql"

PASSED = 0
FAILED = []


def check(name, ok, detail=""):
    global PASSED
    if ok:
        PASSED += 1
    else:
        FAILED.append(f"{name} :: {detail}")


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def pct(part, whole):
    return round(part * 100.0 / whole, 2)


def main():
    products = rows(RAW / "products_SAMPLE.csv")
    customers = rows(RAW / "customers_SAMPLE.csv")
    orders = rows(RAW / "orders_SAMPLE.csv")
    items = rows(RAW / "order_items_SAMPLE.csv")
    targets = rows(RAW / "targets_SAMPLE.csv")

    # ================= raw files =================
    check("products_raw: 9 rows", len(products) == 9)
    check("products_raw: 4 categories",
          {r["category"] for r in products}
          == {"Electronics", "Furniture", "Kitchen", "Stationery"})
    check("products_raw: Stationery has exactly 1 product",
          sum(1 for r in products if r["category"] == "Stationery") == 1)
    check("products_raw: prices 1200-18000",
          min(int(r["unit_price_pkr"]) for r in products) == 1200
          and max(int(r["unit_price_pkr"]) for r in products) == 18000)
    check("products_raw: every cost below its price",
          all(int(r["unit_cost_pkr"]) < int(r["unit_price_pkr"])
              for r in products))
    check("customers_raw: 300 rows, 300 unique codes",
          len(customers) == 300
          and len({r["customer_code"] for r in customers}) == 300)
    check("customers_raw: 300 unique names",
          len({r["name"] for r in customers}) == 300)
    check("customers_raw: 12 cities",
          len({r["city"] for r in customers}) == 12)
    check("customers_raw: Lahore has 64 customers",
          sum(1 for r in customers if r["city"] == "Lahore") == 64)
    check("orders_raw: 1213 rows", len(orders) == 1213, str(len(orders)))
    check("orders_raw: 1213 unique ids",
          len({r["order_id"] for r in orders}) == 1213)
    check("orders_raw: Jan 2025 - Jun 2026 only",
          min(r["order_date"] for r in orders) >= "2025-01-01"
          and max(r["order_date"] for r in orders) <= "2026-06-30")
    check("orders_raw: channels are Online/Phone/In-Store only",
          {r["channel"] for r in orders}
          == {"Online", "Phone", "In-Store"})
    check("orders_raw: discounts are 0/0.1/0.2/0.3 only",
          {float(r["discount_pct"]) for r in orders}
          == {0.0, 0.1, 0.2, 0.3})
    exp_monthly_orders = {
        "2025-01": 48, "2025-02": 52, "2025-03": 50, "2025-04": 55,
        "2025-05": 58, "2025-06": 54, "2025-07": 52, "2025-08": 56,
        "2025-09": 53, "2025-10": 57, "2025-11": 60, "2025-12": 68,
        "2026-01": 65, "2026-02": 72, "2026-03": 68, "2026-04": 118,
        "2026-05": 122, "2026-06": 105,
    }
    check("orders_raw: monthly counts (18 months)",
          {m: sum(1 for r in orders if r["order_date"][:7] == m)
           for m in exp_monthly_orders} == exp_monthly_orders)
    check("orders_raw: 663 orders in 2025, 550 in H1 2026",
          (sum(1 for r in orders
               if r["order_date"].startswith("2025")),
           sum(1 for r in orders
               if r["order_date"].startswith("2026"))) == (663, 550))
    check("orders_raw: Q2 345 vs Q1 205 — volume rose ~70%, "
          "not doubled",
          (sum(1 for r in orders if r["order_date"][:7] in
               ("2026-04", "2026-05", "2026-06")),
           sum(1 for r in orders if r["order_date"][:7] in
               ("2026-01", "2026-02", "2026-03"))) == (345, 205))
    check("items_raw: 2224 rows", len(items) == 2224, str(len(items)))
    check("items_raw: 2224 unique line ids",
          len({r["line_id"] for r in items}) == 2224)
    check("items_raw: every line belongs to a real order",
          {r["order_id"] for r in items}
          <= {r["order_id"] for r in orders})
    check("items_raw: quantities are 1-3",
          {int(r["quantity"]) for r in items} <= {1, 2, 3})
    check("items_raw: unit price always equals the catalogue price",
          all(int(r["unit_price_pkr"])
              == int({p["product_code"]: p for p in products}
                     [r["product_code"]]["unit_price_pkr"])
              for r in items))
    check("targets_raw: 18 rows, one per month Jan 2025 - Jun 2026",
          len(targets) == 18
          and [r["month"] for r in targets]
          == [f"{y}-{m:02d}-01"
              for y in (2025, 2026) for m in range(1, 13)
              if not (y == 2026 and m > 6)])
    exp_targets = {
        "2025-01-01": 750000, "2025-02-01": 776000,
        "2025-03-01": 803000, "2025-04-01": 831000,
        "2025-05-01": 860000, "2025-06-01": 890000,
        "2025-07-01": 921000, "2025-08-01": 953000,
        "2025-09-01": 987000, "2025-10-01": 1021000,
        "2025-11-01": 1057000, "2025-12-01": 1094000,
        "2026-01-01": 1050000, "2026-02-01": 1150000,
        "2026-03-01": 1200000, "2026-04-01": 1350000,
        "2026-05-01": 1600000, "2026-06-01": 1500000,
    }
    check("targets_raw: monthly target values",
          {r["month"]: int(r["target_revenue_pkr"]) for r in targets}
          == exp_targets)
    check("targets_raw: H1 2026 target total PKR 7,850,000",
          sum(int(r["target_revenue_pkr"]) for r in targets
              if r["month"].startswith("2026")) == 7850000)
    check("targets_raw: 2025 target total PKR 10,943,000",
          sum(int(r["target_revenue_pkr"]) for r in targets
              if r["month"].startswith("2025")) == 10943000)

    # ================= Python-side mart =================
    prod = {r["product_code"]: r for r in products}
    ords = {int(r["order_id"]): r for r in orders}
    lines = []
    for r in items:
        o = ords[int(r["order_id"])]
        p = prod[r["product_code"]]
        qty = int(r["quantity"])
        price = int(r["unit_price_pkr"])
        gross = qty * price
        net = int(round(gross * (1 - float(o["discount_pct"]))))
        cogs = qty * int(p["unit_cost_pkr"])
        lines.append({
            "line_id": int(r["line_id"]),
            "order_id": int(r["order_id"]),
            "product_code": r["product_code"],
            "product": p["name"], "category": p["category"],
            "channel": o["channel"],
            "month": o["order_date"][:7],
            "year": o["order_date"][:4],
            "discount_pct": float(o["discount_pct"]),
            "quantity": qty, "gross": gross, "net": net, "cogs": cogs,
            "profit": net - cogs})
    check("mart: 2224 lines", len(lines) == 2224)
    check("mart: gross PKR 19,531,600",
          sum(l["gross"] for l in lines) == 19531600,
          str(sum(l["gross"] for l in lines)))
    check("mart: net PKR 18,547,390",
          sum(l["net"] for l in lines) == 18547390,
          str(sum(l["net"] for l in lines)))
    check("mart: discounts PKR 984,210 (5.04% of gross)",
          sum(l["gross"] - l["net"] for l in lines) == 984210
          and pct(sum(l["gross"] - l["net"] for l in lines),
                  19531600) == 5.04)
    check("mart: 3319 units",
          sum(l["quantity"] for l in lines) == 3319)
    check("mart: every net is a whole rupee",
          all(l["net"] == round(l["gross"]
                                * (1 - l["discount_pct"]), 2)
              for l in lines))

    def agg(rows_):
        return {
            "orders": len({l["order_id"] for l in rows_}),
            "lines": len(rows_),
            "units": sum(l["quantity"] for l in rows_),
            "gross": sum(l["gross"] for l in rows_),
            "net": sum(l["net"] for l in rows_),
            "discount": sum(l["gross"] - l["net"] for l in rows_),
            "cogs": sum(l["cogs"] for l in rows_),
            "profit": sum(l["profit"] for l in rows_),
        }

    y25 = agg([l for l in lines if l["year"] == "2025"])
    h26 = agg([l for l in lines if l["year"] == "2026"])
    h25 = agg([l for l in lines if l["month"] in
               ("2025-01", "2025-02", "2025-03", "2025-04", "2025-05",
                "2025-06")])
    check("2025: 663 orders, net 10831570, gross 11061400",
          (y25["orders"], y25["net"], y25["gross"])
          == (663, 10831570, 11061400), str(y25))
    check("2025: discount PKR 229,830, units 1808",
          (y25["discount"], y25["units"]) == (229830, 1808))
    check("H1 2026: 550 orders, 1016 lines, net 7715820",
          (h26["orders"], h26["lines"], h26["net"])
          == (550, 1016, 7715820), str(h26))
    check("H1 2026: gross 8470200, discount 754380, units 1511",
          (h26["gross"], h26["discount"], h26["units"])
          == (8470200, 754380, 1511))
    check("H1 2025: net PKR 5,210,330",
          h25["net"] == 5210330, str(h25["net"]))
    check("YoY H1 2026 vs H1 2025 is +48.09%",
          pct(h26["net"] - h25["net"], h25["net"]) == 48.09)
    check("AOV H1 2026 is PKR 14,028.76",
          round(h26["net"] / h26["orders"], 2) == 14028.76)
    check("2025 + H1 2026 = full-period net",
          y25["net"] + h26["net"] == 18547390)

    monthly = {m: agg([l for l in lines if l["month"] == m])
               for m in sorted({l["month"] for l in lines})}
    check("monthly net revenue 2025",
          {m: v["net"] for m, v in monthly.items()
           if m.startswith("2025")}
          == {"2025-01": 836550, "2025-02": 795100,
              "2025-03": 845850, "2025-04": 903650,
              "2025-05": 828900, "2025-06": 1000280,
              "2025-07": 1045210, "2025-08": 773570,
              "2025-09": 799210, "2025-10": 793400,
              "2025-11": 1263760, "2025-12": 946090},
          str({m: v["net"] for m, v in monthly.items()
               if m.startswith("2025")}))
    check("monthly net revenue H1 2026",
          {m: v["net"] for m, v in monthly.items()
           if m.startswith("2026")}
          == {"2026-01": 962950, "2026-02": 969380,
              "2026-03": 989610, "2026-04": 1524010,
              "2026-05": 1530690, "2026-06": 1739180})
    mom = {}
    prev = None
    for m in sorted(k for k in monthly if k.startswith("2026")):
        mom[m] = None if prev is None else pct(
            monthly[m]["net"] - monthly[prev]["net"],
            monthly[prev]["net"])
        prev = m
    check("month-on-month net change H1 2026",
          mom == {"2026-01": None, "2026-02": 0.67,
                  "2026-03": 2.09, "2026-04": 54.0,
                  "2026-05": 0.44, "2026-06": 13.62}, str(mom))
    check("June rose 13.62% while orders fell 122 to 105",
          monthly["2026-06"]["orders"] == 105
          and monthly["2026-05"]["orders"] == 122
          and monthly["2026-06"]["net"] > monthly["2026-05"]["net"])
    ytd = {}
    run = 0
    for m in sorted(k for k in monthly if k.startswith("2026")):
        run += monthly[m]["net"]
        ytd[m] = run
    check("YTD revenue H1 2026",
          ytd == {"2026-01": 962950, "2026-02": 1932330,
                  "2026-03": 2921940, "2026-04": 4445950,
                  "2026-05": 5976640, "2026-06": 7715820}, str(ytd))

    cat_net = defaultdict(int)
    for l in lines:
        if l["year"] == "2026":
            cat_net[l["category"]] += l["net"]
    check("category net revenue H1 2026",
          dict(cat_net) == {"Electronics": 3559950,
                            "Furniture": 2089980,
                            "Kitchen": 1824930,
                            "Stationery": 240960}, str(dict(cat_net)))
    check("category shares H1 2026",
          {k: pct(v, 7715820) for k, v in cat_net.items()}
          == {"Electronics": 46.14, "Furniture": 27.09,
              "Kitchen": 23.65, "Stationery": 3.12})
    check("category shares sum to 100.00",
          round(sum(pct(v, 7715820) for v in cat_net.values()), 2)
          == 100.0)
    prod_net = defaultdict(int)
    for l in lines:
        if l["year"] == "2026":
            prod_net[l["product"]] += l["net"]
    top3 = sorted(prod_net.items(), key=lambda kv: -kv[1])[:3]
    check("top 3 products H1 2026",
          top3 == [("Mechanical Keyboard", 1486650),
                   ("Dinner Set 24pc", 1318050),
                   ("Office Chair", 1305000)], str(top3))
    prod_units = defaultdict(int)
    for l in lines:
        if l["year"] == "2026":
            prod_units[l["product"]] += l["quantity"]
    check("most units H1 2026: Wireless Mouse 225, not Notebook Set",
          sorted(prod_units.items(), key=lambda kv: -kv[1])[0]
          == ("Wireless Mouse", 225), str(prod_units))
    check("second-most units H1 2026: Notebook Set 217",
          sorted(prod_units.items(), key=lambda kv: -kv[1])[1]
          == ("Notebook Set", 217))
    check("Notebook Set is the least-money product (PKR 240,960)",
          min(prod_net.items(), key=lambda kv: kv[1])
          == ("Notebook Set", 240960))
    check("Wireless Mouse is only 7th by revenue (PKR 516,750)",
          sorted(prod_net.items(), key=lambda kv: -kv[1])[6]
          == ("Wireless Mouse", 516750))
    check("top product is 19.27% of the half",
          pct(1486650, 7715820) == 19.27)
    check("rest (6 products) PKR 3,606,120",
          sum(v for _, v in sorted(prod_net.items(),
                                   key=lambda kv: -kv[1])[3:])
          == 3606120)
    chan_net = defaultdict(int)
    chan_orders = defaultdict(set)
    for l in lines:
        if l["year"] == "2026":
            chan_net[l["channel"]] += l["net"]
            chan_orders[l["channel"]].add(l["order_id"])
    check("channel net revenue H1 2026",
          dict(chan_net) == {"Online": 3451470, "Phone": 2348680,
                             "In-Store": 1915670}, str(dict(chan_net)))
    check("channel shares H1 2026",
          {k: pct(v, 7715820) for k, v in chan_net.items()}
          == {"Online": 44.73, "Phone": 30.44, "In-Store": 24.83})
    check("channel orders Online 239 / Phone 171 / In-Store 140",
          {k: len(v) for k, v in chan_orders.items()}
          == {"Online": 239, "Phone": 171, "In-Store": 140})

    # repeat customers, H1 2026
    cust_orders = defaultdict(int)
    for o in orders:
        if o["order_date"].startswith("2026"):
            cust_orders[o["customer_code"]] += 1
    repeat = sum(1 for v in cust_orders.values() if v > 1)
    check("repeat customers H1 2026: 251 ordered, 159 repeat",
          (len(cust_orders), repeat) == (251, 159),
          f"{len(cust_orders)}, {repeat}")
    check("repeat customer rate 63.35%",
          pct(repeat, len(cust_orders)) == 63.35)
    check("the wrong denominator (all 300 customers) gives 53.00%",
          pct(repeat, 300) == 53.0)

    # target variance, H1 2026
    tgt = {r["month"][:7]: int(r["target_revenue_pkr"])
           for r in targets}
    var = {m: pct(monthly[m]["net"] - tgt[m], tgt[m])
           for m in sorted(k for k in monthly if k.startswith("2026"))}
    check("monthly target variance H1 2026",
          var == {"2026-01": -8.29, "2026-02": -15.71,
                  "2026-03": -17.53, "2026-04": 12.89,
                  "2026-05": -4.33, "2026-06": 15.95}, str(var))
    check("H1 2026 target variance -1.71% (PKR 134,180 short)",
          pct(h26["net"] - 7850000, 7850000) == -1.71
          and h26["net"] - 7850000 == -134180)
    check("targets cover every month in the data (18/18)",
          set(tgt) == set(monthly))

    # discount mix realised (the menu weights in generate_data.py
    # are the design; the realised shares differ by a few points)
    def disc_share(months, d):
        sel = [o for o in orders if o["order_date"][:7] in months]
        return round(100.0 * sum(1 for o in sel
                                 if float(o["discount_pct"]) == d)
                     / len(sel), 1)
    check("discount mix realised 2025: 20.1% at 10% off",
          disc_share({f"2025-{m:02d}" for m in range(1, 13)}, 0.1)
          == 20.1)
    check("discount mix realised Q1 2026: 17.1% at 10% off",
          disc_share({"2026-01", "2026-02", "2026-03"}, 0.1) == 17.1)
    check("discount mix realised Apr-May: 31.2% full price",
          disc_share({"2026-04", "2026-05"}, 0.0) == 31.2)
    check("discount mix realised Apr-May: 42.5% at 20% off",
          disc_share({"2026-04", "2026-05"}, 0.2) == 42.5)
    check("discount mix realised Apr-May: 26.2% at 30% off",
          disc_share({"2026-04", "2026-05"}, 0.3) == 26.2)
    check("discount mix realised Jun 2026: 21.0% at 10% off",
          disc_share({"2026-06"}, 0.1) == 21.0)
    check("discount mix realised Jun 2026: 15.2% at 20% off",
          disc_share({"2026-06"}, 0.2) == 15.2)

    # ================= fresh DB + re-run every query ==============
    db = ROOT / "data" / "demo.db"
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((ROOT / "data" / "schema.sql").read_text())
    for table, fname in [("products", "products_SAMPLE.csv"),
                         ("customers", "customers_SAMPLE.csv"),
                         ("orders", "orders_SAMPLE.csv"),
                         ("order_items", "order_items_SAMPLE.csv"),
                         ("targets", "targets_SAMPLE.csv")]:
        with open(RAW / fname, newline="") as f:
            data = list(csv.reader(f))
        header, body = data[0], data[1:]
        con.executemany(
            f"INSERT INTO {table} VALUES "
            f"({','.join('?' * len(header))})", body)
    con.commit()
    check("DB: raw counts match CSVs",
          {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
           for t in ("products", "customers", "orders", "order_items",
                     "targets")}
          == {"products": 9, "customers": 300, "orders": 1213,
              "order_items": 2224, "targets": 18})
    check("DB: foreign keys hold (no orphan lines)",
          con.execute(
              "SELECT COUNT(*) FROM order_items i LEFT JOIN orders o "
              "ON o.order_id = i.order_id WHERE o.order_id IS NULL"
          ).fetchone()[0] == 0)
    check("DB: every order belongs to a real customer",
          con.execute(
              "SELECT COUNT(*) FROM orders o LEFT JOIN customers c "
              "ON c.customer_code = o.customer_code "
              "WHERE c.customer_code IS NULL"
          ).fetchone()[0] == 0)
    check("DB: every line's product is in the catalogue",
          con.execute(
              "SELECT COUNT(*) FROM order_items i LEFT JOIN products p "
              "ON p.product_code = i.product_code "
              "WHERE p.product_code IS NULL"
          ).fetchone()[0] == 0)
    check("DB: targets has one row per month, no gaps",
          con.execute("SELECT COUNT(DISTINCT month) FROM targets"
                      ).fetchone()[0] == 18)

    slugs = [
        ("m01", "total_revenue"),
        ("m02", "total_orders"),
        ("m03", "average_order_value"),
        ("m04", "mom_revenue_growth"),
        ("m05", "yoy_revenue_growth"),
        ("m06", "ytd_revenue"),
        ("m07", "revenue_share"),
        ("m08", "top_product_revenue"),
        ("m09", "repeat_customer_rate"),
        ("m10", "target_variance"),
    ]
    results = {}
    for num, slug in slugs:
        path = SQL / f"{num}_{slug}.sql"
        check(f"sql file exists: {path.name}", path.exists())
        cur = con.execute(path.read_text())
        cols = [d[0] for d in cur.description]
        qrows = cur.fetchall()
        results[num] = (cols, qrows)
        shipped = rows(OUT / f"measure_{num[1:]}_{slug}.csv")
        shipped_t = [tuple(r[c] for c in cols) for r in shipped]
        fresh_t = [tuple("" if v is None else str(v) for v in r)
                   for r in qrows]
        check(f"{num}: shipped CSV matches a fresh query run",
              shipped_t == fresh_t,
              f"shipped {len(shipped_t)} rows, fresh {len(fresh_t)}")

    # ================= measure spot checks =================
    # m01 — Total Revenue
    m01 = results["m01"][1][0]
    check("m01: 1 row", len(results["m01"][1]) == 1)
    check("m01: total revenue PKR 7,715,820",
          m01[3] == 7715820, str(m01))

    # m02 — Total Orders
    m02 = results["m02"][1][0]
    check("m02: 1 row", len(results["m02"][1]) == 1)
    check("m02: 550 orders", m02[3] == 550, str(m02))

    # m03 — Average Order Value
    m03 = results["m03"][1][0]
    check("m03: 1 row", len(results["m03"][1]) == 1)
    check("m03: PKR 7,715,820 / 550 = PKR 14,028.76",
          (m03[3], m03[4], m03[5]) == (7715820, 550, 14028.76),
          str(m03))

    # m04 — MoM
    m04 = {r[0]: r for r in results["m04"][1]}
    check("m04: 6 rows, one per month", len(results["m04"][1]) == 6)
    check("m04: January has no MoM change (no Dec 2025 invented)",
          m04["2026-01"][2] is None)
    check("m04: April jumped +54.0% on March (promo starts)",
          m04["2026-04"][2] == 54.0)
    check("m04: June row (PKR 1,739,180, +13.62%)",
          m04["2026-06"][1:] == (1739180, 13.62), str(m04["2026-06"]))
    check("m04: monthly nets sum to PKR 7,715,820",
          sum(r[1] for r in results["m04"][1]) == 7715820)

    # m05 — YoY
    m05 = results["m05"][1][0]
    check("m05: 1 row", len(results["m05"][1]) == 1)
    check("m05: H1 2026 PKR 7,715,820 vs H1 2025 PKR 5,210,330, +48.09%",
          (m05[3], m05[5], m05[6]) == (7715820, 5210330, 48.09),
          str(m05))
    check("m05: comparing with the WHOLE of 2025 would be wrong "
          "(PKR 10,831,570 is not the prior half)",
          m05[5] != 10831570)

    # m06 — YTD
    m06 = {r[0]: r for r in results["m06"][1]}
    check("m06: 6 rows, one per month", len(results["m06"][1]) == 6)
    check("m06: YTD at March is PKR 2,921,940",
          m06["2026-03"][2] == 2921940)
    check("m06: YTD at June is PKR 7,715,820",
          m06["2026-06"][2] == 7715820)
    check("m06: YTD is a running total (never falls month to month)",
          all(m06[m][2] >= m06[p][2]
              for m, p in zip(sorted(m06)[1:], sorted(m06))))

    # m07 — Revenue Share
    m07 = results["m07"][1]
    check("m07: 4 rows, largest category first",
          [r[0] for r in m07]
          == ["Electronics", "Furniture", "Kitchen", "Stationery"])
    check("m07: Electronics PKR 3,559,950 (46.14%)",
          m07[0][1:] == (3559950, 46.14), str(m07[0]))
    check("m07: Stationery PKR 240,960 (3.12%)",
          m07[3][1:] == (240960, 3.12), str(m07[3]))
    check("m07: shares sum to 100.00",
          round(sum(r[2] for r in m07), 2) == 100.0)

    # m08 — Top Product
    m08 = results["m08"][1][0]
    check("m08: 1 row", len(results["m08"][1]) == 1)
    check("m08: Mechanical Keyboard PKR 1,486,650 (19.27%)",
          (m08[0], m08[2], m08[3])
          == ("Mechanical Keyboard", 1486650, 19.27), str(m08))
    check("m08: the top product is NOT the priciest (Office Chair "
          "is PKR 18,000 but only 3rd)",
          m08[0] != "Office Chair")

    # m09 — Repeat Customer Rate
    m09 = results["m09"][1][0]
    check("m09: 1 row", len(results["m09"][1]) == 1)
    check("m09: 251 customers, 159 repeat, 63.35%",
          (m09[3], m09[4], m09[5]) == (251, 159, 63.35), str(m09))

    # m10 — Target Variance
    m10 = {r[0]: r for r in results["m10"][1]}
    check("m10: 7 rows (6 months + TOTAL)",
          len(results["m10"][1]) == 7)
    check("m10: TOTAL row (actual 7715820, target 7850000, -1.71%)",
          m10["TOTAL"][1:] == (7715820, 7850000, -134180, -1.71),
          str(m10["TOTAL"]))
    check("m10: monthly variances",
          {m: m10[m][4] for m in sorted(m10) if m != "TOTAL"}
          == {"2026-01": -8.29, "2026-02": -15.71,
              "2026-03": -17.53, "2026-04": 12.89,
              "2026-05": -4.33, "2026-06": 15.95})
    check("m10: Q1 missed target 3 months running, promo months "
          "beat or nearly met it",
          all(m10[m][4] < 0 for m in ("2026-01", "2026-02", "2026-03"))
          and m10["2026-04"][4] > 0 and m10["2026-06"][4] > 0)

    # ================= reconciliation =================
    check("reconciliation: monthly sums = category sums = channel "
          "sums = H1 total",
          sum(v["net"] for m, v in monthly.items()
              if m.startswith("2026"))
          == sum(cat_net.values()) == sum(chan_net.values())
          == 7715820)
    check("reconciliation: m04 + m06 + m07 + m10 agree on H1 net",
          sum(r[1] for r in results["m04"][1])
          == sum(r[2] for r in results["m06"][1][-1:])
          == sum(r[1] for r in results["m07"][1])
          == m10["TOTAL"][1] == 7715820)
    check("reconciliation: gross - discount = net, per period",
          y25["gross"] - y25["discount"] == y25["net"]
          and h26["gross"] - h26["discount"] == h26["net"])
    check("reconciliation: net - cogs = profit, per period",
          y25["net"] - y25["cogs"] == y25["profit"]
          and h26["net"] - h26["cogs"] == h26["profit"])
    check("reconciliation: m01 total = m06 YTD at June",
          m01[3] == m06["2026-06"][2] == 7715820)
    check("reconciliation: AOV x orders = total revenue "
          "(within rounding: AOV is rounded to 2dp)",
          abs(m03[5] * m03[4] - 7715820) < 5)

    # ================= measure_results.csv =================
    mres = rows(OUT / "measure_results.csv")
    check("measure_results.csv: 10 rows", len(mres) == 10)
    check("measure_results.csv: every match is TRUE",
          all(r["match"] == "TRUE" for r in mres))
    check("measure_results.csv: expected == sql for every measure",
          all(r["expected_value"] == r["sql_value"] for r in mres))
    exp_values = {"M01": "7715820", "M02": "550", "M03": "14028.76",
                  "M04": "13.62", "M05": "48.09", "M06": "7715820",
                  "M07": "46.14", "M08": "1486650", "M09": "63.35",
                  "M10": "-1.71"}
    for r in mres:
        check(f"measure_results.csv {r['measure_id']} value "
              f"== {exp_values[r['measure_id']]}",
              r["expected_value"] == exp_values[r["measure_id"]],
              r["expected_value"])
    check("measure_results.csv: every row has a period and a note",
          all(r["period"] and r["note"] for r in mres))
    # The CSV carries the compact one-line form of each measure; the
    # .dax file carries the full VAR form. Both must contain the same
    # defining function call.
    core = {"M01": "SUM ( order_items[Net Revenue] )",
            "M02": "DISTINCTCOUNT ( orders[order_id] )",
            "M03": "DIVIDE ( [Total Revenue], [Total Orders] )",
            "M04": "PREVIOUSMONTH ( 'Date'[Date] )",
            "M05": "SAMEPERIODLASTYEAR ( 'Date'[Date] )",
            "M06": "TOTALYTD ( [Total Revenue], 'Date'[Date] )",
            "M07": "ALL ( products[category] )",
            "M08": "TOPN ( 1, ALL ( products[name] ), [Total Revenue] )",
            "M09": "VALUES ( orders[customer_code] )",
            "M10": "SUM ( targets[target_revenue_pkr] )"}
    dax_text = (ROOT / "dax" / "measures.dax").read_text()
    for r in mres:
        check(f"measure_results.csv {r['measure_id']} DAX contains "
              f"its defining function",
              core[r["measure_id"]] in r["dax"]
              and core[r["measure_id"]] in dax_text)

    # ================= summary.json =================
    summary = json.loads((OUT / "summary.json").read_text())
    exp_sum = {
        "orders_total": 1213, "orders_h1_2026": 550,
        "orders_2025": 663, "lines_total": 2224,
        "lines_h1_2026": 1016, "customers": 300, "products": 9,
        "gross_revenue_total_pkr": 19531600,
        "net_revenue_total_pkr": 18547390,
        "net_revenue_h1_2026_pkr": 7715820,
        "net_revenue_h1_2025_pkr": 5210330,
        "net_revenue_2025_pkr": 10831570,
        "top_product": "Mechanical Keyboard",
        "top_product_net_pkr": 1486650,
        "top_product_share_pct": 19.27,
        "repeat_customers": 159,
        "customers_with_orders_h1_2026": 251,
        "target_h1_2026_pkr": 7850000,
        "target_variance_h1_2026_pkr": -134180,
    }
    for k, v in exp_sum.items():
        check(f"summary.json {k} == {v}", summary.get(k) == v,
              f"got {summary.get(k)}")
    for mid, v in exp_values.items():
        got = summary.get("measures", {}).get(mid.lower(), {})
        check(f"summary.json measures.{mid.lower()} value == {v}",
              str(got.get("value")) == v, str(got.get("value")))
    check("summary.json monthly net revenue H1 2026",
          summary.get("monthly_net_revenue_pkr")
          == {m: v["net"] for m, v in monthly.items()
              if m.startswith("2026")})
    check("summary.json monthly MoM",
          summary.get("monthly_mom_change_pct") == mom)
    check("summary.json YTD revenue",
          summary.get("ytd_revenue_pkr") == ytd)
    check("summary.json category revenue",
          summary.get("net_revenue_by_category_pkr") == dict(cat_net))
    check("summary.json category shares",
          summary.get("revenue_share_pct_by_category")
          == {k: pct(v, 7715820) for k, v in cat_net.items()})
    check("summary.json target variance monthly",
          summary.get("target_variance_monthly")
          == {m: {"actual_pkr": monthly[m]["net"],
                  "target_pkr": tgt[m],
                  "variance_pkr": monthly[m]["net"] - tgt[m],
                  "variance_pct": var[m]}
              for m in var})
    check("summary.json measure row counts",
          summary.get("measure_rows")
          == {"m01": 1, "m02": 1, "m03": 1, "m04": 6, "m05": 1,
              "m06": 6, "m07": 4, "m08": 1, "m09": 1, "m10": 7})

    # ================= measure CSV headers =================
    exp_headers = {
        "m01": ["measure_id", "measure_name", "period",
                "total_revenue_pkr"],
        "m02": ["measure_id", "measure_name", "period",
                "total_orders"],
        "m03": ["measure_id", "measure_name", "period",
                "total_revenue_pkr", "total_orders",
                "avg_order_value_pkr"],
        "m04": ["month", "net_pkr", "mom_net_change_pct"],
        "m05": ["measure_id", "measure_name", "period_current",
                "revenue_current_pkr", "period_prior",
                "revenue_prior_pkr", "yoy_growth_pct"],
        "m06": ["month", "net_pkr", "ytd_revenue_pkr"],
        "m07": ["category", "net_pkr", "share_pct"],
        "m08": ["product_name", "category", "net_pkr", "share_pct"],
        "m09": ["measure_id", "measure_name", "period",
                "customers_with_orders", "repeat_customers",
                "repeat_rate_pct"],
        "m10": ["month", "actual_pkr", "target_pkr", "variance_pkr",
                "variance_pct"],
    }
    for num, slug in slugs:
        got = list(rows(OUT / f"measure_{num[1:]}_{slug}.csv")[0].keys())
        check(f"measure {num} CSV header", got == exp_headers[num],
              f"got {got}")

    # ================= dax/measures.dax =================
    dax = (ROOT / "dax" / "measures.dax").read_text()
    check("measures.dax exists and is substantial",
          len(dax) > 5_000, str(len(dax)))
    dax_signatures = {
        "M01": "SUM ( order_items[Net Revenue] )",
        "M02": "DISTINCTCOUNT ( orders[order_id] )",
        "M03": "DIVIDE ( [Total Revenue], [Total Orders] )",
        "M04": "PREVIOUSMONTH ( 'Date'[Date] )",
        "M05": "SAMEPERIODLASTYEAR ( 'Date'[Date] )",
        "M06": "TOTALYTD ( [Total Revenue], 'Date'[Date] )",
        "M07": "ALL ( products[category] )",
        "M08": "TOPN ( 1, ALL ( products[name] ), [Total Revenue] )",
        "M09": "VALUES ( orders[customer_code] )",
        "M10": "SUM ( targets[target_revenue_pkr] )",
    }
    for mid, sig in dax_signatures.items():
        check(f"measures.dax contains {mid} DAX ({sig[:40]}...)",
              sig in dax)
    check("measures.dax contains the Net Revenue calculated column",
          "RELATED ( orders[discount_pct] )" in dax)
    check("measures.dax contains the Date table (CALENDAR)",
          "CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2026, 6, 30 ) )"
          in dax)
    check("measures.dax carries one COMMON MISTAKE per measure "
          "(plus one for the Net Revenue column)",
          dax.count("COMMON MISTAKE") == 11,
          str(dax.count("COMMON MISTAKE")))
    check("measures.dax carries one WHEN TO USE per measure",
          dax.count("WHEN TO USE") == 10,
          str(dax.count("WHEN TO USE")))
    dax_values = ["7,715,820", "14,028.76", "13.62%", "48.09%",
                  "46.14%", "1,486,650", "63.35%", "-1.71%",
                  "5,210,330", "1,739,180", "1,530,690"]
    for v in dax_values:
        check(f"measures.dax carries verified value {v!r}", v in dax)
    check("measures.dax never claims real client work",
          "never claimed as real client work" in dax.lower())
    check("measures.dax M08 names the Wireless Mouse as most units",
          "Wireless Mouse sells the" in dax
          and "most units (225)" in dax)
    check("measures.dax never says the volume roughly doubled",
          "roughly doubl" not in dax)

    # ================= build guide =================
    guide = (OUT / "powerbi_build_guide.md").read_text()
    check("build guide exists and is substantial",
          len(guide) > 5_000, str(len(guide)))
    for step in ("Step 1", "Step 2", "Step 3", "Step 4", "Step 5",
                 "Step 6", "Step 7"):
        check(f"build guide has {step}", step in guide)
    for needle in ["7,715,820", "14,028.76", "13.62%", "48.09%",
                   "46.14%", "1,486,650", "63.35%", "-1.71%",
                   "5,210,330", "1,016 lines", "1,213 orders",
                   "2,224 lines", "targets[month]", "'Date'[Date]",
                   "model_diagram.png", "CALENDAR"]:
        check(f"build guide contains {needle!r}", needle in guide)
    for mid in ("M01", "M02", "M03", "M04", "M05", "M06", "M07",
                "M08", "M09", "M10"):
        check(f"build guide covers {mid}", mid in guide)
    check("build guide carries the SAMPLE disclaimer",
          "SAMPLE / DEMO data only" in guide)
    check("build guide never claims real client work",
          "never claimed as real client" in guide.lower())
    check("build guide check table has all 10 expected values",
          all(v in guide for v in
              ["PKR 7,715,820", "550", "PKR 14,028.76", "+13.62%",
               "+48.09%", "46.14%", "PKR 1,486,650", "63.35%",
               "-1.71%"]))
    check("build guide DAX matches measures.dax for M01",
          "SUM ( order_items[Net Revenue] )" in guide)
    check("build guide DAX matches measures.dax for M10",
          "SUM ( targets[target_revenue_pkr] )" in guide)
    check("build guide states the ~70% volume rise, not a doubling",
          "rose about 70% on Q1" in guide
          and "roughly doubled" not in guide)
    # The PDF story in build.py repeats the guide-tail paragraphs in
    # prose form (reportlab cannot render the Markdown) — pin the
    # shared wording at the source so the two copies cannot drift.
    build_src = (ROOT / "src" / "build.py").read_text()
    check("build.py never says the volume roughly doubled (MD + PDF)",
          "roughly doubl" not in build_src)

    # Guide-guard (18 Dec 2026): step 2/3 must carry the full model,
    # incl. 'Date'[Date] -> orders[order_date]; without it the Date
    # table cannot filter orders. Pin MD guide + PDF story source.
    check("build guide lists 'Date'[Date] -> orders[order_date] 1-*",
          "| `'Date'[Date]` | `orders[order_date]` | 1–* |" in guide)
    check("build guide lists 'Date'[Date] -> targets[month] 1-1",
          "| `'Date'[Date]` | `targets[month]` | 1–1" in guide)
    check("build guide step 2 one-to-many direction is correct",
          "| `customers[customer_code]` | `orders[customer_code]` |"
          in guide
          and "| `orders[customer_code]` | `customers" not in guide)
    check("build.py PDF story carries Date->orders relationship",
          "orders[order_date] (1" in build_src)
    check("build.py PDF story carries the corrected ~70% wording",
          build_src.count("rose about 70% on Q1") == 2)
    check("build.py never says the Notebook Set sells the most units",
          "Notebook Set sells the most units" not in build_src)

    # ================= README.md / data/README.md ================
    readme = (ROOT / "README.md").read_text()
    data_readme = (ROOT / "data" / "README.md").read_text()
    for label, text in [("README.md", readme),
                        ("data/README.md", data_readme)]:
        for needle in ["7,715,820", "48.09%", "63.35%", "-1.71%",
                       "1,213", "2,224", "550"]:
            check(f"{label} contains {needle!r}", needle in text)
        check(f"{label} carries the SAMPLE disclaimer",
              "SAMPLE" in text)
        check(f"{label} never claims real client work",
              "never claimed as real client" in text.lower())
    check("README.md has the 10-measure table",
          all(m in readme for m in
              ("Total Revenue", "Total Orders", "Average Order Value",
               "MoM Revenue Growth", "YoY Revenue Growth",
               "YTD Revenue", "Revenue Share", "Top Product Revenue",
               "Repeat Customer Rate", "Target Variance")))
    check("README.md states the DAX demand signal (54.5%)",
          "54.5%" in readme)
    check("data/README.md states the 18-month reason (YoY needs a "
          "prior year)", "prior year" in data_readme.lower())
    check("data/README.md lists the H1 2026 monthly nets",
          "1,739,180" in data_readme)
    check("data/README.md states the Q2/Q1 order counts (345 vs 205)",
          "Q2 orders 345 vs Q1 205" in data_readme)
    check("data/README.md never says the volume roughly doubled",
          "roughly doubl" not in data_readme)
    check("README.md names the Wireless Mouse as most-sold by units",
          "most-sold by units is the Wireless Mouse" in readme)

    # ================= chart PNGs + PDF =================
    pngs = ["chart_monthly_revenue_mom.png",
            "chart_category_share.png", "chart_ytd_revenue.png",
            "chart_target_vs_actual.png", "model_diagram.png"]
    for name in pngs:
        p = OUT / name
        check(f"{name} exists and is over 10 KB",
              p.exists() and p.stat().st_size > 10_000,
              str(p.stat().st_size if p.exists() else 0))
        if p.exists():
            data = p.read_bytes()
            check(f"{name} has a valid PNG signature",
                  data[:8] == b"\x89PNG\r\n\x1a\n")
            w, h = struct.unpack(">II", data[16:24])
            check(f"{name} is at least 800x500 px",
                  w >= 800 and h >= 500, f"{w}x{h}")
    pdf = OUT / "powerbi_build_guide.pdf"
    check("build-guide PDF exists and is over 2 KB",
          pdf.exists() and pdf.stat().st_size > 2_000,
          str(pdf.stat().st_size if pdf.exists() else 0))
    if pdf.exists():
        data = pdf.read_bytes()
        check("build-guide PDF starts with %PDF",
              data[:5] == b"%PDF-")
        check("build-guide PDF ends with %%EOF",
              b"%%EOF" in data[-64:])
        check("build-guide PDF has exactly 4 pages (README claims 4)",
              len(re.findall(rb"/Type\s*/Page[^s]", data)) == 4,
              f"found {len(re.findall(rb'/Type\s*/Page[^s]', data))}")

    # ================= generator determinism =================
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        proc = subprocess.run(
            [sys.executable, str(ROOT / "src" / "generate_data.py"),
             "--out-dir", str(td)],
            capture_output=True, text=True)
        check("generator re-runs cleanly", proc.returncode == 0,
              proc.stderr[-300:])
        if proc.returncode == 0:
            for src in sorted(RAW.glob("*.csv")):
                regen = td / src.name
                check(f"generator deterministic: {src.name}",
                      regen.exists()
                      and hashlib.sha256(src.read_bytes()).hexdigest()
                      == hashlib.sha256(regen.read_bytes()).hexdigest())

    # ================= build reproducibility =================
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(OUT.glob("measure_*.csv"))}
    before_sum = hashlib.sha256(
        (OUT / "summary.json").read_bytes()).hexdigest()
    before_guide = hashlib.sha256(
        (OUT / "powerbi_build_guide.md").read_bytes()).hexdigest()
    proc = subprocess.run(
        [sys.executable, str(ROOT / "src" / "build.py")],
        capture_output=True, text=True, cwd=str(ROOT))
    check("build.py re-runs cleanly", proc.returncode == 0,
          proc.stderr[-300:])
    if proc.returncode == 0:
        after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted(OUT.glob("measure_*.csv"))}
        check("build is reproducible (measure CSVs stable)",
              after == before)
        check("build is reproducible (summary.json stable)",
              hashlib.sha256(
                  (OUT / "summary.json").read_bytes()).hexdigest()
              == before_sum)
        check("build is reproducible (guide md stable)",
              hashlib.sha256(
                  (OUT / "powerbi_build_guide.md").read_bytes()
                  ).hexdigest() == before_guide)
        check("build re-run still writes charts + diagram + PDF",
              all((OUT / n).exists() for n in pngs)
              and pdf.exists())

    # ================= repo furniture =================
    check("requirements.txt names matplotlib + numpy + reportlab",
          all(x in (ROOT / "requirements.txt").read_text()
              for x in ("matplotlib", "numpy", "reportlab")))
    check(".gitignore excludes *.db",
          "*.db" in (ROOT / ".gitignore").read_text())
    check(".gitignore excludes __pycache__",
          "__pycache__" in (ROOT / ".gitignore").read_text())
    check("data/README.md exists", (ROOT / "data" / "README.md").exists())
    check("data/schema.sql exists", (ROOT / "data" / "schema.sql").exists())
    check("run_tests.py exists", (ROOT / "src" / "run_tests.py").exists())
    check("dax/measures.dax exists",
          (ROOT / "dax" / "measures.dax").exists())
    check("all 10 sql files exist",
          len(list(SQL.glob("m*.sql"))) == 10)
    check("all 10 measure CSVs exist",
          len(list(OUT.glob("measure_*.csv"))) == 11)  # 10 + results
    check("no measure CSV is empty",
          all(p.stat().st_size > 0
              for p in OUT.glob("measure_*.csv")))
    check("README.md exists and is substantial",
          (ROOT / "README.md").stat().st_size > 5_000)

    # regression: requirements are pinned (reproducible install)
    _req = (ROOT / "requirements.txt").read_text()
    check("requirements.txt pins matplotlib/numpy/reportlab",
          all(x in _req for x in ("matplotlib==", "numpy==", "reportlab==")))
    # ================= suite size floor + README count ==============
    # The README states the exact check count; these two checks keep
    # that claim true — a future shrink below the known-good size, or
    # a README that still quotes the old count, fails loudly instead
    # of silently going stale.
    check("suite size floor: at least 320 checks",
          PASSED + len(FAILED) >= 320)
    expected_total = PASSED + len(FAILED) + 1
    check("README.md states the exact check count",
          f"{expected_total} checks" in readme,
          f"README should say {expected_total} checks")

    print(f"{PASSED} checks passed, {len(FAILED)} failed")
    if FAILED:
        print("FAILURES:")
        for f in FAILED:
            print(" -", f)

    (OUT / "test_results.json").write_text(json.dumps({
        "checks_passed": PASSED,
        "checks_failed": len(FAILED),
        "failed": FAILED,
        "total": PASSED + len(FAILED),
    }, indent=2) + "\n")
    print(f"wrote outputs/test_results.json "
          f"({PASSED} passed, {len(FAILED)} failed)")
    con.close()
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
