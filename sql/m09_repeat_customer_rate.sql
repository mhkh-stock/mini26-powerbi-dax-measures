-- m09 — Repeat Customer Rate %: the share of customers who came back
-- (Power BI DAX Measures Pack, Mini #26 — SAMPLE data only)
--
-- PROBLEM: revenue and orders say how much the shop sold; repeat
-- rate says whether anyone came back. A shop with 550 orders from
-- 550 different customers is a leaky bucket — every sale has to be
-- bought again with ads. This half, 63.35% of the customers who
-- ordered ordered more than once, so the base is real.
--
-- DAX (dax/measures.dax, M09):
--   Repeat Customer Rate % =
--   VAR CustomersWithOrders = VALUES ( orders[customer_code] )
--   VAR RepeatCustomers =
--       FILTER ( CustomersWithOrders,
--                CALCULATE ( [Total Orders] ) > 1 )
--   RETURN DIVIDE ( COUNTROWS ( RepeatCustomers ),
--                   COUNTROWS ( CustomersWithOrders ) )
-- VALUES ( orders[customer_code] ) is the customers who actually
-- ordered in the current filter context — not the whole customer
-- table, which includes people who never bought anything. The
-- CALCULATE inside FILTER is the context transition: for each
-- customer, count THEIR orders.
--
-- PERIOD: Jan–Jun 2026 (the current half). A customer counts as a
-- repeat customer if they placed 2+ orders inside the half.
--
-- RETURNS: 1 row.
-- EXPECTED: 251 customers ordered; 159 ordered more than once;
-- repeat rate 63.35%.
-- COMMON MISTAKE: dividing by ALL customers (300 in the customer
-- table) instead of customers who ordered (251) — that counts 49
-- people who never bought anything as "not repeat customers" and
-- understates the rate to 53.00%. The denominator is customers
-- WITH orders, never the whole customer dimension. The second
-- classic mistake is COUNTROWS ( orders ) > 1 inside the FILTER
-- without CALCULATE — without the context transition it counts
-- every order in the whole table for every customer, and every
-- customer looks like a repeat customer.

WITH cust_orders AS (
    SELECT customer_code, COUNT(*) AS orders
    FROM orders
    WHERE order_date >= '2026-01-01'
      AND order_date <= '2026-06-30'
    GROUP BY customer_code
)
SELECT
    'M09' AS measure_id,
    'Repeat Customer Rate %' AS measure_name,
    '2026-01 to 2026-06' AS period,
    COUNT(*) AS customers_with_orders,
    SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END) * 100.0
          / COUNT(*), 2) AS repeat_rate_pct
FROM cust_orders;
