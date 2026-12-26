# Mini #26 — Power BI DAX Measures Pack

**Status:** built, verified and published on GitHub.

**SAMPLE / DEMO data only.** Fictional store, fictional sales,
fictional targets. Never claimed as real client work.

**Why this pack:** DAX appears in 54.5% of SQL Data Analyst job
ads in the daily market watch, and no dedicated DAX mini exists
in the library yet — the library teaches SQL, Python and
storytelling, but the one BI skill employers screen for most
after SQL has no pack of its own. This pack is that pack: the 10
essential DAX measures, each with its DAX code, a plain-English
explanation of what it does and WHEN to use it, a verified
expected value on SAMPLE data, and the common mistake that
breaks it (usually a filter-context gotcha). Every measure ships
as its own `.sql` file that computes the same result
independently, so anyone can check the DAX answer against SQL —
the DAX value is never taken on trust. The pack also ships a
step-by-step build guide (`outputs/powerbi_build_guide.md` +
`.pdf`) that takes the reader from five CSVs to a working
dashboard in about 30 minutes.

## Business question

"Which ten DAX measures does every Power BI dashboard need, and
what should each one actually return?"

## What is inside

| File | What it does |
|---|---|
| `dax/measures.dax` | All 10 measures, copy-paste ready, with the calculated column, the Date table, and one common-mistake note per measure |
| `outputs/powerbi_build_guide.md` | Step-by-step build: import → model → Date table → column → 10 measures → 4 visuals → check table |
| `outputs/powerbi_build_guide.pdf` | The same guide as a PDF (4 pages) |
| `outputs/measure_results.csv` | One row per measure: DAX, expected value, SQL value, match |
| `outputs/summary.json` | Every verified headline number, machine-readable |
| `outputs/test_results.json` | The automated check run: how many checks passed |
| `outputs/model_diagram.png` | The star schema — fact table, 4 dimensions, Date table |
| `outputs/chart_monthly_revenue_mom.png` | Monthly revenue bars + MoM % line |
| `outputs/chart_category_share.png` | Category share bars |
| `outputs/chart_ytd_revenue.png` | Monthly bars + YTD running-total line |
| `outputs/chart_target_vs_actual.png` | Actual vs target bars + variance % labels |
| `outputs/measure_01_total_revenue.csv` | M01 output — 1 row, H1 2026 total revenue |
| `outputs/measure_02_total_orders.csv` | M02 output — 1 row, H1 2026 order count |
| `outputs/measure_03_average_order_value.csv` | M03 output — 1 row, AOV |
| `outputs/measure_04_mom_revenue_growth.csv` | M04 output — 6 rows, monthly revenue + MoM % |
| `outputs/measure_05_yoy_revenue_growth.csv` | M05 output — 1 row, H1 2026 vs H1 2025 |
| `outputs/measure_06_ytd_revenue.csv` | M06 output — 6 rows, monthly revenue + YTD |
| `outputs/measure_07_revenue_share.csv` | M07 output — 4 rows, category shares |
| `outputs/measure_08_top_product_revenue.csv` | M08 output — 1 row, top product |
| `outputs/measure_09_repeat_customer_rate.csv` | M09 output — 1 row, repeat rate |
| `outputs/measure_10_target_variance.csv` | M10 output — 7 rows, monthly + TOTAL variance |
| `sql/m01_total_revenue.sql` | M01 — Total Revenue (SQL cross-check) |
| `sql/m02_total_orders.sql` | M02 — Total Orders |
| `sql/m03_average_order_value.sql` | M03 — Average Order Value |
| `sql/m04_mom_revenue_growth.sql` | M04 — MoM Revenue Growth % |
| `sql/m05_yoy_revenue_growth.sql` | M05 — YoY Revenue Growth % |
| `sql/m06_ytd_revenue.sql` | M06 — YTD Revenue |
| `sql/m07_revenue_share.sql` | M07 — Revenue Share % |
| `sql/m08_top_product_revenue.sql` | M08 — Top Product Revenue |
| `sql/m09_repeat_customer_rate.sql` | M09 — Repeat Customer Rate % |
| `sql/m10_target_variance.sql` | M10 — Target Variance % |
| `data/schema.sql` | Clean typed schema — 5 tables, real keys |
| `data/raw/products_SAMPLE.csv` | 9 products, catalogue price + unit cost |
| `data/raw/customers_SAMPLE.csv` | 300 fictional customers, 12 cities |
| `data/raw/orders_SAMPLE.csv` | 1,213 orders, Jan 2025 – Jun 2026, with discount_pct |
| `data/raw/order_items_SAMPLE.csv` | 2,224 order lines |
| `data/raw/targets_SAMPLE.csv` | 18 monthly revenue targets |
| `data/demo.db` | SQLite database, rebuilt by `src/build.py` (not uploaded to GitHub) |
| `data/README.md` | Data dictionary + the planted story + totals |
| `src/generate_data.py` | Regenerates all SAMPLE CSVs (fixed seed 20261126) |
| `src/build.py` | Builds the DB, runs all 10 queries, draws the charts + model diagram, renders the build guide (MD + PDF) + summary.json |
| `src/checks.py` | Checks as code — every number re-derived from the raw CSVs |
| `src/run_tests.py` | Test runner — runs checks.py, prints PASS/FAIL |
| `requirements.txt` | matplotlib + numpy + reportlab |

![Monthly net revenue and MoM change](outputs/chart_monthly_revenue_mom.png)

## Key numbers (real numbers, recomputed from the raw CSVs)

| KPI | Value |
|---|---|
| Orders / lines / units (Jan 2025 – Jun 2026) | 1,213 / 2,224 / 3,319 |
| Orders / lines / units (H1 2026) | 550 / 1,016 / 1,511 |
| Gross revenue (full period) | PKR 19,531,600 |
| Discounts given away | PKR 984,210 (5.04% of gross) |
| Net revenue (full period) | PKR 18,547,390 |
| Net revenue 2025 / H1 2026 | PKR 10,831,570 / PKR 7,715,820 |
| Net revenue H1 2025 | PKR 5,210,330 |
| Monthly net revenue, H1 2026 | Jan 962,950 · Feb 969,380 · Mar 989,610 · Apr 1,524,010 · May 1,530,690 · Jun 1,739,180 |
| Month-on-month net change, H1 2026 | Feb +0.67% · Mar +2.09% · Apr +54.00% · May +0.44% · Jun +13.62% |
| YTD revenue | Mar 2026 PKR 2,921,940 · Jun 2026 PKR 7,715,820 |
| Revenue by category, H1 2026 | Electronics PKR 3,559,950 (46.14%) · Furniture PKR 2,089,980 (27.09%) · Kitchen PKR 1,824,930 (23.65%) · Stationery PKR 240,960 (3.12%) |
| Revenue by channel, H1 2026 | Online PKR 3,451,470 (44.73%, 239 orders) · Phone PKR 2,348,680 (30.44%, 171) · In-Store PKR 1,915,670 (24.83%, 140) |
| Top product, H1 2026 | Mechanical Keyboard PKR 1,486,650 (19.27%) |
| Repeat customers, H1 2026 | 159 of 251 customers who ordered (63.35%) |
| Targets, H1 2026 | PKR 7,850,000 vs actual PKR 7,715,820 (-1.71%, PKR 134,180 short) |
| Monthly target variance, H1 2026 | Jan −8.29% · Feb −15.71% · Mar −17.53% · Apr +12.89% · May −4.33% · Jun +15.95% |
| Average order value, H1 2026 | PKR 14,028.76 |
| Checks | 348 checks, all passing — run `python3 src/checks.py` |

## The 10 measures

| # | Measure | DAX (core) | Verified value |
|---|---|---|---|
| M01 | Total Revenue | `SUM ( order_items[Net Revenue] )` | PKR 7,715,820 |
| M02 | Total Orders | `DISTINCTCOUNT ( orders[order_id] )` | 550 orders |
| M03 | Average Order Value | `DIVIDE ( [Total Revenue], [Total Orders] )` | PKR 14,028.76 |
| M04 | MoM Revenue Growth % | `PREVIOUSMONTH ( 'Date'[Date] )` | +13.62% (June vs May) |
| M05 | YoY Revenue Growth % | `SAMEPERIODLASTYEAR ( 'Date'[Date] )` | +48.09% (H1 2026 vs H1 2025) |
| M06 | YTD Revenue | `TOTALYTD ( [Total Revenue], 'Date'[Date] )` | PKR 7,715,820 (at June) |
| M07 | Revenue Share % | `ALL ( products[category] )` | 46.14% (Electronics) |
| M08 | Top Product Revenue | `TOPN ( 1, ALL ( products[name] ), [Total Revenue] )` | PKR 1,486,650 |
| M09 | Repeat Customer Rate % | `VALUES ( orders[customer_code] )` + context transition | 63.35% |
| M10 | Target Variance % | `SUM ( targets[target_revenue_pkr] )` | -1.71% (H1 2026) |

## What the pack teaches

1. **Every dashboard starts with one base measure.**
   Total Revenue is M01 because M03 divides it, M04/M05 compare
   it, M06 accumulates it, M07 splits it and M10 judges it
   against target. Get the base right and the rest follow; get
   it wrong (sum the catalogue price, forget the discount) and
   all ten are wrong together.
2. **Count the right table.** Total Orders counts `orders`, not
   `order_items` — 550, not 1,016. A measure that counts lines
   as orders understates AOV by nearly half, and the error is
   silent: the number looks plausible.
3. **A ratio is not an average.** AOV is `DIVIDE ( revenue,
   orders )`, never `AVERAGE` of a column — there is no
   order-total column in a star schema. And `DIVIDE`, not `/`,
   so an empty month returns blank instead of an error.
4. **Time intelligence needs a real Date table.** PREVIOUSMONTH,
   SAMEPERIODLASTYEAR and TOTALYTD all read the Date table, not
   the order dates. A text month column, a gappy calendar, or a
   Date table that starts in 2026 (no prior year for YoY) breaks
   them silently — the measure shows nothing and no error.
5. **YoY compares the SAME period.** H1 2026 vs H1 2025 is
   +48.09%. H1 2026 vs the whole of 2025 (PKR 10,831,570) would
   look negative — and it is the most common YoY error in the
   wild. This pack ships 18 months of data precisely so the
   comparison is real, not invented.
6. **YTD moves with the filter context.** TOTALYTD shows the Q1
   total in March and the half-year total in June, untouched. A
   hard-coded date range "works" in June and breaks the moment
   the visual moves.
7. **A share must sum to 100%.** `ALL ( products[category] )`
   removes exactly the category filter from the denominator and
   leaves the date alone. `ALLSELECTED` keeps the slicer's
   selections in, so the shares stop summing to 100% the moment
   someone filters to two categories.
8. **Rank by the measure, never by price or units.** The top
   product by revenue is the Mechanical Keyboard (PKR 1,486,650);
   the priciest product is the Office Chair (PKR 18,000) and the
   most-sold by units is the Wireless Mouse (225 units, only
   PKR 516,750 of revenue) — both are wrong answers to
   "what sells best".
9. **The denominator is customers WITH orders.** 159 of 251
   customers who ordered came back (63.35%). Dividing by all
   300 customers in the table counts 49 people who never bought
   anything as "not repeat" and gives 53.00% — a different
   answer to a different question.
10. **Targets relate to TIME, never to transactions.** The
    targets table joins to the Date table, not to orders — a
    month with no orders still has a target. And variance is
    measured against the TARGET (`(Actual − Target) / Target`),
    because the target is the base the plan was set on.

## Verified numbers

| KPI | Value |
|---|---|
| Total revenue, H1 2026 | PKR 7,715,820 |
| YoY growth | +48.09% (H1 2026 vs H1 2025) |
| MoM growth, June | +13.62% (orders fell 122 → 105) |
| YTD at June 2026 | PKR 7,715,820 |
| Top / weakest category | Electronics 46.14% / Stationery 3.12% |
| Top product | Mechanical Keyboard PKR 1,486,650 |
| Repeat rate | 63.35% (159 / 251) |
| Target variance | -1.71% (PKR 134,180 short) |
| Checks | 348 checks, all passing — run `python3 src/checks.py` |

Verification: `python3 src/checks.py` — every headline number is
recomputed from the raw CSVs with the standard library only (no
pandas) and compared against every output CSV, summary.json,
measure_results.csv, the build guide (MD + PDF), dax/measures.dax
and this README; every query is re-run against a freshly rebuilt
database and its output byte-compared with the shipped CSVs; the
chart PNGs are checked to be real PNGs of at least 800×500 px and
over 10 KB; and the generator re-run is byte-compared for
determinism (see `src/checks.py`).

## How to run it

1. Install the dependencies: `pip install -r requirements.txt`
   (matplotlib + numpy + reportlab; the checks themselves are
   standard library only).
2. Read `dax/measures.dax` — that is the deliverable — and
   `outputs/powerbi_build_guide.md` for the step-by-step build.
3. To regenerate the sample data: `python3 src/generate_data.py`.
4. To rebuild the database and re-run all 10 measures (charts +
   model diagram + guide included): `python3 src/build.py`.
5. To check it: `python3 src/checks.py`.
6. Or run the test suite: `python3 src/run_tests.py`.
7. To run a single measure by hand:
   `sqlite3 data/demo.db < sql/m04_mom_revenue_growth.sql`.
8. To practise on your own data: replace the raw CSVs (same
   columns) and re-run steps 4–6 only — do NOT re-run step 3, it
   regenerates the sample data and would overwrite your files.

## Two traps this pack teaches

- **June rose on price, not volume.** Revenue +13.62% while
  orders fell 122 → 105. May's orders were heavily discounted,
  June's were mostly full price. A MoM % read without the order
  count says "growth"; the two numbers together say "the promo
  ended". Always read a growth % with its volume.
- **A percent is not a comparison until it names its base
  period.** +48.09% is H1 2026 vs H1 2025 — the same six months.
  Compare the half with the whole year and the same data says
  the shop shrank. The base period is part of the number, not a
  footnote.

## Limits

- **SAMPLE data only.** The store, the sales, the customers and
  the targets are invented to teach the measures.
- **The story is planted, not found.** Real business stories are
  messier — the promo effect, the weak category and the strong
  channel would overlap and need untangling. This pack plants
  each thread cleanly so the measure, not the untangling, is
  what gets practised.
- **One shop, 18 months, no prior-year promo.** 2025 has no
  Eid-sale promo, so the YoY comparison mixes a promo half with
  a quiet half — the pack says so instead of pretending the
  halves are like-for-like.
- **The .pbix is built by the reader, not shipped.** Power BI
  Desktop is Windows-only, so there is no `.pbix` file in this
  repo — the guide builds it step by step, and the check table
  in step 7 proves each measure landed correctly. The preview
  charts in `outputs/` are the visuals the guide tells the
  reader to build.
- **DAX is verified by SQL, not executed.** DAX runs inside
  Power BI, which this build cannot execute — so every expected
  value is computed independently in SQL and the guide's check
  table tells the reader exactly what each card must show. A DAX
  measure that returns a different number is a model error (see
  the guide's step 7), not a data error.

## Published

Published on GitHub: https://github.com/mhkh-stock/mini26-powerbi-dax-measures (built and verified locally 26 Nov 2026).
