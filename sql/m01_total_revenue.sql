-- m01 — Total Revenue: the base measure every other measure divides,
-- compares or accumulates (Power BI DAX Measures Pack, Mini #26 —
-- SAMPLE data only)
--
-- PROBLEM: "how much did we sell?" is the first question a dashboard
-- answers, and every other measure in this pack is built on it — AOV
-- divides it, MoM/YoY compare it, YTD accumulates it, share splits
-- it, variance judges it against target. If this number is wrong,
-- all ten are wrong, so it is checked first and hardest.
--
-- DAX (dax/measures.dax, M01):
--   Total Revenue = SUM ( order_items[Net Revenue] )
-- where [Net Revenue] is the calculated column
--   quantity * unit_price_pkr * (1 - RELATED ( orders[discount_pct] )).
-- The SQL below computes the same number independently, line by line,
-- so the DAX value can be checked against it.
--
-- PERIOD: Jan–Jun 2026 (the current half). 2025 exists in the model
-- for the YoY measure (m05); it is NOT in this total.
--
-- RETURNS: 1 row.
-- EXPECTED: total_revenue_pkr = 7,715,820 (550 orders, 1,016 lines).
-- COMMON MISTAKE: SUM ( order_items[unit_price_pkr] ) — the catalogue
-- price, not the money taken. That forgets both quantity and the
-- order discount, and overstates revenue by the whole discount bill.

WITH mart AS (
    SELECT
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_date >= '2026-01-01'
      AND o.order_date <= '2026-06-30'
)
SELECT
    'M01' AS measure_id,
    'Total Revenue' AS measure_name,
    '2026-01 to 2026-06' AS period,
    SUM(net_pkr) AS total_revenue_pkr
FROM mart;
