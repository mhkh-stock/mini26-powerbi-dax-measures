-- m06 — YTD Revenue: revenue accumulated since 1 January
-- (Power BI DAX Measures Pack, Mini #26 — SAMPLE data only)
--
-- PROBLEM: a single month's revenue tells you nothing about the year
-- so far. YTD accumulates January through the current month, so a
-- manager opening the dashboard in June sees the whole half in one
-- number — and the same measure, untouched, shows the Q1 total when
-- the visual is filtered to March.
--
-- DAX (dax/measures.dax, M06):
--   YTD Revenue = TOTALYTD ( [Total Revenue], 'Date'[Date] )
-- TOTALYTD is the one-line version; the explicit form is
--   CALCULATE ( [Total Revenue], DATESYTD ( 'Date'[Date] ) ).
-- Both need the Date table marked as a date table, and both reset
-- on 1 January — a fiscal year starting in another month needs the
-- optional year-end argument, which this pack does not use.
--
-- PERIOD: Jan–Jun 2026, one row per month, running total.
--
-- RETURNS: 6 rows, one per month.
-- EXPECTED: YTD at June 2026 = PKR 7,715,820 (the whole half).
-- YTD at March 2026 = PKR 2,921,940.
-- COMMON MISTAKE: writing YTD as a SUM over a hard-coded date range
-- (order_date >= '2026-01-01') — that "works" in June and breaks
-- the moment the visual moves to another month, because the range
-- never moves. TOTALYTD moves with the filter context; a hard-coded
-- range does not. The second classic mistake is a Date table with
-- missing days: DATESYTD over a gappy calendar returns a wrong
-- total and no error.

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
    month,
    net_pkr,
    SUM(net_pkr) OVER (ORDER BY month
                       ROWS BETWEEN UNBOUNDED PRECEDING
                                AND CURRENT ROW) AS ytd_revenue_pkr
FROM monthly
ORDER BY month;
