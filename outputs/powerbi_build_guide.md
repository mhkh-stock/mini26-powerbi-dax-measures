# Power BI Build Guide — DAX Measures Pack (Mini #26)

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

### M01 — Total Revenue

```dax
SUM ( order_items[Net Revenue] )
```

**What it does.** The total money taken, Jan–Jun 2026 — the base measure every other measure in this pack is built on. Use it as the headline KPI card on every dashboard; AOV divides it, MoM/YoY compare it, YTD accumulates it, share splits it, variance judges it against target.

**Verified value.** PKR 7,715,820 (550 orders, 1,016 lines).

**Common mistake.** SUM ( order_items[unit_price_pkr] ) — the catalogue price, not the money taken. That forgets both the quantity and the order discount, and overstates revenue by the whole discount bill.

### M02 — Total Orders

```dax
DISTINCTCOUNT ( orders[order_id] )
```

**What it does.** How many orders the shop took — the volume half of the story. Revenue alone cannot tell you whether the shop sold more or sold bigger. Use it beside Total Revenue on the KPI row; it is the denominator of Average Order Value.

**Verified value.** 550 orders.

**Common mistake.** COUNTROWS ( order_items ) — that counts LINES (1,016), not orders. Count the order table, never the line table.

### M03 — Average Order Value

```dax
DIVIDE ( [Total Revenue], [Total Orders] )
```

**What it does.** Revenue per order — the size half of the story. In this half AOV fell while revenue rose: the Apr–May promo bought volume with smaller, discounted orders. Track it beside Total Revenue, never alone.

**Verified value.** PKR 14,028.76 (PKR 7,715,820 / 550 orders).

**Common mistake.** AVERAGE ( orders[order_total] ) — there is no order-total column in a star schema. AOV is always a ratio of two measures, never an average of a column.

### M04 — MoM Revenue Growth %

```dax
DIVIDE ( [Total Revenue] - CALCULATE ( [Total Revenue], PREVIOUSMONTH ( 'Date'[Date] ) ), CALCULATE ( [Total Revenue], PREVIOUSMONTH ( 'Date'[Date] ) ) )
```

**What it does.** This month vs last month, as a percent — the first time-intelligence measure every dashboard needs. June 2026 rose 13.62% on May even though ORDERS fell (105 vs 122): May's orders were heavily discounted, June's were mostly full price, so revenue rose on price, not volume. Read the % with the order count, or it will mislead you.

**Verified value.** +13.62% (June PKR 1,739,180 vs May PKR 1,530,690). January has no MoM value — the pack does not invent a December 2025.

**Common mistake.** Comparing June with the year-to-date total or the average month — both happen when PREVIOUSMONTH is written against the wrong table. It needs a proper Date table, one row per day, no gaps.

### M05 — YoY Revenue Growth %

```dax
DIVIDE ( [Total Revenue] - CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( 'Date'[Date] ) ), CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( 'Date'[Date] ) ) )
```

**What it does.** This half vs the same half last year — like with like, so seasonality and the promo calendar cancel out. This is the measure a manager actually asks for. Filter the visual to Jan–Jun 2026 and SAMEPERIODLASTYEAR shifts it to Jan–Jun 2025.

**Verified value.** +48.09% (H1 2026 PKR 7,715,820 vs H1 2025 PKR 5,210,330).

**Common mistake.** Comparing H1 2026 with the WHOLE of 2025 (PKR 10,831,570) — that makes growth look negative. YoY compares the SAME period, never a half with a full year.

### M06 — YTD Revenue

```dax
TOTALYTD ( [Total Revenue], 'Date'[Date] )
```

**What it does.** Revenue accumulated since 1 January — the whole year so far in one number. The same measure, untouched, shows the Q1 total when the visual is filtered to March and the half-year total when filtered to June.

**Verified value.** PKR 7,715,820 at June 2026 (PKR 2,921,940 at March 2026).

**Common mistake.** Writing YTD as a SUM over a hard-coded date range — that works in June and breaks the moment the visual moves to another month. TOTALYTD moves with the filter context.

### M07 — Revenue Share %

```dax
DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], ALL ( products[category] ) ) )
```

**What it does.** Each category's slice of total revenue — the measure that turns a ranking into a strategy. Electronics is 46.14% of the half; Stationery is 3.12% no matter how many Notebook Sets it sells. The shares must sum to 100% — if they don't, the denominator is wrong.

**Verified value.** Electronics 46.14% · Furniture 27.09% · Kitchen 23.65% · Stationery 3.12%.

**Common mistake.** ALLSELECTED instead of ALL — it keeps the slicer's selections in the denominator, so the shares stop summing to 100% the moment someone filters to two categories.

### M08 — Top Product Revenue

```dax
MAXX ( TOPN ( 1, ALL ( products[name] ), [Total Revenue] ), [Total Revenue] )
```

**What it does.** The single best-selling product's revenue as a NUMBER, for a KPI card — stock it, feature it, never let it go out of stock in a promo. The name belongs in the visual's title; the number belongs in the card.

**Verified value.** PKR 1,486,650 (Mechanical Keyboard, 19.27% of the half).

**Common mistake.** MAX ( products[unit_price_pkr] ) — the most expensive product is not the best-selling one. Price is not revenue. Ranking by QUANTITY is the same error: the Wireless Mouse sells the most units (225) but only PKR 516,750 of revenue, while the Notebook Set sells the second-most units (217) and the least money (PKR 240,960).

### M09 — Repeat Customer Rate %

```dax
DIVIDE ( COUNTROWS ( FILTER ( VALUES ( orders[customer_code] ), CALCULATE ( [Total Orders] ) > 1 ) ), COUNTROWS ( VALUES ( orders[customer_code] ) ) )
```

**What it does.** The share of customers who ordered who came back for a second order inside the half. A shop with 550 orders from 550 different customers is a leaky bucket. Track it per half, not per month — a month is too short for a repeat to show up.

**Verified value.** 63.35% (159 of the 251 customers who ordered ordered more than once).

**Common mistake.** Dividing by ALL customers (300) instead of customers who ordered (251) — that counts 49 people who never bought anything as not-repeat customers and understates the rate to 53.00%.

### M10 — Target Variance %

```dax
DIVIDE ( [Total Revenue] - SUM ( targets[target_revenue_pkr] ), SUM ( targets[target_revenue_pkr] ) )
```

**What it does.** Actual revenue vs the monthly target, as a percent — the measure that turns a dashboard into a management meeting. June beat target by 15.95%; the half as a whole missed it by 1.71% — essentially on target. A negative variance is not a failure on its own: Q1 missed three months running while the promo months beat it, so the story is the plan's shape.

**Verified value.** H1 2026: -1.71% (actual PKR 7,715,820 vs target PKR 7,850,000). Monthly: Jan -8.29% · Feb -15.71% · Mar -17.53% · Apr +12.89% · May -4.33% · Jun +15.95%.

**Common mistake.** Relating targets to the ORDERS table instead of the Date table — a month with no orders then shows no target at all. Targets relate to TIME, never to transactions. And (Actual - Target) / Actual is wrong: variance is measured against the TARGET.

## Step 6 — Build the dashboard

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
