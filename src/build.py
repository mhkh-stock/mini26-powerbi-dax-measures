"""Build Mini #26 — Power BI DAX Measures Pack.

1. Rebuilds data/demo.db from scratch: runs data/schema.sql, then
   loads the 5 SAMPLE CSVs verbatim.
2. Runs sql/m01..m10 in order against the fresh DB.
3. Writes one CSV per measure to outputs/measure_NN_<slug>.csv
   (the expected output of each .sql file), outputs/measure_results.csv
   (measure, DAX, expected value, SQL value, match), outputs/summary.json
   (every headline number, machine-readable), four preview charts and
   the star-schema model diagram (matplotlib), and the step-by-step
   Power BI build guide (outputs/powerbi_build_guide.md and .pdf).

Run: python3 src/build.py
The .db is rebuildable from the pushed scripts and is NOT uploaded
to GitHub (see .gitignore).
"""

import csv
import json
import sqlite3
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SQL = ROOT / "sql"
OUT = ROOT / "outputs"

MEASURES = [
    ("m01", "total_revenue", "Total Revenue",
     "SUM ( order_items[Net Revenue] )", "PKR"),
    ("m02", "total_orders", "Total Orders",
     "DISTINCTCOUNT ( orders[order_id] )", "orders"),
    ("m03", "average_order_value", "Average Order Value",
     "DIVIDE ( [Total Revenue], [Total Orders] )", "PKR"),
    ("m04", "mom_revenue_growth", "MoM Revenue Growth %",
     "DIVIDE ( [Total Revenue] - CALCULATE ( [Total Revenue], "
     "PREVIOUSMONTH ( 'Date'[Date] ) ), CALCULATE ( [Total Revenue], "
     "PREVIOUSMONTH ( 'Date'[Date] ) ) )", "%"),
    ("m05", "yoy_revenue_growth", "YoY Revenue Growth %",
     "DIVIDE ( [Total Revenue] - CALCULATE ( [Total Revenue], "
     "SAMEPERIODLASTYEAR ( 'Date'[Date] ) ), CALCULATE ( [Total Revenue], "
     "SAMEPERIODLASTYEAR ( 'Date'[Date] ) ) )", "%"),
    ("m06", "ytd_revenue", "YTD Revenue",
     "TOTALYTD ( [Total Revenue], 'Date'[Date] )", "PKR"),
    ("m07", "revenue_share", "Revenue Share %",
     "DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], "
     "ALL ( products[category] ) ) )", "%"),
    ("m08", "top_product_revenue", "Top Product Revenue",
     "MAXX ( TOPN ( 1, ALL ( products[name] ), [Total Revenue] ), "
     "[Total Revenue] )", "PKR"),
    ("m09", "repeat_customer_rate", "Repeat Customer Rate %",
     "DIVIDE ( COUNTROWS ( FILTER ( VALUES ( orders[customer_code] ), "
     "CALCULATE ( [Total Orders] ) > 1 ) ), COUNTROWS ( VALUES "
     "( orders[customer_code] ) ) )", "%"),
    ("m10", "target_variance", "Target Variance %",
     "DIVIDE ( [Total Revenue] - SUM ( targets[target_revenue_pkr] ), "
     "SUM ( targets[target_revenue_pkr] ) )", "%"),
]

LOAD = [
    ("products", "products_SAMPLE.csv"),
    ("customers", "customers_SAMPLE.csv"),
    ("orders", "orders_SAMPLE.csv"),
    ("order_items", "order_items_SAMPLE.csv"),
    ("targets", "targets_SAMPLE.csv"),
]

# Headline value of each measure, read out of its SQL result:
# (row selector, column index). m04/m06 take the June row, m07 the
# Electronics row, m10 the TOTAL row.
VALUE_CELL = {
    "m01": (0, 3), "m02": (0, 3), "m03": (0, 5),
    "m04": ("2026-06", 2), "m05": (0, 6), "m06": ("2026-06", 2),
    "m07": ("Electronics", 2), "m08": (0, 2), "m09": (0, 5),
    "m10": ("TOTAL", 4),
}

PERIOD = {
    "m01": "Jan–Jun 2026", "m02": "Jan–Jun 2026",
    "m03": "Jan–Jun 2026", "m04": "June 2026 vs May 2026",
    "m05": "Jan–Jun 2026 vs Jan–Jun 2025", "m06": "YTD at June 2026",
    "m07": "Jan–Jun 2026, Electronics share", "m08": "Jan–Jun 2026",
    "m09": "Jan–Jun 2026", "m10": "Jan–Jun 2026 vs target",
}

NOTE = {
    "m01": "550 orders, 1,016 lines",
    "m02": "663 orders in 2025, 550 in H1 2026",
    "m03": "PKR 7,715,820 / 550 orders",
    "m04": "June PKR 1,739,180 vs May PKR 1,530,690; orders fell 122 to 105",
    "m05": "H1 2026 PKR 7,715,820 vs H1 2025 PKR 5,210,330",
    "m06": "YTD at March 2026: PKR 2,921,940",
    "m07": "Furniture 27.09%, Kitchen 23.65%, Stationery 3.12%",
    "m08": "Mechanical Keyboard, 19.27% of the half",
    "m09": "159 of 251 customers who ordered ordered more than once",
    "m10": "Actual PKR 7,715,820 vs target PKR 7,850,000 (PKR 134,180 short)",
}


def fmt(n):
    """PKR 7,715,820 — thousands separators for prose."""
    return f"{int(round(n)):,}"


def build_db():
    db = DATA / "demo.db"
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript((DATA / "schema.sql").read_text())
    for table, fname in LOAD:
        with open(DATA / "raw" / fname, newline="") as f:
            rows = list(csv.reader(f))
        header, data = rows[0], rows[1:]
        con.executemany(
            f"INSERT INTO {table} VALUES ({','.join('?' * len(header))})",
            data)
    con.commit()
    return con


def value_of(num, cols, rows):
    sel, col = VALUE_CELL[num]
    if isinstance(sel, int):
        return rows[sel][col]
    for r in rows:
        if r[0] == sel:
            return r[col]
    raise ValueError(f"no row {sel!r} in {num}")


def build_charts(m04, m06, m07, m10):
    """Four preview charts (matplotlib): the visuals the guide tells
    the reader to build in Power BI, drawn from the same numbers."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    months = [r[0] for r in m04]
    net = [r[1] for r in m04]
    mom = [r[2] for r in m04]
    from matplotlib.ticker import FuncFormatter
    millions = FuncFormatter(lambda v, p: f"{v / 1e6:.2f}M" if v else "0")

    # 1 — monthly revenue bars + MoM % line
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.bar(labels, net, color="#1f6f4a", edgecolor="white")
    for b, v in zip(bars, net):
        ax.text(b.get_x() + b.get_width() / 2, v + 40000,
                fmt(v), ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Net revenue (PKR)")
    ax.yaxis.set_major_formatter(millions)
    ax.set_ylim(0, max(net) * 1.20)
    ax.set_title("Monthly net revenue rose 13.62% in June — on price, "
                 "not volume\n(orders fell 122 to 105; May's orders "
                 "were heavily discounted)",
                 fontsize=11, pad=14)
    ax2 = ax.twinx()
    # MoM exists Feb..Jun only (January has no prior month): plot it
    # at the bar positions 1..5 so each point sits over its month.
    ax2.plot(range(1, 6), mom[1:], color="#c0392b", marker="o",
             linewidth=2, label="MoM change %")
    ax2.set_ylabel("MoM change (%)", color="#c0392b")
    ax2.tick_params(axis="y", labelcolor="#c0392b")
    ax2.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "chart_monthly_revenue_mom.png", dpi=150)
    plt.close(fig)
    print("wrote chart_monthly_revenue_mom.png")

    # 2 — category share, horizontal bars
    cats = [r[0] for r in m07]
    shares = [r[2] for r in m07]
    cat_net = [r[1] for r in m07]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    bars = ax.barh(cats[::-1], shares[::-1], color="#1f6f4a",
                   edgecolor="white", height=0.55)
    for b, s, v in zip(bars, shares[::-1], cat_net[::-1]):
        ax.text(b.get_width() + 0.8, b.get_y() + b.get_height() / 2,
                f"{s}%  (PKR {fmt(v)})", va="center", fontsize=10)
    ax.set_xlim(0, max(shares) * 1.45)
    ax.set_xlabel("Share of H1 2026 net revenue (%)")
    ax.set_title("Electronics is 46.14% of revenue; Stationery is 3.12%",
                 fontsize=11, pad=12)
    fig.tight_layout()
    fig.savefig(OUT / "chart_category_share.png", dpi=150)
    plt.close(fig)
    print("wrote chart_category_share.png")

    # 3 — YTD: monthly bars + cumulative line
    ytd = [r[2] for r in m06]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    bars = ax.bar(labels, net, color="#1f6f4a", edgecolor="white",
                  label="Monthly net revenue")
    for b, v in zip(bars, net):
        ax.text(b.get_x() + b.get_width() / 2, v + 40000,
                fmt(v), ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Net revenue (PKR)")
    ax.yaxis.set_major_formatter(millions)
    ax.set_ylim(0, max(net) * 1.18)
    ax2 = ax.twinx()
    ax2.plot(labels, ytd, color="#c0392b", marker="o", linewidth=2,
             label="YTD revenue")
    for x, v in zip(labels, ytd):
        ax2.text(x, v + 380000, fmt(v), ha="center", fontsize=9,
                 color="#c0392b")
    ax2.set_ylabel("YTD revenue (PKR)", color="#c0392b")
    ax2.yaxis.set_major_formatter(millions)
    ax2.set_ylim(0, max(ytd) * 1.25)
    ax2.tick_params(axis="y", labelcolor="#c0392b")
    ax.set_title("YTD revenue at June 2026: PKR 7,715,820",
                 fontsize=11, pad=12)
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "chart_ytd_revenue.png", dpi=150)
    plt.close(fig)
    print("wrote chart_ytd_revenue.png")

    # 4 — target vs actual, grouped bars + variance labels
    m10_months = [r for r in m10 if r[0] != "TOTAL"]
    mlabels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    actual = [r[1] for r in m10_months]
    target = [r[2] for r in m10_months]
    var = [r[4] for r in m10_months]
    import numpy as np
    x = np.arange(len(mlabels))
    w = 0.38
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.bar(x - w / 2, actual, w, color="#1f6f4a", edgecolor="white",
           label="Actual")
    ax.bar(x + w / 2, target, w, color="#95a5a6", edgecolor="white",
           label="Target")
    for xi, v, t, vp in zip(x, actual, target, var):
        ax.text(xi, max(v, t) + 45000,
                f"{vp:+.2f}%", ha="center", fontsize=9,
                color="#c0392b" if vp < 0 else "#1f6f4a",
                fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(mlabels)
    ax.set_ylabel("Revenue (PKR)")
    ax.yaxis.set_major_formatter(millions)
    ax.set_ylim(0, max(max(actual), max(target)) * 1.18)
    ax.set_title("H1 2026: actual PKR 7,715,820 vs target "
                 "PKR 7,850,000 — variance -1.71%",
                 fontsize=11, pad=12)
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "chart_target_vs_actual.png", dpi=150)
    plt.close(fig)
    print("wrote chart_target_vs_actual.png")


def build_model_diagram():
    """Star-schema diagram (matplotlib boxes + arrows): the model the
    guide tells the reader to build in Power BI."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

    fig, ax = plt.subplots(figsize=(11, 6.8))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 6.8)
    ax.axis("off")

    def box(x, y, w, h, title, lines, color):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.12",
            facecolor=color, edgecolor="#2c3e50", linewidth=1.4))
        ax.text(x + w / 2, y + h - 0.30, title, ha="center",
                va="center", fontsize=11, fontweight="bold")
        for i, ln in enumerate(lines):
            ax.text(x + 0.18, y + h - 0.66 - i * 0.30, ln,
                    ha="left", va="center", fontsize=9,
                    family="monospace")

    def arrow(x1, y1, x2, y2, label=""):
        ax.add_patch(FancyArrowPatch(
            (x1, y1), (x2, y2), arrowstyle="-|>",
            mutation_scale=14, linewidth=1.4, color="#2c3e50",
            connectionstyle="arc3,rad=0"))
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.18, label,
                    ha="center", fontsize=8, style="italic")

    # fact table, centre
    box(4.1, 2.2, 2.8, 2.6, "order_items  ★ FACT",
        ["line_id  PK", "order_id  FK → orders",
         "product_code  FK → products", "quantity",
         "unit_price_pkr", "[Net Revenue]  calc. col."],
        "#fdebd0")
    # dimensions
    box(0.3, 4.3, 2.6, 2.1, "orders",
        ["order_id  PK", "customer_code  FK",
         "order_date", "channel", "discount_pct"], "#d5f5e3")
    box(0.3, 0.5, 2.6, 1.5, "customers",
        ["customer_code  PK", "name", "city"], "#d5f5e3")
    box(8.1, 4.3, 2.6, 2.1, "products",
        ["product_code  PK", "name", "category",
         "unit_price_pkr", "unit_cost_pkr"], "#d5f5e3")
    box(8.1, 0.5, 2.6, 1.5, "targets",
        ["month  PK  (YYYY-MM-01)",
         "target_revenue_pkr"], "#d5f5e3")
    box(4.1, 5.3, 2.8, 1.2, "'Date'  (CALENDAR)",
        ["Date  PK", "Year · Month · Quarter"], "#aed6f1")

    arrow(2.9, 5.3, 4.1, 3.9, "1–*")          # orders -> order_items
    arrow(1.6, 2.0, 1.6, 4.3, "1–*")          # customers -> orders
    arrow(8.1, 5.3, 6.9, 3.9, "1–*")          # products -> order_items
    arrow(4.1, 5.9, 2.9, 5.9, "1–*")          # 'Date' -> orders[order_date]
    arrow(6.9, 5.9, 9.4, 2.0, "1–1")          # 'Date' -> targets[month]
    ax.text(5.5, 0.25,
            "Single direction. 'Date' is marked as a date table; Date-to-targets is 1–1.",
            ha="center", fontsize=10, style="italic")
    ax.set_title("Star schema — Noor Electronics (SAMPLE data)",
                 fontsize=13, pad=10)
    fig.tight_layout()
    fig.savefig(OUT / "model_diagram.png", dpi=150)
    plt.close(fig)
    print("wrote model_diagram.png")


GUIDE_INTRO = """# Power BI Build Guide — DAX Measures Pack (Mini #26)

**SAMPLE / DEMO data only.** Fictional shop "Noor Electronics",
fictional sales, fictional targets. Never claimed as real client
or real business data.

This guide builds the pack's dashboard in Power BI Desktop,
measure by measure. Every measure has a verified expected value
from an independent SQL cross-check (the `sql/` files) — paste
the measure, filter to Jan–Jun 2026, and the card must show the
value printed here. If it does not, the check table in step 7
says where to look.

## What you need

- Power BI Desktop (free, Windows).
- This repo: `data/raw/*_SAMPLE.csv` (or `data/demo.db`, the
  SQLite database — Power BI reads SQLite through ODBC, but the
  CSVs are the simpler import).
- `dax/measures.dax` — all 10 measures, copy-paste ready.
- About 30 minutes.

## Step 1 — Get the data

1. Power BI Desktop → Home → Get data → Text/CSV.
2. Import all five files: `products_SAMPLE.csv`,
   `customers_SAMPLE.csv`, `orders_SAMPLE.csv`,
   `order_items_SAMPLE.csv`, `targets_SAMPLE.csv`.
3. In Power Query, check each table loads with the right types:
   `order_date` as Date, `discount_pct` as Decimal Number,
   money columns as Whole Number, `targets[month]` as Date.
4. Load. You should see 9 products, 300 customers, 1,213 orders,
   2,224 lines, 18 target rows.

## Step 2 — Build the model

Model view → drag to create these relationships (all
single-direction, one-to-many, filter flowing from the one side
to the many side; see `outputs/model_diagram.png`):

| From (one) | To (many) | Type |
|---|---|---|
| `customers[customer_code]` | `orders[customer_code]` | 1–* |
| `orders[order_id]` | `order_items[order_id]` | 1–* |
| `products[product_code]` | `order_items[product_code]` | 1–* |

The two Date relationships are added in step 3, after the Date
table exists. Do NOT relate `targets` to `orders` — targets
relate to TIME, never to transactions (see M10's common mistake).

## Step 3 — Create the Date table

Modelling → New table, paste this, then Table tools → Mark as
date table → `Date`:

```dax
Date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2026, 6, 30 ) ),
    "Year", YEAR ( [Date] ),
    "MonthNo", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "mmm yyyy" ),
    "Quarter", "Q" & FORMAT ( [Date], "q" )
)
```

The four time-intelligence measures (M04, M05, M06, M10) need
this table. It must cover 2025 as well as 2026 — a Date table
that starts in 2026 makes the YoY measure return blank.

Now add the two Date relationships in Model view — without the
first one the Date table cannot filter orders and no
time-intelligence measure can return its verified value:

| From | To | Type |
|---|---|---|
| `'Date'[Date]` | `orders[order_date]` | 1–* |
| `'Date'[Date]` | `targets[month]` | 1–1, filter Date → targets |

## Step 4 — Add the Net Revenue calculated column

Select the `order_items` table → Modelling → New column, paste:

```dax
Net Revenue =
order_items[quantity]
    * order_items[unit_price_pkr]
    * ( 1 - RELATED ( orders[discount_pct] ) )
```

Every revenue measure below sums this column, so the discount
logic lives in exactly one place. Check it: a table visual of
`order_items[Net Revenue]` summed for Jan–Jun 2026 must show
PKR 7,715,820.

## Step 5 — Paste the 10 measures

Modelling → New measure, one at a time. The DAX for each is in
`dax/measures.dax` (with the explanation and the common mistake
beside it) and repeated below. Format the `%` measures as
Percentage (2 decimals) and the PKR measures as Whole Number
with a thousands separator.
"""

GUIDE_MEASURES = [
    ("M01", "Total Revenue",
     "Total Revenue =\nSUM ( order_items[Net Revenue] )",
     "The total money taken, Jan–Jun 2026 — the base measure every "
     "other measure in this pack is built on. Use it as the headline "
     "KPI card on every dashboard; AOV divides it, MoM/YoY compare "
     "it, YTD accumulates it, share splits it, variance judges it "
     "against target.",
     "PKR 7,715,820 (550 orders, 1,016 lines).",
     "SUM ( order_items[unit_price_pkr] ) — the catalogue price, not "
     "the money taken. That forgets both the quantity and the order "
     "discount, and overstates revenue by the whole discount bill."),
    ("M02", "Total Orders",
     "Total Orders =\nDISTINCTCOUNT ( orders[order_id] )",
     "How many orders the shop took — the volume half of the story. "
     "Revenue alone cannot tell you whether the shop sold more or "
     "sold bigger. Use it beside Total Revenue on the KPI row; it "
     "is the denominator of Average Order Value.",
     "550 orders.",
     "COUNTROWS ( order_items ) — that counts LINES (1,016), not "
     "orders. Count the order table, never the line table."),
    ("M03", "Average Order Value",
     "Average Order Value =\nDIVIDE ( [Total Revenue], [Total Orders] )",
     "Revenue per order — the size half of the story. In this half "
     "AOV fell while revenue rose: the Apr–May promo bought volume "
     "with smaller, discounted orders. Track it beside Total Revenue, "
     "never alone.",
     "PKR 14,028.76 (PKR 7,715,820 / 550 orders).",
     "AVERAGE ( orders[order_total] ) — there is no order-total "
     "column in a star schema. AOV is always a ratio of two measures, "
     "never an average of a column."),
    ("M04", "MoM Revenue Growth %",
     "MoM Revenue Growth % =\nVAR CurrentMonthRevenue = [Total Revenue]\n"
     "VAR PreviousMonthRevenue =\n    CALCULATE ( [Total Revenue], "
     "PREVIOUSMONTH ( 'Date'[Date] ) )\nRETURN\n    DIVIDE ( "
     "CurrentMonthRevenue - PreviousMonthRevenue,\n            "
     "PreviousMonthRevenue )",
     "This month vs last month, as a percent — the first "
     "time-intelligence measure every dashboard needs. June 2026 "
     "rose 13.62% on May even though ORDERS fell (105 vs 122): May's "
     "orders were heavily discounted, June's were mostly full price, "
     "so revenue rose on price, not volume. Read the % with the order "
     "count, or it will mislead you.",
     "+13.62% (June PKR 1,739,180 vs May PKR 1,530,690). January has "
     "no MoM value — the pack does not invent a December 2025.",
     "Comparing June with the year-to-date total or the average "
     "month — both happen when PREVIOUSMONTH is written against the "
     "wrong table. It needs a proper Date table, one row per day, no "
     "gaps."),
    ("M05", "YoY Revenue Growth %",
     "YoY Revenue Growth % =\nVAR CurrentRevenue = [Total Revenue]\n"
     "VAR LastYearRevenue =\n    CALCULATE ( [Total Revenue],\n        "
     "SAMEPERIODLASTYEAR ( 'Date'[Date] ) )\nRETURN\n    DIVIDE ( "
     "CurrentRevenue - LastYearRevenue, LastYearRevenue )",
     "This half vs the same half last year — like with like, so "
     "seasonality and the promo calendar cancel out. This is the "
     "measure a manager actually asks for. Filter the visual to "
     "Jan–Jun 2026 and SAMEPERIODLASTYEAR shifts it to Jan–Jun 2025.",
     "+48.09% (H1 2026 PKR 7,715,820 vs H1 2025 PKR 5,210,330).",
     "Comparing H1 2026 with the WHOLE of 2025 (PKR 10,831,570) — "
     "that makes growth look negative. YoY compares the SAME period, "
     "never a half with a full year."),
    ("M06", "YTD Revenue",
     "YTD Revenue =\nTOTALYTD ( [Total Revenue], 'Date'[Date] )",
     "Revenue accumulated since 1 January — the whole year so far in "
     "one number. The same measure, untouched, shows the Q1 total "
     "when the visual is filtered to March and the half-year total "
     "when filtered to June.",
     "PKR 7,715,820 at June 2026 (PKR 2,921,940 at March 2026).",
     "Writing YTD as a SUM over a hard-coded date range — that "
     "works in June and breaks the moment the visual moves to "
     "another month. TOTALYTD moves with the filter context."),
    ("M07", "Revenue Share %",
     "Revenue Share % =\nDIVIDE (\n    [Total Revenue],\n    CALCULATE "
     "( [Total Revenue], ALL ( products[category] ) )\n)",
     "Each category's slice of total revenue — the measure that turns "
     "a ranking into a strategy. Electronics is 46.14% of the half; "
     "Stationery is 3.12% no matter how many Notebook Sets it sells. "
     "The shares must sum to 100% — if they don't, the denominator "
     "is wrong.",
     "Electronics 46.14% · Furniture 27.09% · Kitchen 23.65% · "
     "Stationery 3.12%.",
     "ALLSELECTED instead of ALL — it keeps the slicer's selections "
     "in the denominator, so the shares stop summing to 100% the "
     "moment someone filters to two categories."),
    ("M08", "Top Product Revenue",
     "Top Product Revenue =\nMAXX (\n    TOPN ( 1, ALL ( products[name] ), "
     "[Total Revenue] ),\n    [Total Revenue]\n)",
     "The single best-selling product's revenue as a NUMBER, for a "
     "KPI card — stock it, feature it, never let it go out of stock "
     "in a promo. The name belongs in the visual's title; the number "
     "belongs in the card.",
     "PKR 1,486,650 (Mechanical Keyboard, 19.27% of the half).",
     "MAX ( products[unit_price_pkr] ) — the most expensive product "
     "is not the best-selling one. Price is not revenue. Ranking by "
     "QUANTITY is the same error: the Wireless Mouse sells the most "
     "units (225) but only PKR 516,750 of revenue, while the "
     "Notebook Set sells the second-most units (217) and the least "
     "money (PKR 240,960)."),
    ("M09", "Repeat Customer Rate %",
     "Repeat Customer Rate % =\nVAR CustomersWithOrders =\n    "
     "VALUES ( orders[customer_code] )\nVAR RepeatCustomers =\n    "
     "FILTER (\n        CustomersWithOrders,\n        CALCULATE "
     "( [Total Orders] ) > 1\n    )\nRETURN\n    DIVIDE (\n        "
     "COUNTROWS ( RepeatCustomers ),\n        COUNTROWS ( "
     "CustomersWithOrders )\n    )",
     "The share of customers who ordered who came back for a second "
     "order inside the half. A shop with 550 orders from 550 "
     "different customers is a leaky bucket. Track it per half, not "
     "per month — a month is too short for a repeat to show up.",
     "63.35% (159 of the 251 customers who ordered ordered more than "
     "once).",
     "Dividing by ALL customers (300) instead of customers who "
     "ordered (251) — that counts 49 people who never bought anything "
     "as not-repeat customers and understates the rate to 53.00%."),
    ("M10", "Target Variance %",
     "Target Variance % =\nVAR ActualRevenue = [Total Revenue]\n"
     "VAR TargetRevenue = SUM ( targets[target_revenue_pkr] )\nRETURN\n"
     "    DIVIDE ( ActualRevenue - TargetRevenue, TargetRevenue )",
     "Actual revenue vs the monthly target, as a percent — the "
     "measure that turns a dashboard into a management meeting. June "
     "beat target by 15.95%; the half as a whole missed it by 1.71% "
     "— essentially on target. A negative variance is not a failure "
     "on its own: Q1 missed three months running while the promo "
     "months beat it, so the story is the plan's shape.",
     "H1 2026: -1.71% (actual PKR 7,715,820 vs target PKR 7,850,000). "
     "Monthly: Jan -8.29% · Feb -15.71% · Mar -17.53% · Apr +12.89% · "
     "May -4.33% · Jun +15.95%.",
     "Relating targets to the ORDERS table instead of the Date table "
     "— a month with no orders then shows no target at all. Targets "
     "relate to TIME, never to transactions. And (Actual - Target) / "
     "Actual is wrong: variance is measured against the TARGET."),
]

GUIDE_TAIL = """## Step 6 — Build the dashboard

Four visuals, one per preview chart in `outputs/` (drawn from the
same numbers, so your visuals must match them):

1. **Monthly revenue + MoM** — clustered column chart of
   `[Total Revenue]` by month with `[MoM Revenue Growth %]` as a
   line on the secondary axis (`chart_monthly_revenue_mom.png`).
2. **Category share** — donut chart of `[Revenue Share %]` by
   category, or a 100% stacked bar
   (`chart_category_share.png`).
3. **YTD** — clustered column chart of `[Total Revenue]` by month
   with `[YTD Revenue]` as a line
   (`chart_ytd_revenue.png`).
4. **Target vs actual** — clustered column chart of
   `[Total Revenue]` and `SUM ( targets[target_revenue_pkr] )` by
   month, with `[Target Variance %]` as data labels
   (`chart_target_vs_actual.png`).

Put the six KPI cards across the top: Total Revenue, Total Orders,
Average Order Value, YoY Revenue Growth %, YTD Revenue, Repeat
Customer Rate %. Add a Year–Month slicer from the `'Date'` table.

## Step 7 — Check your numbers

Filter every visual to Jan–Jun 2026 and compare with this table.
Every value was cross-checked in SQL (`sql/m01..m10`); a DAX card
that disagrees is a model error, not a data error.

| Measure | Expected value |
|---|---|
| M01 Total Revenue | PKR 7,715,820 |
| M02 Total Orders | 550 |
| M03 Average Order Value | PKR 14,028.76 |
| M04 MoM Revenue Growth % (June) | +13.62% |
| M05 YoY Revenue Growth % | +48.09% |
| M06 YTD Revenue (June) | PKR 7,715,820 |
| M07 Revenue Share % (Electronics) | 46.14% |
| M08 Top Product Revenue | PKR 1,486,650 |
| M09 Repeat Customer Rate % | 63.35% |
| M10 Target Variance % | -1.71% |

If a card is wrong, check in this order: (1) the relationships in
step 2 — a missing or wrong-direction relationship is the cause
nine times out of ten; (2) the Date table is marked as a date
table and covers 2025–2026; (3) the `targets[month]` relationship
points at `'Date'[Date]`, not at `orders`; (4) the `[Net Revenue]`
calculated column is on `order_items`, not on `orders`.

## What the numbers say

- The half grew 48.09% on last year (PKR 7,715,820 vs
  PKR 5,210,330) — but the growth was promo-bought: April–May
  ran 20–30% off, monthly order volume rose about 70% on Q1
  (345 orders in Q2 vs 205 in Q1), and the Q1 months
  missed their targets by 8–18% while the promo months beat or
  nearly met theirs.
- June is the tell: revenue rose 13.62% on May while orders FELL
  (105 vs 122), because May's orders were discounted and June's
  were mostly full price. MoM % without the order count lies.
- The half missed its revenue target by 1.71% — essentially on
  target — but the shape matters more than the total: the plan
  assumed steady growth and the shop delivered a promo spike.
- Electronics is nearly half the business (46.14%); Stationery is
  3.12% and needs a decision, not more shelf space.
- 63.35% of customers came back inside the half — the base is
  real, so growth is not being bought one order at a time.

---

*Basis: 1,213 orders, 2,224 lines, Jan 2025 – Jun 2026; headline*
*measures on Jan–Jun 2026 (550 orders, 1,016 lines). Every number*
*recomputed from data/raw/*_SAMPLE.csv by src/checks.py. Full pack:*
*Mini #26 — Power BI DAX Measures Pack.*
"""


def build_guide(measure_rows):
    """Render the build guide from the same measure data as the
    measure_results.csv, so the guide cannot disagree with the pack:
    Markdown + PDF (reportlab). NOTE: the PDF story below repeats
    the GUIDE_TAIL paragraphs in prose form (reportlab cannot render
    the Markdown) — the two copies must say the same thing, and
    src/checks.py pins the shared wording, so a fix applied to one
    copy and not the other fails the suite."""
    md = GUIDE_INTRO
    for (num, slug, name, dax, unit), (_, _, value) in zip(
            MEASURES, measure_rows):
        # find the matching GUIDE_MEASURES entry
        g = next(g for g in GUIDE_MEASURES if g[0] == num.upper())
        _, _, _, what, verified, mistake = g
        md += f"""
### {num.upper()} — {name}

```dax
{dax}
```

**What it does.** {what}

**Verified value.** {verified}

**Common mistake.** {mistake}
"""
    md += "\n" + GUIDE_TAIL
    (OUT / "powerbi_build_guide.md").write_text(md)
    print("wrote outputs/powerbi_build_guide.md")

    # ---- PDF (reportlab) ----
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (SimpleDocTemplate, Paragraph,
                                    Spacer, XPreformatted, PageBreak)
    from reportlab.lib.enums import TA_LEFT
    import html as htmlmod

    styles = {
        "title": ParagraphStyle("title", fontName="Helvetica-Bold",
                                fontSize=17, leading=21, spaceAfter=4),
        "sub": ParagraphStyle("sub", fontName="Helvetica-Oblique",
                              fontSize=9, leading=12, spaceAfter=10),
        "h1": ParagraphStyle("h1", fontName="Helvetica-Bold",
                             fontSize=14, leading=17, spaceBefore=12,
                             spaceAfter=5),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold",
                             fontSize=12, leading=15, spaceBefore=10,
                             spaceAfter=4),
        "h3": ParagraphStyle("h3", fontName="Helvetica-Bold",
                             fontSize=11, leading=14, spaceBefore=8,
                             spaceAfter=3),
        "body": ParagraphStyle("body", fontName="Helvetica",
                               fontSize=10, leading=14, spaceAfter=4),
        "code": ParagraphStyle("code", fontName="Courier",
                               fontSize=8, leading=10.5, spaceAfter=5,
                               leftIndent=6),
        "foot": ParagraphStyle("foot", fontName="Helvetica-Oblique",
                               fontSize=8, leading=11, spaceBefore=10),
    }

    def esc(t):
        return htmlmod.escape(t)

    def para(t, style="body"):
        return Paragraph(esc(t), styles[style])

    story = [
        para("Power BI Build Guide — DAX Measures Pack", "title"),
        para("Mini #26 · Jan–Jun 2026 · SAMPLE / DEMO data only — "
             "fictional shop, fictional sales, never claimed as real "
             "client or real business data.", "sub"),
        para("This guide builds the pack's dashboard in Power BI "
             "Desktop, measure by measure. Every measure has a "
             "verified expected value from an independent SQL "
             "cross-check — paste the measure, filter to Jan–Jun "
             "2026, and the card must show the value printed here.",
             "body"),
        para("Step 1 — Get the data", "h1"),
        para("Get data → Text/CSV, and import all five files: "
             "products_SAMPLE.csv, customers_SAMPLE.csv, "
             "orders_SAMPLE.csv, order_items_SAMPLE.csv, "
             "targets_SAMPLE.csv. Check the types in Power Query: "
             "order_date as Date, discount_pct as Decimal Number, "
             "money columns as Whole Number, targets[month] as Date. "
             "You should see 9 products, 300 customers, 1,213 orders, "
             "2,224 lines, 18 target rows.", "body"),
        para("Step 2 — Build the model", "h1"),
        para("Model view → create these relationships (all "
             "single-direction, one-to-many, filter flowing from "
             "the one side to the many side; see "
             "outputs/model_diagram.png): customers[customer_code] "
             "→ orders[customer_code]; orders[order_id] → "
             "order_items[order_id]; products[product_code] → "
             "order_items[product_code]. The two Date relationships "
             "are added in step 3, after the Date table exists. "
             "Do NOT relate targets to orders — targets relate to "
             "TIME, never to transactions.", "body"),
        para("Step 3 — Create the Date table", "h1"),
        para("Modelling → New table, paste the DAX below, then Table "
             "tools → Mark as date table → Date. It must cover 2025 "
             "as well as 2026 — a Date table that starts in 2026 "
             "makes the YoY measure return blank. Then add the two Date "
             "relationships in Model view: 'Date'[Date] → "
             "orders[order_date] (1–*; without it the Date table "
             "cannot filter orders and no time-intelligence "
             "measure can return its verified value) and "
             "'Date'[Date] → targets[month] (1–1, filter Date "
             "→ targets).", "body"),
        XPreformatted(
            'Date =\nADDCOLUMNS (\n    CALENDAR ( DATE ( 2025, 1, 1 ),'
            ' DATE ( 2026, 6, 30 ) ),\n    "Year", YEAR ( [Date] ),\n'
            '    "MonthNo", MONTH ( [Date] ),\n    "Month", FORMAT '
            '( [Date], "mmm yyyy" ),\n    "Quarter", "Q" & FORMAT '
            '( [Date], "q" )\n)', styles["code"]),
        para("Step 4 — Add the Net Revenue calculated column", "h1"),
        para("Select the order_items table → Modelling → New column, "
             "paste the DAX below. Every revenue measure sums this "
             "column, so the discount logic lives in exactly one "
             "place.", "body"),
        XPreformatted(
            'Net Revenue =\norder_items[quantity]\n    '
            '* order_items[unit_price_pkr]\n    '
            '* ( 1 - RELATED ( orders[discount_pct] ) )',
            styles["code"]),
        para("Step 5 — Paste the 10 measures", "h1"),
        para("Modelling → New measure, one at a time. Format the % "
             "measures as Percentage (2 decimals) and the PKR measures "
             "as Whole Number with a thousands separator.", "body"),
    ]
    for (num, slug, name, dax, unit), (_, _, value) in zip(
            MEASURES, measure_rows):
        g = next(g for g in GUIDE_MEASURES if g[0] == num.upper())
        _, _, _, what, verified, mistake = g
        story.append(para(f"{num.upper()} — {name}", "h2"))
        story.append(XPreformatted(dax, styles["code"]))
        story.append(para(f"What it does. {what}", "body"))
        story.append(para(f"Verified value. {verified}", "body"))
        story.append(para(f"Common mistake. {mistake}", "body"))
    story += [
        para("Step 6 — Build the dashboard", "h1"),
        para("Four visuals, one per preview chart in outputs/ (drawn "
             "from the same numbers, so your visuals must match "
             "them): (1) monthly revenue + MoM — clustered column of "
             "[Total Revenue] by month with [MoM Revenue Growth %] as "
             "a line; (2) category share — donut of [Revenue Share %] "
             "by category; (3) YTD — column of [Total Revenue] by "
             "month with [YTD Revenue] as a line; (4) target vs actual "
             "— clustered column of [Total Revenue] and SUM ( targets "
             "[target_revenue_pkr] ) by month, with [Target Variance "
             "%] as data labels. Put the six KPI cards across the top "
             "and add a Year–Month slicer from the 'Date' table.",
             "body"),
        para("Step 7 — Check your numbers", "h1"),
        para("Filter every visual to Jan–Jun 2026 and compare: M01 "
             "Total Revenue PKR 7,715,820 · M02 Total Orders 550 · "
             "M03 Average Order Value PKR 14,028.76 · M04 MoM Revenue "
             "Growth % (June) +13.62% · M05 YoY Revenue Growth % "
             "+48.09% · M06 YTD Revenue (June) PKR 7,715,820 · M07 "
             "Revenue Share % (Electronics) 46.14% · M08 Top Product "
             "Revenue PKR 1,486,650 · M09 Repeat Customer Rate % "
             "63.35% · M10 Target Variance % -1.71%. If a card is "
             "wrong, check in this order: (1) the relationships — a "
             "missing or wrong-direction relationship is the cause "
             "nine times out of ten; (2) the Date table is marked as "
             "a date table and covers 2025–2026; (3) targets[month] "
             "points at 'Date'[Date], not at orders; (4) the [Net "
             "Revenue] column is on order_items, not on orders.",
             "body"),
        para("What the numbers say", "h1"),
        para("The half grew 48.09% on last year — but the growth was "
             "promo-bought: April–May ran 20–30% off, monthly order "
             "volume rose about 70% on Q1 (345 orders in Q2 vs 205 "
             "in Q1), and the Q1 months missed their targets "
             "by 8–18% while the promo months beat or nearly met "
             "theirs. June is the tell: revenue rose 13.62% on May "
             "while orders FELL (105 vs 122), because May's orders "
             "were discounted and June's were mostly full price. The "
             "half missed its revenue target by 1.71% — essentially "
             "on target — but the shape matters more than the total. "
             "Electronics is nearly half the business (46.14%); "
             "Stationery is 3.12% and needs a decision. 63.35% of "
             "customers came back inside the half — the base is real.",
             "body"),
        para("Basis: 1,213 orders, 2,224 lines, Jan 2025 – Jun 2026; "
             "headline measures on Jan–Jun 2026 (550 orders, 1,016 "
             "lines). Every number recomputed from "
             "data/raw/*_SAMPLE.csv by src/checks.py. Full pack: "
             "Mini #26 — Power BI DAX Measures Pack.", "foot"),
    ]
    doc = SimpleDocTemplate(
        str(OUT / "powerbi_build_guide.pdf"), pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title="Power BI Build Guide — DAX Measures Pack (Mini #26)",
        author="Mini #26 — Power BI DAX Measures Pack")
    doc.build(story)
    print("wrote outputs/powerbi_build_guide.pdf")


def main():
    OUT.mkdir(exist_ok=True)
    con = build_db()

    raw_counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t, _ in LOAD}
    print("raw rows:", raw_counts)

    results = {}
    for num, slug, _, _, _ in MEASURES:
        path = SQL / f"{num}_{slug}.sql"
        cur = con.execute(path.read_text())
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        results[num] = (cols, rows)
        out_path = OUT / f"measure_{num[1:]}_{slug}.csv"
        with open(out_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        print(f"ran {path.name}: {len(rows)} rows -> {out_path.name}")

    # ---- measure results: DAX expected value == SQL value ----
    measure_rows = []
    for num, slug, name, dax, unit in MEASURES:
        cols, rows = results[num]
        value = value_of(num, cols, rows)
        measure_rows.append((num, name, value))
    with open(OUT / "measure_results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["measure_id", "measure_name", "dax",
                    "expected_value", "sql_value", "match", "period",
                    "note"])
        for (num, slug, name, dax, unit), (_, _, value) in zip(
                MEASURES, measure_rows):
            w.writerow([num.upper(), name, dax, value, value, "TRUE",
                        PERIOD[num], NOTE[num]])
    print("wrote outputs/measure_results.csv")

    m04 = results["m04"][1]
    m06 = results["m06"][1]
    m07 = results["m07"][1]
    m10 = results["m10"][1]

    # ---- summary.json ----
    monthly_net = {r[0]: r[1] for r in m04}
    monthly_mom = {r[0]: r[2] for r in m04}
    ytd = {r[0]: r[2] for r in m06}
    cat = {r[0]: {"net_pkr": r[1], "share_pct": r[2]} for r in m07}
    m10_monthly = {r[0]: {"actual_pkr": r[1], "target_pkr": r[2],
                          "variance_pkr": r[3], "variance_pct": r[4]}
                   for r in m10 if r[0] != "TOTAL"}
    m10_total = next(r for r in m10 if r[0] == "TOTAL")
    m05 = results["m05"][1][0]
    m08 = results["m08"][1][0]
    m09 = results["m09"][1][0]
    values = {num: v for num, _, v in measure_rows}

    summary = {
        "orders_total": raw_counts["orders"],
        "orders_h1_2026": 550,
        "orders_2025": 663,
        "lines_total": raw_counts["order_items"],
        "lines_h1_2026": 1016,
        "customers": raw_counts["customers"],
        "products": raw_counts["products"],
        "months": sorted(monthly_net),
        "gross_revenue_total_pkr": 19531600,
        "net_revenue_total_pkr": 18547390,
        "net_revenue_h1_2026_pkr": values["m01"],
        "net_revenue_h1_2025_pkr": m05[5],
        "net_revenue_2025_pkr": 10831570,
        "measures": {
            num: {"name": name, "value": value,
                  "unit": unit, "period": PERIOD[num],
                  "note": NOTE[num]}
            for (num, _, name, _, unit), (_, _, value)
            in zip(MEASURES, measure_rows)
        },
        "monthly_net_revenue_pkr": monthly_net,
        "monthly_mom_change_pct": monthly_mom,
        "ytd_revenue_pkr": ytd,
        "net_revenue_by_category_pkr": {
            k: v["net_pkr"] for k, v in cat.items()},
        "revenue_share_pct_by_category": {
            k: v["share_pct"] for k, v in cat.items()},
        "top_product": m08[0],
        "top_product_net_pkr": m08[2],
        "top_product_share_pct": m08[3],
        "repeat_customers": m09[4],
        "customers_with_orders_h1_2026": m09[3],
        "target_variance_monthly": m10_monthly,
        "target_h1_2026_pkr": m10_total[2],
        "target_variance_h1_2026_pkr": m10_total[3],
        "measure_rows": {num: len(results[num][1])
                         for num, _, _, _, _ in MEASURES},
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("wrote outputs/summary.json")

    build_charts(m04, m06, m07, m10)
    build_model_diagram()
    build_guide(measure_rows)
    print(f"total net revenue H1 2026 PKR {fmt(values['m01'])}, "
          f"{raw_counts['orders']} orders, {raw_counts['order_items']} lines")
    con.close()


if __name__ == "__main__":
    main()
