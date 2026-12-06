# Mini #26 — data dictionary (SAMPLE / DEMO only)

Fictional store "Noor Electronics" — the same made-up Pakistani
electronics store as Mini #1 / #3 / #15 / #22 / #23 / #24 / #25,
Jan 2025 – Jun 2026. The store, the sales, the customers and the
targets are invented for teaching — the DAX measures are real,
the business is not. Never claimed as real client or real
business data. Regenerate exactly with
`python3 src/generate_data.py` (deterministic seed 20261126, no
randomness at run time). Build the database and run all 10
measures with `python3 src/build.py`.

## Why this dataset has 18 months

The earlier minis run on 6 months (Mini #25: Jan–Jun 2026, 550
orders / 1,023 lines). That is enough to learn storytelling, but
it cannot teach time intelligence: a YoY measure needs a prior year,
and a YTD measure needs a year to accumulate in. This pack
ships Jan 2025 – Jun 2026 (1,213 orders / 2,224 lines) so the
YoY measure compares two real halves instead of an invented
baseline. Headline measures are computed on Jan–Jun 2026 (the
"current half", 550 orders / 1,016 lines); 2025 exists as the
comparison year. Same 9 products, same catalogue prices, same
per-line economics as Mini #25 (average order value PKR 14,029
here vs PKR 15,561 there — same ballpark, same shop; the AOV is
lower because the Apr–May promo discounts more orders).

## The planted story (discoverable by query, never asserted)

| Story thread | Planted how | Where to see it |
|---|---|---|
| Discount-driven volume spike | Apr–May 2026 "Eid sale": most orders 20–30% off; monthly order volume rises ~70% on Q1 | m04, m10 — Q2 orders 345 vs Q1 205 |
| Revenue up, margin down | The promo discount bill (PKR 754,380 in H1 2026 vs PKR 229,830 in all of 2025) eats the margin | m01, m03 — AOV falls while revenue rises |
| June rose on price, not volume | May's orders were heavily discounted, June's mostly full price — revenue +13.62% while orders fell 122 → 105 | m04 — the MoM trap |
| One weak category | Stationery has a single product (Notebook Set, PKR 1,200) | m07 — 3.12% of net revenue |
| One strong channel | Online weighted 40% of orders | m07, channel split — 44.73% of H1 2026 net |
| Targets set before the fact | Monthly targets from a planned growth path; actuals land above some months and below others | m10 — H1 variance -1.71% |
| A real repeat rate | 300 customers (not Mini #25's 60), so the repeat rate is a number, not 100% by construction | m09 — 63.35% |

## data/raw/products_SAMPLE.csv (9 rows)

| Column | Meaning |
|---|---|
| `product_code` | Product key, PRD-01 – PRD-09 |
| `name` | Product name |
| `category` | Electronics (4 products) / Furniture (2) / Kitchen (2) / Stationery (1) |
| `unit_price_pkr` | Catalogue price charged (PKR 1,200 – 18,000) |
| `unit_cost_pkr` | What the shop paid — the margin input (PKR 650 – 11,500) |

## data/raw/customers_SAMPLE.csv (300 rows)

| Column | Meaning |
|---|---|
| `customer_code` | Customer key, CUST-001 – CUST-300 |
| `name` | Fictional customer name (unique first+last combinations) |
| `city` | One of 12 Pakistani cities (Lahore weighted heaviest, 64 customers) |

## data/raw/orders_SAMPLE.csv (1,213 rows)

| Column | Meaning |
|---|---|
| `order_id` | Order number, 1–1,213, in date order |
| `customer_code` | Buyer — CUST-001 – CUST-300 |
| `order_date` | ISO date, 2025-01-01 – 2026-06-30 |
| `channel` | Online / Phone / In-Store (Online weighted 40%) |
| `discount_pct` | Order-level promo discount: 0.00, 0.10, 0.20 or 0.30 |

Orders per month: 2025 — Jan 48 · Feb 52 · Mar 50 · Apr 55 · May 58 ·
Jun 54 · Jul 52 · Aug 56 · Sep 53 · Oct 57 · Nov 60 · Dec 68 (663);
2026 — Jan 65 · Feb 72 · Mar 68 · Apr 118 · May 122 · Jun 105 (550).
Discount menu (designed weights in `src/generate_data.py` — the
realised shares differ by a few points on the random draw):
2025 — 80% full price, 20% at 10% off; Jan–Mar 2026 — 85% full
price, 15% at 10% off; Apr–May 2026 promo — 35% full price, 40%
at 20% off, 25% at 30% off; Jun 2026 — 70% full price, 20% at
10% off, 10% at 20% off. Realised: 2025 20.1% at 10% off;
Jan–Mar 2026 17.1% at 10% off; Apr–May 2026 31.2% full price,
42.5% at 20% off, 26.2% at 30% off; Jun 2026 21.0% at 10% off,
15.2% at 20% off.

## data/raw/order_items_SAMPLE.csv (2,224 rows)

| Column | Meaning |
|---|---|
| `line_id` | Order-line number, 1–2,224 |
| `order_id` | Order the line belongs to (1–3 lines per order) |
| `product_code` | Product — PRD-01 – PRD-09 |
| `quantity` | Units on the line, 1–3 |
| `unit_price_pkr` | Price charged — always the catalogue price |

Line revenue: gross = `quantity × unit_price_pkr`; net =
`gross × (1 − discount_pct)` where the discount comes from the
line's order; cost = `quantity × unit_cost_pkr`; profit =
`net − cost`. Net revenue is always a whole rupee: every price
is a multiple of PKR 100 and every discount is 0/10/20/30%.

## data/raw/targets_SAMPLE.csv (18 rows)

| Column | Meaning |
|---|---|
| `month` | First day of the month, YYYY-MM-01 (the join key to a Power BI Date table) |
| `target_revenue_pkr` | Planned revenue for that month |

Targets were set from a planned growth path BEFORE the orders
were generated — 2025 grows ~3.5% a month off a PKR 750,000 base,
2026 steps up with the bigger half and peaks in the promo month
(May PKR 1,600,000). They are a plan, not a measurement: actuals
beat some months and miss others, which is what a real budget
looks like. H1 2026 target total: PKR 7,850,000.

## data/schema.sql

Clean, typed schema with real primary/foreign keys — products,
customers, orders, order_items, targets. `data/demo.db` is built
from it by `src/build.py` and is rebuildable at any time; it is not
uploaded to GitHub.

## Totals (verified)

- 1,213 orders, 2,224 lines, 3,319 units, 300 customers, 9 products.
- Gross revenue PKR 19,531,600; discounts PKR 984,210 (5.04% of
  gross); net revenue PKR 18,547,390.
- 2025: 663 orders, net PKR 10,831,570. H1 2026: 550 orders,
  1,016 lines, net PKR 7,715,820; H1 2025 net PKR 5,210,330
  (YoY +48.09%).
- Monthly net, H1 2026: Jan 962,950 · Feb 969,380 · Mar 989,610 ·
  Apr 1,524,010 · May 1,530,690 · Jun 1,739,180.
- Monthly net, 2025: Jan 836,550 · Feb 795,100 · Mar 845,850 ·
  Apr 903,650 · May 828,900 · Jun 1,000,280 · Jul 1,045,210 ·
  Aug 773,570 · Sep 799,210 · Oct 793,400 · Nov 1,263,760 ·
  Dec 946,090.
- Net by category, H1 2026: Electronics PKR 3,559,950 (46.14%) ·
  Furniture PKR 2,089,980 (27.09%) · Kitchen PKR 1,824,930 (23.65%) ·
  Stationery PKR 240,960 (3.12%).
- Net by channel, H1 2026: Online PKR 3,451,470 (44.73%, 239 orders) ·
  Phone PKR 2,348,680 (30.44%, 171) · In-Store PKR 1,915,670
  (24.83%, 140).
- Top product, H1 2026: Mechanical Keyboard PKR 1,486,650 (19.27%).
- Repeat customers, H1 2026: 159 of 251 customers who ordered
  (63.35%).
- Targets, H1 2026: PKR 7,850,000 vs actual PKR 7,715,820
  (variance -1.71%, PKR 134,180 short).

## Known quirks

- **SAMPLE data only.** The store, the sales, the customers and
  the targets are invented to teach the measures.
- **The story is planted, not found.** Real business stories are
  messier — the promo effect, the weak category and the strong
  channel would overlap and need untangling. This pack plants
  each thread cleanly so the measure, not the untangling, is what
  gets practised.
- **The discount lives on the order, not the line.** A real shop
  discounts some lines and not others; here the whole order
  shares one discount, which is what makes the net-revenue
  arithmetic clean enough to check by hand — and why the pack's
  DAX uses one calculated column (`[Net Revenue]`) instead of
  repeating the discount logic in ten measures.
- **Targets are a plan, set before the orders.** In a real shop
  targets come from the budget meeting; here they come from a
  growth formula in `src/generate_data.py`, fixed before any
  order was generated, so the variance is honest.
