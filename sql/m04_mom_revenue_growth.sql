-- m04 — MoM Revenue Growth %: this month vs last month
-- (Power BI DAX Measures Pack, Mini #26 — SAMPLE data only)
--
-- PROBLEM: a monthly total with no comparison is trivia — "June made
-- PKR 1,739,180" means nothing until you know May made PKR
-- 1,530,690. MoM growth is the first time-intelligence measure
-- every dashboard needs, and it is also the first one that breaks
-- when the date table is wrong.
--
-- DAX (dax/measures.dax, M04):
--   MoM Revenue Growth % =
--   VAR CurrentMonthRevenue = [Total Revenue]
--   VAR PreviousMonthRevenue =
--       CALCULATE ( [Total Revenue], PREVIOUSMONTH ( 'Date'[Date] ) )
--   RETURN DIVIDE ( CurrentMonthRevenue - PreviousMonthRevenue,
--                   PreviousMonthRevenue )
-- PREVIOUSMONTH needs a proper Date table marked as a date table,
-- with one row per day and no gaps — a text month column will not do.
--
-- PERIOD: Jan–Jun 2026, one row per month. January has no MoM value
-- (NULL) — the pack does not invent a December 2025 month for the
-- comparison; the December 2025 total exists in m06's history, but
-- this measure's headline is the latest month.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: June 2026 PKR 1,739,180, +13.62% on May (PKR 1,530,690).
-- June rose while ORDERS fell (105 vs 122) — May's orders were
-- heavily discounted, June's were mostly full price, so revenue
-- rose on price, not volume. The MoM % alone hides that; read it
-- with the order count.
-- COMMON MISTAKE: comparing June with the YEAR-TO-DATE total, or
-- with the average month — both are real DAX errors that happen
-- when the PREVIOUSMONTH filter is written against the wrong table.
-- MoM compares one month with the month before it, nothing else.

WITH mart AS (
    SELECT
        strftime('%Y-%m', o.order_date) AS month,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_date >= '2026-01-01'
      AND o.order_date <= '2026-06-30'
),
monthly AS (
    SELECT month, SUM(net_pkr) AS net_pkr
    FROM mart
    GROUP BY month
)
SELECT
    m.month,
    m.net_pkr,
    ROUND((m.net_pkr - prev.net_pkr) * 100.0 / prev.net_pkr, 2)
        AS mom_net_change_pct
FROM monthly AS m
LEFT JOIN monthly AS prev
    ON prev.month = strftime('%Y-%m', date(m.month || '-01', '-1 month'))
ORDER BY m.month;
