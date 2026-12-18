# Mini #26 — Power BI DAX Measures Pack: Full Documentation

I am Muhammad Hashir. This document explains the whole project in one place: what it is, what data it uses, how it is
built, what each measure returns, and what it does not do.

One point first, because it matters. The DAX in this pack has never been run inside Power BI. There is no `.pbix` file
in this repo. Every expected value was computed independently in SQL and recomputed again in Python from the raw CSV
files. The build guide then tells the reader exactly what each card must show in Power BI Desktop. So the numbers are
proven. The DAX execution in Power BI is not proven by anything in this repo.

All data in this pack is SAMPLE / DEMO data. The shop, the customers, the sales and the targets are invented. Nothing
here is real client work or real business data.

## 1. Overview

This is a teaching pack for Power BI DAX measures.

It contains the 10 measures I judge every sales dashboard needs:

1. Total Revenue
2. Total Orders
3. Average Order Value
4. MoM Revenue Growth %
5. YoY Revenue Growth %
6. YTD Revenue
7. Revenue Share %
8. Top Product Revenue
9. Repeat Customer Rate %
10. Target Variance %

Each measure ships in four forms:

- The DAX code, copy-paste ready, in `dax/measures.dax`.
- A plain-English note: what it does, when to use it, and the common mistake that breaks it.
- A verified expected value on the SAMPLE data.
- An independent SQL file in `sql/` that computes the same result from the same data, so the answer can be checked
  without trusting the DAX.

The pack also ships a step-by-step build guide, `outputs/powerbi_build_guide.md`, with the same guide as a 4-page PDF.
The guide takes the reader from five CSV files to a dashboard with six KPI cards and four visuals in about 30 minutes.
That time is my estimate in the guide. It is not a measured time.

2026. I call it H1 2026 in this document. The data runs for 18 months, January 2025 to June 2026. The extra year exists
      so the year-on-year measure compares two real halves. It does not compare against an invented baseline.

Who it is for:

- A learner who knows basic Power BI and wants the core measure set with worked answers.
- A data analyst who wants a reference for the filter-context traps behind each measure.
- Anyone reviewing my work who wants to see the numbers proved, not just claimed.

## 2. Business problem

The question this pack answers is simple:

"Which ten DAX measures does every Power BI dashboard need, and what should each one actually return?"

A dashboard card that shows a number is easy to build. A card that shows the right number is harder. Most DAX errors are
silent. The measure returns a value. The value looks plausible. It is still wrong.

The errors this pack is built around are the common ones: summing catalogue price instead of money taken; counting lines
as orders; averaging a column for AOV; time intelligence against a text month or gappy date table; comparing half a year
with a whole year as YoY; hard-coding a YTD date range; `ALLSELECTED` where `ALL` is needed so shares stop summing to
100%; ranking by price or units instead of revenue; dividing repeat customers by every customer including non-buyers;
and relating targets to orders instead of time.

So the pack does two jobs. It teaches the measures. And it proves each answer with SQL, so a wrong card in Power BI can
be spotted at once.

The SAMPLE shop also carries a small business story, planted on purpose so the measures have something to say. An April
to May 2026 discount promo lifts order volume. Revenue rises. Margin falls. June revenue rises again while orders fall,
because June orders are mostly full price. One category is weak. One channel is strong. The half misses its revenue
target by a small amount. Each thread is found by a measure, not asserted without one.

## 3. What it delivers

The pack delivers five things.

First, the measure library. `dax/measures.dax` holds one calculated column, the 10 measures, and the Date table
definition. Each measure carries its explanation, its verified value, and its common mistake beside the code.

Second, the SQL cross-checks. `sql/m01_total_revenue.sql` to `sql/m10_target_variance.sql` compute the same 10 results
in SQLite. Each file states the problem, the DAX it checks, the period, the expected result, and the common mistake.

Third, the expected outputs. `outputs/` holds one CSV per measure, one combined `measure_results.csv`, and
`summary.json` with every headline number in machine-readable form.

Fourth, the build guide and preview visuals. The guide builds the model and the dashboard step by step. Four chart PNGs
show the visuals the guide asks for, drawn from the same numbers. A model diagram PNG shows the star schema.

Fifth, the checks. `src/checks.py` recomputes every headline number from the raw CSV files and compares it against every
output. It runs 344 checks. All 344 pass.

Verified headline numbers, H1 2026 unless stated otherwise:

| Measure | Verified value |
|---|---|
| M01 Total Revenue | PKR 7,715,820 |
| M02 Total Orders | 550 orders |
| M03 Average Order Value | PKR 14,028.76 |
| M04 MoM Revenue Growth %, June vs May | +13.62% |
| M05 YoY Revenue Growth %, H1 2026 vs H1 2025 | +48.09% |
| M06 YTD Revenue at June 2026 | PKR 7,715,820 |
| M07 Revenue Share %, Electronics | 46.14% |
| M08 Top Product Revenue | PKR 1,486,650 |
| M09 Repeat Customer Rate % | 63.35% |
| M10 Target Variance % | -1.71% |

Supporting numbers behind those values:

- Full period, January 2025 to June 2026: 1,213 orders, 2,224 order lines, 3,319 units.
- H1 2026: 550 orders, 1,016 lines, 1,511 units.
- Gross revenue, full period: PKR 19,531,600.
- Discounts given away, full period: PKR 984,210. That is 5.04% of gross.
- Net revenue, full period: PKR 18,547,390.
- Net revenue 2025: PKR 10,831,570 on 663 orders.
- Net revenue H1 2025: PKR 5,210,330 on 317 orders.
- Net revenue H1 2026: PKR 7,715,820 on 550 orders.
- Top product, H1 2026: Mechanical Keyboard, PKR 1,486,650, which is 19.27% of the half.
- Repeat customers, H1 2026: 159 of the 251 customers who ordered ordered more than once.
- Targets, H1 2026: PKR 7,850,000 planned against PKR 7,715,820 actual. The half is PKR 134,180 short.

Every number in this section was recomputed from the raw CSV files. Section 9 explains how. Section 11 gives the full
results with the monthly detail.

## 4. Data

All five data files are SAMPLE data. Each file name ends in `_SAMPLE.csv` so the label travels with the file.

The fictional shop is "Noor Electronics", a made-up Pakistani electronics store. It is the same shop, catalogue and
prices I used in earlier minis in this library, at a larger scale: 18 months instead of 6, and 300 customers instead of
60.

The data is generated by `src/generate_data.py` with a fixed seed, 20261126. Re-running the generator produces byte-
identical files. There is no network access and no live data source.

### The five files

`data/raw/products_SAMPLE.csv` — 9 rows, one per product.

| Column | Meaning |
|---|---|
| `product_code` | Product key, PRD-01 to PRD-09 |
| `name` | Product name |
| `category` | Electronics, Furniture, Kitchen or Stationery |
| `unit_price_pkr` | Catalogue price, PKR 1,200 to 18,000 |
| `unit_cost_pkr` | What the shop paid, PKR 650 to 11,500 |

The catalogue:

| Code | Product | Category | Price PKR | Cost PKR |
|---|---|---|---:|---:|
| PRD-01 | Wireless Mouse | Electronics | 2,500 | 1,400 |
| PRD-02 | Mechanical Keyboard | Electronics | 8,500 | 5,200 |
| PRD-03 | Laptop Stand | Electronics | 4,500 | 2,700 |
| PRD-04 | Office Chair | Furniture | 18,000 | 11,500 |
| PRD-05 | Desk Lamp | Furniture | 4,200 | 2,400 |
| PRD-06 | Notebook Set | Stationery | 1,200 | 650 |
| PRD-07 | Ceramic Mug Set | Kitchen | 3,200 | 1,800 |
| PRD-08 | Dinner Set 24pc | Kitchen | 14,500 | 9,200 |
| PRD-09 | Bluetooth Speaker | Electronics | 6,500 | 3,900 |

Electronics has 4 products. Furniture has 2. Kitchen has 2. Stationery has 1, the Notebook Set. That single cheap
product is why Stationery is the weak category in every share result.

`data/raw/customers_SAMPLE.csv` — 300 rows, one per customer.

| Column | Meaning |
|---|---|
| `customer_code` | Customer key, CUST-001 to CUST-300 |
| `name` | Fictional name. All 300 names are unique |
| `city` | One of 12 Pakistani cities |

Lahore is the largest city in the base with 64 customers. Karachi has 48. Islamabad has 33. The other nine cities hold
11 to 20 customers each. Names are built from 30 first names and 30 last names, shuffled with the fixed seed, so every
combination used is unique.

`data/raw/orders_SAMPLE.csv` — 1,213 rows, one per order.

| Column | Meaning |
|---|---|
| `order_id` | Order number, 1 to 1,213, in date order |
| `customer_code` | The buyer, CUST-001 to CUST-300 |
| `order_date` | ISO date, 2025-01-01 to 2026-06-30 |
| `channel` | Online, Phone or In-Store |
| `discount_pct` | Order-level discount: 0.00, 0.10, 0.20 or 0.30 |

The grain is one row per order. The discount lives on the order, not on the line. A real shop discounts some lines and
not others. Here the whole order shares one discount. That keeps the net revenue arithmetic clean enough to check by
hand.

Orders per month are fixed in the generator. 2025 runs 48 to 68 orders a month, 663 in the year. H1 2026 runs 65, 72 and
68 orders in January to March, then 118 in April, 122 in May and 105 in June. The April to May jump is the planted
promo.

`data/raw/order_items_SAMPLE.csv` — 2,224 rows, one per order line.

| Column | Meaning |
|---|---|
| `line_id` | Line number, 1 to 2,224 |
| `order_id` | The order the line belongs to |
| `product_code` | The product, PRD-01 to PRD-09 |
| `quantity` | Units on the line, 1 to 3 |
| `unit_price_pkr` | Price charged. Always the catalogue price |

The grain is one row per order line. An order has 1 to 3 lines: 432 orders have 1 line, 551 have 2 lines, 230 have 3
lines. Line quantities are 1 on 1,339 lines, 2 on 675 lines and 3 on 210 lines. The same product can appear on two lines
of one order, because each line is drawn on its own. Nothing in the schema stops that.

`data/raw/targets_SAMPLE.csv` — 18 rows, one per month.

| Column | Meaning |
|---|---|
| `month` | First day of the month, YYYY-MM-01 |
| `target_revenue_pkr` | Planned revenue for that month |

Targets run from PKR 750,000 in January 2025 to PKR 1,600,000 in May 2026. The 2025 targets total PKR 10,943,000. The H1
2026 targets total PKR 7,850,000. Targets were fixed from a planned growth path before any order was generated. They are
a plan, not a measurement. Actuals land above some months and below others.

### Money definitions

Every money figure in the pack follows the same definitions:

- Gross line revenue = quantity × unit price.
- Net line revenue = gross × (1 − order discount).
- Line cost = quantity × unit cost from the catalogue.
- Line profit = net revenue − line cost.

Net revenue is always a whole rupee. Every price is a multiple of PKR 100 and every discount is 0, 10, 20 or 30 percent.
The SQL and Python code still round each line, so the rule holds even if the data changes.

"Revenue" in every measure means net revenue, the money taken after discount. It never means gross and never means
profit. Profit and margin are computed in the checks as supporting figures. No measure in the pack reports profit.

### The planted story

The generator plants five story threads. Each one is discoverable by query.

1. A discount promo in April and May 2026. Most orders are 20 or 30 percent off. Monthly order volume rises about 70% on
   the first quarter: 345 orders in April to June against 205 in January to March.
2. Revenue up, margin down. The H1 2026 discount bill is PKR 754,380. The whole of 2025 gave away PKR 229,830.
3. June rises on price, not volume. June revenue is up 13.62% on May while orders fall from 122 to 105. May orders were
   heavily discounted. June orders were mostly full price.
4. One weak category and one strong channel. Stationery is 3.12% of H1 2026 net revenue. Online is 44.73%.
5. A real repeat rate. With 300 customers, the repeat rate is a measured 63.35%, not 100% by construction.

Discount menu by designed weights: 2025 is 80% full price, 20% at 10% off; Jan–Mar 2026 is 85%/15% at 10% off; Apr–May
2026 is 35% full price, 40% at 20% off, 25% at 30% off; Jun 2026 is 70% full price, 20% at 10% off, 10% at 20% off.
Realised shares differ by a few points; Apr–May realised 31.2% full price, 42.5% at 20% off, 26.2% at 30% off.

Channel weights in the generator are Online 40%, Phone 32% and In-Store 28%. Product sales weights are fixed per
product, from 7% for the Dinner Set to 16% for the Wireless Mouse.

`data/README.md` is the data dictionary. It repeats the column meanings, the planted story, the discount menu and the
verified totals.

## 5. Architecture / pipeline

The pipeline has four stages. Each stage is one script or one set of files. Nothing runs on a schedule. Everything is
run by hand.

```text
src/generate_data.py
    -> data/raw/*_SAMPLE.csv        (5 SAMPLE files)
src/build.py
    -> data/demo.db                 (SQLite, rebuilt from scratch)
    -> runs sql/m01..m10            (10 SQL cross-checks)
    -> outputs/measure_*.csv        (one CSV per measure)
    -> outputs/measure_results.csv  (DAX value vs SQL value)
    -> outputs/summary.json         (headline numbers)
    -> outputs/chart_*.png          (4 preview charts)
    -> outputs/model_diagram.png    (star schema diagram)
    -> outputs/powerbi_build_guide.md / .pdf
src/checks.py
    -> recomputes everything from the raw CSVs
    -> rebuilds the database and re-runs all 10 queries
    -> re-runs the generator and the build, compares outputs
    -> outputs/test_results.json    (344 checks)
src/run_tests.py
    -> runs checks.py, prints one PASS or FAIL line
```

Stage 1, generate. `src/generate_data.py` writes the five SAMPLE CSV files using only the standard library. The seed is
fixed, so output is byte-identical on every run. `--out-dir` writes elsewhere; the checks use it to prove determinism
without touching the real files.

Stage 2, build. `src/build.py` deletes `data/demo.db` if it exists, runs `data/schema.sql`, loads the five CSV files
verbatim, and runs the 10 SQL files in order. Each result becomes one measure CSV. Each headline value is read out of
its SQL result: the June row for MoM and YTD, the Electronics row for revenue share, the TOTAL row for target variance,
the single row for the rest. Those values fill `measure_results.csv` and `summary.json`. The build then draws four
charts and the model diagram with matplotlib and renders the guide as Markdown and PDF with reportlab.

Stage 3, check. `src/checks.py` is independent of the build. It recomputes every headline number from the raw CSV files,
rebuilds the database, re-runs all 10 SQL files against the shipped outputs, checks the DAX file, guide, READMEs, charts
and PDF, and re-runs the generator and build to prove reproducibility. Section 9 lists the groups.

Stage 4, test runner. `src/run_tests.py` runs `checks.py` as a subprocess and prints `RUN_TESTS: PASS` or `RUN_TESTS:
FAIL`, with the same exit code.

The Power BI side is manual: import the CSV files, build relationships, create the Date table, add the Net Revenue
column, paste the 10 measures, build four visuals and six KPI cards. No script creates a `.pbix` file and no script runs
DAX.

Dependencies are small. Generator and checks need only the standard library, except the checks re-run the build, which
needs matplotlib, numpy and reportlab. `requirements.txt` pins matplotlib 3.8.4, numpy 1.26.4 and reportlab 5.1.3.
SQLite runs through Python's built-in `sqlite3`; the SQL files can also be run by hand with the `sqlite3` tool against
`data/demo.db`.

One warning. Re-running `src/generate_data.py` overwrites the five raw CSV files with fresh SAMPLE data. Anyone
practising on their own data must replace the CSV files and re-run only the build and checks, never the generator. The
checks pin the SAMPLE numbers, so they fail on different data by design (section 12).

## 6. Database design

`data/schema.sql` defines five tables with real primary keys and foreign keys. `src/build.py` builds `data/demo.db` from
this schema. The database file is not uploaded to GitHub. It is listed in `.gitignore` under `*.db` and can be rebuilt
at any time.

| Table | Rows | Grain | Primary key |
|---|---:|---|---|
| `products` | 9 | One row per product | `product_code` |
| `customers` | 300 | One row per customer | `customer_code` |
| `orders` | 1,213 | One row per order | `order_id` |
| `order_items` | 2,224 | One row per order line | `line_id` |
| `targets` | 18 | One row per month | `month` |

Columns and types:

- `products`: `product_code` TEXT, `name` TEXT, `category` TEXT, `unit_price_pkr` INTEGER, `unit_cost_pkr` INTEGER. All
  columns are NOT NULL.
- `customers`: `customer_code` TEXT, `name` TEXT, `city` TEXT. All NOT NULL.
- `orders`: `order_id` INTEGER, `customer_code` TEXT referencing `customers`, `order_date` TEXT in ISO format, `channel`
  TEXT, `discount_pct` REAL. All NOT NULL.
- `order_items`: `line_id` INTEGER, `order_id` INTEGER referencing `orders`, `product_code` TEXT referencing `products`,
  `quantity` INTEGER, `unit_price_pkr` INTEGER. All NOT NULL.
- `targets`: `month` TEXT in YYYY-MM-01 format, `target_revenue_pkr` INTEGER. Both NOT NULL.

Relationships in the database:

- `customers` one-to-many `orders`, through `customer_code`.
- `orders` one-to-many `order_items`, through `order_id`.
- `products` one-to-many `order_items`, through `product_code`.
- `targets` has no foreign key. It joins to the other tables by month, in the target variance query, on `targets.month =
  order month || '-01'`.

Foreign keys are declared in the schema. The build and the checks both switch `PRAGMA foreign_keys = ON` before loading.
The checks also verify there are no orphan lines, no orders without a customer, and no lines without a product. All
three counts are zero.

There are no indexes beyond the primary keys, no views, and no stored calculated columns in SQLite. Each SQL measure
file builds its own line-level mart in a common table expression: orders joined to order lines, with net revenue
computed per line. The mart is repeated in each file on purpose. Each query stands alone and can be read and run by
itself.

The Power BI model is a star schema built from the same five tables plus a Date table created in DAX. `order_items` is
the fact table. `orders`, `customers` and `products` are dimensions. `targets` is a small monthly table. The Date table
is built with `CALENDAR ( DATE ( 2025, 1, 1 ), DATE ( 2026, 6, 30 ) )`, which is 546 daily rows, with Year, MonthNo,
Month and Quarter columns added. It must be marked as a date table.

The relationships the measures need in Power BI are:

- `customers[customer_code]` one-to-many `orders[customer_code]`.
- `orders[order_id]` one-to-many `order_items[order_id]`.
- `products[product_code]` one-to-many `order_items[product_code]`.
- `'Date'[Date]` one-to-many `orders[order_date]`. This is what lets a month filter reach the orders and then the lines.
  Every time-intelligence measure depends on it.
- `'Date'[Date]` to `targets[month]`, so a month filter also reaches the target row for that month. Both columns hold
  unique values, so Power BI sees this as one-to-one. The filter must flow from the Date table into `targets`.

I have to be plain about the guide here. Step 2 of `outputs/powerbi_build_guide.md` lists four relationships. It does
not list the Date table to orders relationship. It also lists the targets to Date relationship in step 2, before the
Date table is created in step 3. And it writes the first three relationships from the many side to the one side while
labelling them one-to-many. Power BI detects cardinality from the data, so a reader who drags the columns will usually
still get the right cardinality. But a reader who follows step 2 exactly, and adds nothing else, has a Date table that
filters targets and does not filter orders. The month slicer then does not move Total Revenue, Total Orders or Average
Order Value, and the time-intelligence measures cannot return the verified values.

The model diagram has the same gap in picture form. It draws arrows from orders, customers, products, targets and the
Date table all into `order_items`. In the real model, customers relate to orders, not directly to order lines. Targets
relate to the Date table, not to order lines. The Date table relates to orders by order date, not directly to order
lines.

So the correct model is the one listed above. The guide and the diagram need that correction. I have left both files as
they are in this documentation pass and recorded the gap in section 12. The SQL results and the expected values do not
depend on the guide. They are computed from the CSV files.

## 7. Transformation & analysis logic

There is one transformation that everything else stands on: net revenue per order line.

```text
net line revenue = quantity × unit price × (1 − order discount)
```

In DAX this is a calculated column on `order_items`, computed once per line when the data loads:

```dax
Net Revenue =
order_items[quantity]
    * order_items[unit_price_pkr]
    * ( 1 - RELATED ( orders[discount_pct] ) )
```

`RELATED` pulls the discount from the order the line belongs to, through the orders to order_items relationship. The
column sums to PKR 7,715,820 for H1 2026 and PKR 18,547,390 for the full period.

In SQL the same value is computed inside each query:

```sql
CAST(ROUND(i.quantity * i.unit_price_pkr
           * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
```

In Python the checks compute it a third way, from the raw CSV files. Three independent routes to the same number is the
point of the pack.

The 10 measures, one by one. DAX values are expected values for Power BI, not produced by running DAX. SQL values were
produced by running the SQL.

### M01 — Total Revenue

```dax
Total Revenue = SUM ( order_items[Net Revenue] )
```

The base measure: AOV divides it, MoM/YoY compare it, YTD accumulates it, share splits it, variance judges it. SQL sums
net line revenue for 2026-01-01 to 2026-06-30. Verified: PKR 7,715,820 on 550 orders, 1,016 lines. Mistake: summing
`unit_price_pkr` forgets quantity and discount.

### M02 — Total Orders

```dax
Total Orders = DISTINCTCOUNT ( orders[order_id] )
```

The volume half of the story. SQL counts orders in the same range. Verified: 550. Mistake: `COUNTROWS ( order_items )`
counts 1,016 lines, not orders.

### M03 — Average Order Value

```dax
Average Order Value = DIVIDE ( [Total Revenue], [Total Orders] )
```

A ratio of two measures, never an average of a column; `DIVIDE` returns blank instead of an error with no orders. SQL
divides net revenue by distinct orders, rounded to two decimals. Verified: PKR 14,028.76 (7,715,820 / 550). Averaging a
line value gives about PKR 7,594, the average line, not the average order.

### M04 — MoM Revenue Growth %

```dax
MoM Revenue Growth % =
VAR PreviousMonthRevenue = CALCULATE ( [Total Revenue], PREVIOUSMONTH ( 'Date'[Date] ) )
RETURN DIVIDE ( [Total Revenue] - PreviousMonthRevenue, PreviousMonthRevenue )
```

This month against last month. SQL builds H1 2026 monthly net revenue and joins each month to the month before. Verified
June vs May: +13.62% (PKR 1,739,180 vs 1,530,690).

One SQL/DAX difference: the SQL window starts Jan 2026, so January MoM is blank in the output. The DAX measure in a
model whose Date table starts Jan 2025 compares Jan 2026 with Dec 2025 (PKR 946,090) and would show +1.78%. Pack text
saying January has no MoM value and no December 2025 is invented is wrong about the data; December 2025 exists. The June
headline is unaffected.

### M05 — YoY Revenue Growth %

```dax
YoY Revenue Growth % =
VAR LastYearRevenue = CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
RETURN DIVIDE ( [Total Revenue] - LastYearRevenue, LastYearRevenue )
```

Same period, one year apart; filtered to H1 2026 it shifts to H1 2025. SQL sums both halves. Verified: +48.09% (PKR
7,715,820 vs 5,210,330). Mistakes: comparing with whole 2025 (PKR 10,831,570) makes growth look negative; a Date table
starting 2026 returns blank silently.

### M06 — YTD Revenue

```dax
YTD Revenue = TOTALYTD ( [Total Revenue], 'Date'[Date] )
```

Revenue since 1 January; same measure shows Q1 total in March, half-year total in June. SQL uses a window sum over
monthly net revenue. Verified: PKR 2,921,940 at March, PKR 7,715,820 at June. Mistake: hard-coded date range breaks when
the visual moves.

### M07 — Revenue Share %

```dax
Revenue Share % = DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], ALL ( products[category] ) ) )
```

`ALL ( products[category] )` removes exactly the category filter from the denominator and leaves date alone. SQL groups
by category over the half total. Verified: Electronics PKR 3,559,950 (46.14%), Furniture 2,089,980 (27.09%), Kitchen
1,824,930 (23.65%), Stationery 240,960 (3.12%); shares sum to 100.00%. `ALLSELECTED` instead gives share of what is
shown, a different measure.

### M08 — Top Product Revenue

```dax
Top Product Revenue = MAXX ( TOPN ( 1, ALL ( products[name] ), [Total Revenue] ), [Total Revenue] )
```

Best-selling product's revenue as a KPI number. SQL groups by product, orders by net revenue, takes first row. Verified:
Mechanical Keyboard PKR 1,486,650 (19.27%). Rank by revenue, not price or units: priciest Office Chair (PKR 18,000) is
third by revenue (1,305,000); most units Wireless Mouse (225) is seventh by revenue (516,750); second-most units
Notebook Set (217) is least money (240,960). The DAX returns the number only, not the name; no name measure ships.

### M09 — Repeat Customer Rate %

```dax
Repeat Customer Rate % =
VAR CustomersWithOrders = VALUES ( orders[customer_code] )
VAR RepeatCustomers = FILTER ( CustomersWithOrders, CALCULATE ( [Total Orders] ) > 1 )
RETURN DIVIDE ( COUNTROWS ( RepeatCustomers ), COUNTROWS ( CustomersWithOrders ) )
```

`VALUES ( orders[customer_code] )` is customers who ordered in context; `CALCULATE` inside `FILTER` is context
transition, counting each customer's orders. SQL counts orders per customer in H1 2026. Verified: 63.35% (159 of 251).
Split: 92 ordered once, 73 twice, 50 three times, 24 four times, 7 five times, 4 six times, 1 seven times. Dividing by
all 300 customers gives 53.00%, a different question.

### M10 — Target Variance %

```dax
Target Variance % =
VAR TargetRevenue = SUM ( targets[target_revenue_pkr] )
RETURN DIVIDE ( [Total Revenue] - TargetRevenue, TargetRevenue )
```

Actual against plan as percent of target. SQL joins monthly actuals to targets plus a TOTAL row. Verified H1 2026:
-1.71% (actual 7,715,820, target 7,850,000, short 134,180); monthly -17.53% in March to +15.95% in June. Mistakes:
relating targets to orders instead of time, and dividing by actual instead of target.

### Rounding

Money totals are whole rupees. Percents and AOV round to two decimals in SQL and Python. AOV × orders therefore differs
from total revenue by under PKR 5; one check allows exactly that. April MoM is stored as 54.0, not 54.00; same value,
different printing.

## 8. Outputs

Everything the build writes lands in `outputs/`. The folder holds 20 files: 11 CSV files, 2 JSON files, 5 PNG files, the
guide Markdown and the guide PDF. Each one is listed below with what it shows.

### Measure CSV files

One file per measure. Each holds the exact result of its SQL file, header row included.

| File | Rows | What it shows |
|---|---:|---|
| `measure_01_total_revenue.csv` | 1 | H1 2026 total revenue, PKR 7,715,820 |
| `measure_02_total_orders.csv` | 1 | H1 2026 order count, 550 |
| `measure_03_average_order_value.csv` | 1 | Revenue, orders and AOV PKR 14,028.76 |
| `measure_04_mom_revenue_growth.csv` | 6 | Monthly net revenue and MoM % |
| `measure_05_yoy_revenue_growth.csv` | 1 | H1 2026 vs H1 2025, +48.09% |
| `measure_06_ytd_revenue.csv` | 6 | Monthly net revenue and YTD total |
| `measure_07_revenue_share.csv` | 4 | Category net revenue and share % |
| `measure_08_top_product_revenue.csv` | 1 | Mechanical Keyboard, PKR 1,486,650 |
| `measure_09_repeat_customer_rate.csv` | 1 | 251 customers, 159 repeat, 63.35% |
| `measure_10_target_variance.csv` | 7 | Monthly actual, target, variance, plus TOTAL |

Row counts exclude the header. The January MoM cell in `measure_04_mom_revenue_growth.csv` is empty, for the window
reason explained under M04 in section 7.

### Combined results

`outputs/measure_results.csv` holds one row per measure with eight columns: measure id, measure name, DAX, expected
value, SQL value, match, period and note. All 10 match values read TRUE.

I state plainly how that file is made. `src/build.py` writes the SQL value into both the expected value column and the
SQL value column, and writes TRUE for match. The file by itself therefore proves nothing. The proof is in
`src/checks.py`, which compares every value in the file against numbers it recomputed from the raw CSV files, and checks
that the DAX text in the file and in `dax/measures.dax` contains each measure's defining function. A reader should trust
the checks, not the TRUE column.

The DAX text in `measure_results.csv` is a compact one-line form of each measure. For M04, M05, M09 and M10 it is an
expanded form without the variables. It means the same as the variable form in `dax/measures.dax`. It is not character
for character the same.

`outputs/summary.json` holds the headline numbers in machine-readable form: order, line, customer and product counts,
gross and net totals, the 10 measure values with periods and notes, monthly net revenue, monthly MoM change, YTD
revenue, category revenue and shares, the top product, repeat customer counts, monthly target variance, and the row
count of each measure result.

Some values in `summary.json` are written into `src/build.py` as fixed numbers instead of being computed: H1 2026 orders
550, 2025 orders 663, H1 2026 lines 1,016, gross total PKR 19,531,600, net total PKR 18,547,390 and 2025 net PKR
10,831,570. They are correct for the SAMPLE data and the checks verify them against the raw CSV files. But on different
data the build would write the same fixed numbers while the measure CSVs changed. Section 12 records this.

`outputs/test_results.json` is written by `src/checks.py`. It records 344 checks passed, 0 failed, an empty failure list
and a total of 344.

### Charts and diagram

Four preview charts, drawn by matplotlib from the SQL results. They show the visuals the guide asks the reader to build
in Power BI. They are not Power BI screenshots.

- `chart_monthly_revenue_mom.png` (1500×780): monthly net revenue bars, MoM % line on a second axis; title states June
  rose 13.62% on price, not volume, orders 122 to 105.
- `chart_category_share.png` (1500×690): horizontal category share bars labelled with percent and PKR; Electronics
  46.14%, Stationery 3.12%.
- `chart_ytd_revenue.png` (1500×780): monthly bars with YTD running-total line labelled per month, ending PKR 7,715,820.
- `chart_target_vs_actual.png` (1500×780): grouped actual/target bars per month, variance % above each pair, red below
  target, green above.
- `model_diagram.png` (1650×1020): star schema, `order_items` fact in the centre. Section 6 explains where its arrows
  differ from the needed model.

Chart titles carry the SAMPLE findings as fixed text in `src/build.py`. On different data the bars would move and the
titles would not. That is fine for a teaching pack with fixed data. It is not a general reporting tool.

### Build guide

`outputs/powerbi_build_guide.md` is the step-by-step guide, 287 lines. `outputs/powerbi_build_guide.pdf` is the same
guide as a 4-page A4 PDF. The guide has seven steps:

1. Get the data. Import the five CSV files, check types.
2. Build the model. Create the relationships.
3. Create the Date table and mark it as a date table.
4. Add the Net Revenue calculated column.
5. Paste the 10 measures.
6. Build the dashboard. Four visuals, six KPI cards, a Year-Month slicer.
7. Check your numbers against the expected value table.

It ends with a short reading of what the numbers say.

Two guide details need plain words. First, the relationship gap in step 2, covered in section 6. Second, the measure
snippets in step 5 show the DAX expression without the measure name. The full named form, for example `Total Revenue =
SUM ( order_items[Net Revenue] )`, is in `dax/measures.dax`. A reader pasting from the guide has to add the name. A
reader pasting from the `.dax` file does not.

The guide Markdown is generated by `src/build.py` from text held in the script. The PDF repeats the same content through
reportlab. The checks pin shared wording between the two so they cannot drift apart silently.

## 9. Data-quality checks

`src/checks.py` runs 344 checks. All 344 pass. The run prints one line, `344 checks passed, 0 failed`, and writes
`outputs/test_results.json`. `src/run_tests.py` runs the same suite and prints a PASS verdict.

The checks are independent of the build. They read the raw CSV files, rebuild the line-level mart in Python, and
recompute every headline number. They then rebuild the database, re-run all 10 SQL files, and compare against the
shipped outputs. Expected values are written into the checks as fixed numbers, so a change in the data or the code that
moves a headline number fails loudly.

The check groups, in the order they run:

1. Raw files: row counts; four categories, one Stationery product, prices PKR 1,200–18,000, every cost below price; 300
   unique customers, 12 cities, Lahore 64; 1,213 unique orders inside Jan 2025–Jun 2026, three channels, four discount
   values, all 18 monthly order counts, 663 orders in 2025 and 550 in H1 2026, 345 vs 205 orders April–June vs
   January–March; 2,224 unique lines tied to real orders, quantities 1–3, line price always catalogue price; 18 exact
   target values, H1 2026 target PKR 7,850,000, 2025 target PKR 10,943,000.
2. Python mart: gross PKR 19,531,600, net PKR 18,547,390, discounts PKR 984,210 (5.04%), 3,319 units, whole-rupee nets;
   2025, H1 2025 and H1 2026 totals; YoY +48.09%, AOV PKR 14,028.76; all 18 monthly nets, MoM, YTD, category and channel
   revenue/shares, top products and unit rankings; repeat 159 of 251 (63.35%, wrong denominator 53.00%); monthly and H1
   target variance; realised discount mix.
3. Fresh database and query re-runs: rebuilt DB row counts, zero foreign-key orphans, and each SQL file returning
   exactly its shipped measure CSV, cell by cell.
4. Measure spot checks: row count and headline value of each measure, including M04 January blank, M05 not compared with
   whole 2025, M06 YTD never falling, M08 not the Office Chair, M10 TOTAL and monthly variances.
5. Reconciliation: monthly = category = channel = H1 total; M04/M06/M07/M10 agree; gross − discount = net; net − cost =
   profit; M01 = M06 at June; AOV × orders = revenue within rounding.
6. `measure_results.csv`: 10 rows, match TRUE, expected = SQL, each value equal to recomputation, period and note
   present, defining DAX function present in CSV and `dax/measures.dax`.
7. `summary.json`: every count, total, measure value, monthly series, category figure, target entry and row count
   against recomputation.
8. Measure CSV headers: exact header of each of the 10 files.
9. `dax/measures.dax`: defining function per measure, Net Revenue column, Date table, 11 COMMON MISTAKE notes, 10 WHEN
   TO USE notes, verified values and SAMPLE disclaimer in text.
10. Build guide: seven steps, key values, all 10 measures, disclaimer, check table values, and shared Markdown/PDF
    wording pinned in the build script.
11. READMEs: key values and SAMPLE disclaimer in both, 10-measure table in README, 18-month reason and monthly nets in
    data README.
12. Charts and PDF: five PNGs over 10 KB with valid signature and at least 800×500 px; guide PDF over 2 KB with exactly
    4 pages.
13. Generator determinism: re-run into a temporary folder, all five CSVs byte-identical by SHA-256.
14. Build reproducibility: build re-run in place, measure CSVs, `summary.json` and guide Markdown byte-identical,
    charts/diagram/PDF rewritten.
15. Repo furniture and suite size: pinned requirements, `.gitignore` entries, key files exist, 10 SQL files and 11
    measure CSVs none empty, at least 320 checks, README states the exact count 344.

What the checks prove: the SAMPLE data has the stated shape, every headline number follows from the raw CSV files, the
SQL files return the shipped outputs, the generator and build are reproducible, and the DAX file, guide and READMEs
carry the same verified values.

What the checks do not prove: that the DAX runs in Power BI, that the guide's relationship steps build a working model,
or that the charts say the right thing beyond existing at a readable size. The DAX checks are text checks. They confirm
the defining function and the verified value appear in the file. They cannot execute DAX. The relationship gap in guide
step 2 passes every check, because no check reads the relationship table as a model.

Two running notes. First, `src/checks.py` is not read-only. It deletes and rebuilds `data/demo.db`, re-runs the build,
which rewrites the outputs, and writes `outputs/test_results.json`. On the same library versions the rewritten text
outputs are byte-identical. PNG and PDF bytes can differ across matplotlib and reportlab versions even when the content
is the same. Second, the checks need the build dependencies installed, because they re-run the build. Without reportlab
the build step fails inside the checks and the suite reports failures instead of 344 passes. The fix is to install
`requirements.txt` first.

Adding this DOCUMENTATION.md file does not break any check. No check counts the total files in the repo. The suite still
runs 344 checks with this file present.

## 10. How to run / reproduce

Five steps from a fresh clone:

1. Install the dependencies.

   ```bash
   pip install -r requirements.txt
   ```

This installs matplotlib, numpy and reportlab at the pinned versions. Python 3.12 is the version the pack was built and
checked with.

2. Rebuild the database and all outputs.

   ```bash
   python3 src/build.py
   ```

This creates `data/demo.db`, runs the 10 SQL measures, and rewrites the measure CSV files, `summary.json`, the charts,
the model diagram and the build guide. A fresh clone has no `demo.db`, because it is not uploaded. This step creates it.

3. Run the checks.

   ```bash
   python3 src/checks.py
   ```

Expected output: `344 checks passed, 0 failed`. Or run `python3 src/run_tests.py` for the same suite with a PASS verdict
line.

4. Build the dashboard in Power BI Desktop. Import the five CSV files from `data/raw/`. Create the relationships listed
   in section 6, including `'Date'[Date]` to `orders[order_date]`, which guide step 2 omits. Create the Date table from
   `dax/measures.dax` and mark it as a date table. Add the Net Revenue calculated column. Paste the 10 named measures
   from `dax/measures.dax`. Build the four visuals and six KPI cards from guide step 6. Filter to January to June 2026
   and compare every card against the expected values in section 3. Power BI Desktop is Windows-only. I have not run
   this step myself, so the expected values come from SQL, not from a Power BI session.

5. Optional. Regenerate the SAMPLE data, or practise on your own data. `python3 src/generate_data.py` rewrites the five
   SAMPLE CSV files byte-identically. To use your own data, replace the five CSV files keeping the same columns, then
   re-run steps 2 and 3 only. Do not re-run the generator, or it overwrites your files with SAMPLE data. Expect the
   checks to fail on your data, because they pin the SAMPLE numbers. The measure CSV files and charts from step 2 are
   the outputs to read. Fixed numbers in `summary.json`, chart titles and the guide text will still describe the SAMPLE
   shop, as section 12 explains.

A single measure can also be run by hand once the database exists:

```bash
sqlite3 data/demo.db < sql/m04_mom_revenue_growth.sql
```

## 11. Results

All results are on SAMPLE data. The headline period is H1 2026. Every figure below was recomputed from the raw CSV files
and matches the SQL outputs and `summary.json`.

### The half in one table

| Measure | Result | Evidence |
|---|---|---|
| Total Revenue | PKR 7,715,820 | 550 orders, 1,016 lines, 1,511 units |
| Total Orders | 550 | January to June 2026 order count |
| Average Order Value | PKR 14,028.76 | PKR 7,715,820 / 550 |
| MoM Growth, June | +13.62% | PKR 1,739,180 vs PKR 1,530,690 |
| YoY Growth | +48.09% | PKR 7,715,820 vs PKR 5,210,330 |
| YTD at June | PKR 7,715,820 | March YTD PKR 2,921,940 |
| Electronics share | 46.14% | PKR 3,559,950 of PKR 7,715,820 |
| Top product | PKR 1,486,650 | Mechanical Keyboard, 19.27% |
| Repeat rate | 63.35% | 159 of 251 customers |
| Target variance | -1.71% | PKR 134,180 short of PKR 7,850,000 |

### Monthly detail, H1 2026

| Month | Orders | Net revenue PKR | MoM % | YTD PKR | Target PKR | Variance % |
|---|---:|---:|---:|---:|---:|---:|
| 2026-01 | 65 | 962,950 | — | 962,950 | 1,050,000 | -8.29 |
| 2026-02 | 72 | 969,380 | +0.67 | 1,932,330 | 1,150,000 | -15.71 |
| 2026-03 | 68 | 989,610 | +2.09 | 2,921,940 | 1,200,000 | -17.53 |
| 2026-04 | 118 | 1,524,010 | +54.00 | 4,445,950 | 1,350,000 | +12.89 |
| 2026-05 | 122 | 1,530,690 | +0.44 | 5,976,640 | 1,600,000 | -4.33 |
| 2026-06 | 105 | 1,739,180 | +13.62 | 7,715,820 | 1,500,000 | +15.95 |
| Total | 550 | 7,715,820 | — | — | 7,850,000 | -1.71 |

The January MoM cell is blank in the SQL output because the SQL window starts in January 2026. Against December 2025 net
revenue of PKR 946,090, January grew +1.78%. That is the value the DAX measure would show in a correct model.

Reading the months: the first quarter is flat and misses target three months running, by 8.29%, 15.71% and 17.53%. April
jumps 54.00% on March when the promo starts and beats target by 12.89%. May holds the April level, up 0.44%, but misses
a higher target by 4.33%. June is the highest revenue month of the half at PKR 1,739,180 and beats target by 15.95%,
with fewer orders than May. The half as a whole misses target by 1.71%. The shape matters more than the total. The plan
assumed steady growth. The shop delivered a promo spike.

### The prior year

Monthly net revenue in 2025: January PKR 836,550, February PKR 795,100, March PKR 845,850, April PKR 903,650, May PKR
828,900, June PKR 1,000,280, July PKR 1,045,210, August PKR 773,570, September PKR 799,210, October PKR 793,400,
November PKR 1,263,760, December PKR 946,090. The year totals PKR 10,831,570 on 663 orders.

H1 2025 net revenue is PKR 5,210,330 on 317 orders. H1 2026 is PKR 7,715,820 on 550 orders. The growth of +48.09% is
volume-led. Orders grew 73.50%, from 317 to 550. Average order value fell from PKR 16,436.37 in H1 2025 to PKR 14,028.76
in H1 2026. The promo bought volume with smaller, discounted orders. Comparing H1 2026 with the whole of 2025 instead
would give a negative growth figure and the wrong conclusion. That is the YoY trap the pack teaches.

2025 had no April to May promo. Its discounts were 10% on 133 of 663 orders, 20.1% of orders. So the YoY comparison
mixes a promo half with a quiet half. The halves are the same calendar months. They are not like-for-like on promotion.
The pack states this instead of hiding it.

### Category, channel and product results

Category net revenue, H1 2026:

| Category | Net PKR | Share % |
|---|---:|---:|
| Electronics | 3,559,950 | 46.14 |
| Furniture | 2,089,980 | 27.09 |
| Kitchen | 1,824,930 | 23.65 |
| Stationery | 240,960 | 3.12 |

Electronics is nearly half the business. Stationery, with one PKR 1,200 product, is 3.12% no matter how many units it
sells. It needs a decision, not more shelf space.

Channel net revenue, H1 2026:

| Channel | Orders | Net PKR | Share % |
|---|---:|---:|---:|
| Online | 239 | 3,451,470 | 44.73 |
| Phone | 171 | 2,348,680 | 30.44 |
| In-Store | 140 | 1,915,670 | 24.83 |

Online is the strong channel by orders and by revenue. No measure in the pack splits by channel. The channel figures are
supporting analysis from the checks, and they reconcile to the same H1 total.

Product net revenue, H1 2026, largest first:

| Product | Category | Units | Net PKR | Share % |
|---|---|---:|---:|---:|
| Mechanical Keyboard | Electronics | 192 | 1,486,650 | 19.27 |
| Dinner Set 24pc | Kitchen | 96 | 1,318,050 | 17.08 |
| Office Chair | Furniture | 82 | 1,305,000 | 16.91 |
| Bluetooth Speaker | Electronics | 146 | 865,800 | 11.22 |
| Desk Lamp | Furniture | 209 | 784,980 | 10.17 |
| Laptop Stand | Electronics | 169 | 690,750 | 8.95 |
| Wireless Mouse | Electronics | 225 | 516,750 | 6.70 |
| Ceramic Mug Set | Kitchen | 175 | 506,880 | 6.57 |
| Notebook Set | Stationery | 217 | 240,960 | 3.12 |

The top three products hold PKR 4,109,700, which is 53.26% of the half. The other six hold PKR 3,606,120. The units
ranking and the revenue ranking disagree, which is the M08 lesson. The Wireless Mouse sells the most units and ranks
seventh by revenue. The Notebook Set sells the second-most units and the least money.

### Margin behind the revenue

No measure reports profit, but the cost data supports it, and the promo story needs it. H1 2026 gross revenue is PKR
8,470,200. Discounts take PKR 754,380, which is 8.91% of gross. Net revenue is PKR 7,715,820. Cost of goods is PKR
5,122,950. Profit is PKR 2,592,870, a margin of 33.60% of net revenue.

By quarter: January to March 2026 profit is PKR 1,136,390 on net revenue PKR 2,921,940, margin 38.89%. April to June
2026 profit is PKR 1,456,480 on net revenue PKR 4,793,880, margin 30.38%. Revenue grew strongly in the promo quarter.
Margin fell by about eight and a half points. For the full 18 months, profit is PKR 6,688,890 on net revenue PKR
18,547,390, margin 36.06%. In 2025 the margin was 37.82%.

### Customers

251 of the 300 customers ordered in H1 2026. 159 of them ordered more than once. The repeat rate is 63.35%. Across the
full 18 months, 295 of the 300 customers ordered at least once. In 2025, 263 customers ordered. The base is real, so
growth is not being bought one order at a time. That reading holds for the SAMPLE data. It says nothing about any real
shop.

## 12. Limitations & honest notes

I list the limits plainly. Some are design choices. Some are gaps I found while documenting the pack. None of them
change the verified numbers. Several change what a reader should expect in Power BI.

- SAMPLE data only. The shop, sales, customers and targets are invented to teach the measures. No result here describes
  a real business.
- The story is planted, not found. The promo effect, the weak category and the strong channel are each clean. Real data
  overlaps them and needs untangling first.
- DAX was never run in Power BI. There is no `.pbix` file. Power BI Desktop is Windows-only and this pack was built
  without it. Every expected value is computed in SQL and recomputed in Python. The DAX text is checked as text: the
  defining function and the verified value must appear in the file. A DAX syntax error or a model error would not be
  caught by the checks.
- The build guide relationship step is incomplete. Step 2 omits the `'Date'[Date]` to `orders[order_date]` relationship
  that every time-intelligence measure needs. It lists the targets to Date relationship before the Date table exists. It
  writes three relationships from the many side while labelling them one-to-many, and labels the targets to Date link
  one-to-many when both columns are unique. Section 6 lists the relationships the measures actually need. A reader who
  follows step 2 exactly will not reproduce the expected values. This is the biggest gap in the pack.
- The model diagram arrows do not match the needed model. Customers, targets and the Date table are all drawn into
  `order_items`. In the needed model, customers relate to orders, targets relate to the Date table, and the Date table
  relates to orders by order date.
- Guide measure snippets omit the measure name. Step 5 shows expressions only. The named measures are in
  `dax/measures.dax`. Paste from there.
- January MoM differs between SQL and DAX. The SQL window starts in January 2026, so January MoM is blank in the output.
  The DAX measure compares January 2026 with December 2025 and would show +1.78%. Pack text saying January has no MoM
  value, and that no December 2025 is invented, is wrong about the data. December 2025 exists.
- `measure_results.csv` match column proves nothing by itself. The build writes the SQL value into both value columns
  and TRUE for match. The real proof is the checks comparing those values against recomputation from the raw CSV files.
- Fixed SAMPLE numbers sit inside the build. `summary.json` fields for period order counts, line count, gross total, net
  total and 2025 net are fixed values in `src/build.py`, not computed. Chart titles, guide text, measure notes and the
  README numbers are also fixed SAMPLE text. On different data, measure CSVs update and these texts do not. The checks
  would catch the mismatch on SAMPLE data. They cannot make the pack general.
- The checks pin the SAMPLE data. Every expected value is a fixed number in `src/checks.py`. The suite is a regression
  test for this pack, not a validator for new data. It fails on any other dataset, including a correct one.
- The checks rewrite files. Running them rebuilds `data/demo.db`, re-runs the build over `outputs/`, and writes
  `outputs/test_results.json`. They also need the pinned dependencies installed. Without reportlab, the build step
  inside the checks fails and the suite does not reach 344 passes.
- Re-running the generator destroys replaced data. It overwrites the five raw CSV files with SAMPLE data. The README
  warns about this. There is no guard in the script.
- One shop, 18 months, no returns, no tax, no delivery fees, no stock. The discount is order-level only. The line price
  always equals the catalogue price, so price changes over time cannot be studied. The same product can sit on two lines
  of one order. Cost is a single catalogue cost per product, so margin moves only with mix and discount.
- No profit, margin, channel, city or customer measure ships in the 10. The data supports them. The pack scope stops at
  the 10 core measures. M08 returns top product revenue without the product name. A name measure is not included.
- Date table columns are basic. Month is a text label in "mmm yyyy" form with a MonthNo beside it. The guide does not
  set a sort-by column, so a visual sorted by the text label alone will not run in calendar order. Quarter repeats
  across years without a year beside it.
- Measure behaviour outside the headline filter is not documented per visual. For example, Total Orders by category does
  not split orders by category in a single-direction model, because products filter order lines and do not filter orders
  back. Average Order Value by category inherits that. Target variance under a category filter compares category revenue
  with the whole target. These are normal Power BI filter-context behaviours. The pack teaches the headline context and
  leaves the rest to the reader.
- The README status lines disagree. The top says the pack is built, verified and published on GitHub. The closing
  Published section says not published yet, built and verified locally 26 November 2026. The closing line is stale. This
  documentation does not edit the README.
- The README gives a market-demand figure for DAX in job ads. That figure comes from my own market watch notes. Nothing
  in this repo proves it, so I have not repeated it as a verified number in this document.

## 13. File structure

The repo holds 48 files including this document and the local database. `data/demo.db` is built locally and is not
uploaded to GitHub. Every other file is listed below.

```text
mini26-powerbi-dax-measures/
├── DOCUMENTATION.md                  This document
├── README.md                         Pack overview, key numbers, run steps
├── LICENSE                           Copyright notice, all rights reserved
├── requirements.txt                  Pinned matplotlib, numpy, reportlab
├── .gitignore                        Excludes __pycache__, venvs, *.db
├── data/
│   ├── README.md                     Data dictionary and planted story
│   ├── schema.sql                    Five-table SQLite schema with keys
│   ├── demo.db                       Built SQLite database, not uploaded
│   └── raw/
│       ├── products_SAMPLE.csv       9 products with price and cost
│       ├── customers_SAMPLE.csv      300 fictional customers, 12 cities
│       ├── orders_SAMPLE.csv         1,213 orders, Jan 2025 to Jun 2026
│       ├── order_items_SAMPLE.csv    2,224 order lines
│       └── targets_SAMPLE.csv        18 monthly revenue targets
├── dax/
│   └── measures.dax                  Calculated column, 10 measures, Date table
├── sql/
│   ├── m01_total_revenue.sql         M01 cross-check, 1 row
│   ├── m02_total_orders.sql          M02 cross-check, 1 row
│   ├── m03_average_order_value.sql   M03 cross-check, 1 row
│   ├── m04_mom_revenue_growth.sql    M04 cross-check, 6 monthly rows
│   ├── m05_yoy_revenue_growth.sql    M05 cross-check, 1 row
│   ├── m06_ytd_revenue.sql           M06 cross-check, 6 monthly rows
│   ├── m07_revenue_share.sql         M07 cross-check, 4 category rows
│   ├── m08_top_product_revenue.sql   M08 cross-check, 1 row
│   ├── m09_repeat_customer_rate.sql  M09 cross-check, 1 row
│   └── m10_target_variance.sql       M10 cross-check, 6 months plus TOTAL
├── src/
│   ├── generate_data.py              Writes the 5 SAMPLE CSVs, fixed seed
│   ├── build.py                      Builds DB, outputs, charts, guide
│   ├── checks.py                     344 independent checks
│   └── run_tests.py                  Runs checks.py, prints PASS or FAIL
└── outputs/
    ├── measure_01_total_revenue.csv        M01 result, 1 row
    ├── measure_02_total_orders.csv         M02 result, 1 row
    ├── measure_03_average_order_value.csv  M03 result, 1 row
    ├── measure_04_mom_revenue_growth.csv   M04 result, 6 rows
    ├── measure_05_yoy_revenue_growth.csv   M05 result, 1 row
    ├── measure_06_ytd_revenue.csv          M06 result, 6 rows
    ├── measure_07_revenue_share.csv        M07 result, 4 rows
    ├── measure_08_top_product_revenue.csv  M08 result, 1 row
    ├── measure_09_repeat_customer_rate.csv M09 result, 1 row
    ├── measure_10_target_variance.csv      M10 result, 7 rows
    ├── measure_results.csv           All 10 measures, DAX vs SQL value
    ├── summary.json                  Headline numbers, machine-readable
    ├── test_results.json             Check run result, 344 passed
    ├── chart_monthly_revenue_mom.png Monthly revenue bars and MoM line
    ├── chart_category_share.png      Category share bars
    ├── chart_ytd_revenue.png         Monthly bars and YTD line
    ├── chart_target_vs_actual.png    Actual vs target bars, variance labels
    ├── model_diagram.png             Star schema diagram
    ├── powerbi_build_guide.md        Step-by-step Power BI build guide
    └── powerbi_build_guide.pdf       The same guide, 4-page PDF
```

That is the whole pack. Ten measures, each with DAX, a plain explanation, a verified value and a SQL cross-check, on
clearly labelled SAMPLE data, with 344 checks behind the numbers and the Power BI build left honestly to the reader.