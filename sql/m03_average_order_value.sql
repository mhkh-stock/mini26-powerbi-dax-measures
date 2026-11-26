-- m03 — Average Order Value: revenue per order, the size half of the
-- story (Power BI DAX Measures Pack, Mini #26 — SAMPLE data only)
--
-- PROBLEM: "revenue is up" can mean more orders or bigger orders,
-- and the fix is different for each. AOV splits the two: in this
-- half, revenue rose on volume (the Apr–May promo) while AOV fell,
-- because the promo orders were smaller and discounted.
--
-- DAX (dax/measures.dax, M03):
--   Average Order Value = DIVIDE ( [Total Revenue], [Total Orders] )
-- DIVIDE returns blank instead of an error when there are no orders
-- (an empty month, a filter that matches nothing).
--
-- PERIOD: Jan–Jun 2026 (the current half).
--
-- RETURNS: 1 row.
-- EXPECTED: avg_order_value_pkr = 14,028.76 on PKR 7,715,820 / 550 orders.
-- COMMON MISTAKE: AVERAGE ( orders[order_total] ) — there is no
-- order-total column in a star schema, and averaging a line-level
-- column (quantity * price) gives the average LINE value, not the
-- average ORDER value. AOV is always a ratio of two measures, never
-- an average of a column.

SELECT
    'M03' AS measure_id,
    'Average Order Value' AS measure_name,
    '2026-01 to 2026-06' AS period,
    SUM(net_pkr) AS total_revenue_pkr,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(net_pkr) * 1.0 / COUNT(DISTINCT order_id), 2)
        AS avg_order_value_pkr
FROM (
    SELECT
        o.order_id,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_date >= '2026-01-01'
      AND o.order_date <= '2026-06-30'
);
