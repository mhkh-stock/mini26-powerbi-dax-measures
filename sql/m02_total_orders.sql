-- m02 — Total Orders: the count every rate in the pack divides by
-- (Power BI DAX Measures Pack, Mini #26 — SAMPLE data only)
--
-- PROBLEM: revenue alone cannot tell you whether the shop sold more
-- or sold bigger. Orders is the volume half of the story — M03
-- (Average Order Value) is M01 divided by this number, and M09
-- (Repeat Customer Rate) counts orders per customer.
--
-- DAX (dax/measures.dax, M02):
--   Total Orders = DISTINCTCOUNT ( orders[order_id] )
--
-- PERIOD: Jan–Jun 2026 (the current half).
--
-- RETURNS: 1 row.
-- EXPECTED: total_orders = 550.
-- COMMON MISTAKE: COUNTROWS ( order_items ) — that counts LINES
-- (1,016), not orders. An order with 3 lines is one order, and
-- counting lines as orders understates AOV by nearly half. Count
-- the order table, never the line table.

SELECT
    'M02' AS measure_id,
    'Total Orders' AS measure_name,
    '2026-01 to 2026-06' AS period,
    COUNT(*) AS total_orders
FROM orders
WHERE order_date >= '2026-01-01'
  AND order_date <= '2026-06-30';
