-- m07 — Revenue Share %: each category's slice of the total
-- (Power BI DAX Measures Pack, Mini #26 — SAMPLE data only)
--
-- PROBLEM: "Electronics made PKR 3,559,950" is a number; "Electronics
-- is 46.14% of revenue" is a decision — it says where the shop
-- actually lives, and that Stationery (3.12%) is a rounding error
-- no matter how many Notebook Sets it sells. Share is the measure
-- that turns a ranking into a strategy.
--
-- DAX (dax/measures.dax, M07):
--   Revenue Share % =
--   DIVIDE (
--       [Total Revenue],
--       CALCULATE ( [Total Revenue], ALL ( products[category] ) )
--   )
-- ALL ( products[category] ) removes the category filter from the
-- denominator only, so the numerator is the category and the
-- denominator is the whole half. ALL ( products ) would also work
-- here; ALL ( products[category] ) is the precise version — it
-- removes exactly one filter and leaves the rest (e.g. the date)
-- alone.
--
-- PERIOD: Jan–Jun 2026 (the current half).
--
-- RETURNS: 4 rows, one per category, largest first.
-- EXPECTED: Electronics PKR 3,559,950 (46.14%) · Furniture
-- PKR 2,089,980 (27.09%) · Kitchen PKR 1,824,930 (23.65%) ·
-- Stationery PKR 240,960 (3.12%). Shares sum to 100.00%.
-- COMMON MISTAKE: ALLSELECTED instead of ALL — ALLSELECTED keeps
-- the user's slicer selections in the denominator, so the shares
-- no longer sum to 100% the moment someone filters to two
-- categories. ALLSELECTED has its uses (a "share of what is
-- shown" visual); a category share that must sum to 100% is not
-- one of them. The other classic mistake is dividing by the
-- category's own total — a share of 100% for every category.

WITH mart AS (
    SELECT
        p.category,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    JOIN products AS p ON p.product_code = i.product_code
    WHERE o.order_date >= '2026-01-01'
      AND o.order_date <= '2026-06-30'
),
cat AS (
    SELECT category, SUM(net_pkr) AS net_pkr
    FROM mart
    GROUP BY category
)
SELECT
    category,
    net_pkr,
    ROUND(net_pkr * 100.0 / (SELECT SUM(net_pkr) FROM cat), 2)
        AS share_pct
FROM cat
ORDER BY net_pkr DESC;
