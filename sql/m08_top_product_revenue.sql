-- m08 — Top Product Revenue: the single best-selling product's revenue
-- (Power BI DAX Measures Pack, Mini #26 — SAMPLE data only)
--
-- PROBLEM: a category share says where the money is; the top product
-- says what exactly to protect — stock it, feature it, never let it
-- go out of stock in a promo. The measure returns the top
-- product's revenue as a NUMBER (for a KPI card), not the product's
-- name — the name belongs in the visual's title, the number in the
-- card.
--
-- DAX (dax/measures.dax, M08):
--   Top Product Revenue =
--   MAXX (
--       TOPN ( 1, ALL ( products[name] ), [Total Revenue] ),
--       [Total Revenue]
--   )
-- TOPN ( 1, ... ) keeps the single product with the highest revenue;
-- MAXX reads that product's revenue back out. ALL ( products[name] )
-- is what makes it the top product of the WHOLE half, not the top
-- product of whatever the visual already filtered to.
--
-- PERIOD: Jan–Jun 2026 (the current half).
--
-- RETURNS: 1 row.
-- EXPECTED: Mechanical Keyboard, PKR 1,486,650 (19.27% of the half).
-- COMMON MISTAKE: MAX ( products[unit_price_pkr] ) — the most
-- expensive product (Office Chair, PKR 18,000) is not the
-- best-selling one. Price is not revenue. The other classic mistake
-- is ranking by QUANTITY: the Wireless Mouse sells the most units
-- (225) but only PKR 516,750 of revenue, while the Notebook Set
-- sells the second-most units (217) and the least money
-- (PKR 240,960). Rank by the revenue measure, never by price or
-- by units.

WITH mart AS (
    SELECT
        p.name AS product_name,
        p.category,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    JOIN products AS p ON p.product_code = i.product_code
    WHERE o.order_date >= '2026-01-01'
      AND o.order_date <= '2026-06-30'
),
prod AS (
    SELECT product_name, category, SUM(net_pkr) AS net_pkr
    FROM mart
    GROUP BY product_name, category
)
SELECT
    product_name,
    category,
    net_pkr,
    ROUND(net_pkr * 100.0 / (SELECT SUM(net_pkr) FROM prod), 2)
        AS share_pct
FROM prod
ORDER BY net_pkr DESC
LIMIT 1;
