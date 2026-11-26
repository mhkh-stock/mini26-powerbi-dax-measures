-- m05 — YoY Revenue Growth %: this half vs the same half last year
-- (Power BI DAX Measures Pack, Mini #26 — SAMPLE data only)
--
-- PROBLEM: MoM growth is noisy — a promo month makes the next month
-- look like a collapse. YoY growth compares like with like (the
-- same six months, one year apart), so seasonality and the promo
-- calendar cancel out. This is the measure a manager actually asks
-- for, and it is the reason this pack ships 18 months of data:
-- Mini #25 had no 2025, so it could never compute a YoY at all.
--
-- DAX (dax/measures.dax, M05):
--   YoY Revenue Growth % =
--   VAR CurrentRevenue = [Total Revenue]
--   VAR LastYearRevenue =
--       CALCULATE ( [Total Revenue],
--                   SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
--   RETURN DIVIDE ( CurrentRevenue - LastYearRevenue, LastYearRevenue )
-- SAMEPERIODLASTYEAR shifts the current filter context back exactly
-- one year — so the visual must be filtered to Jan–Jun 2026 for the
-- measure to compare with Jan–Jun 2025.
--
-- PERIOD: Jan–Jun 2026 vs Jan–Jun 2025.
--
-- RETURNS: 1 row.
-- EXPECTED: current PKR 7,715,820 vs prior PKR 5,210,330, +48.09%.
-- COMMON MISTAKE: comparing H1 2026 with the WHOLE of 2025 (all 12
-- months, PKR 10,831,570) — that makes growth look negative and is
-- the most common YoY error in the wild. YoY compares the SAME
-- period, never a half with a full year. The second classic mistake
-- is a Date table that starts in 2026: SAMEPERIODLASTYEAR then
-- returns blank, and the measure silently shows nothing.

WITH mart AS (
    SELECT
        CASE WHEN o.order_date >= '2026-01-01' THEN 'current'
             ELSE 'prior' END AS period,
        CAST(ROUND(i.quantity * i.unit_price_pkr
                   * (1.0 - o.discount_pct)) AS INTEGER) AS net_pkr
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE (o.order_date >= '2026-01-01'
           AND o.order_date <= '2026-06-30')
       OR (o.order_date >= '2025-01-01'
           AND o.order_date <= '2025-06-30')
),
totals AS (
    SELECT period, SUM(net_pkr) AS net_pkr
    FROM mart
    GROUP BY period
)
SELECT
    'M05' AS measure_id,
    'YoY Revenue Growth %' AS measure_name,
    '2026-01 to 2026-06' AS period_current,
    (SELECT net_pkr FROM totals WHERE period = 'current')
        AS revenue_current_pkr,
    '2025-01 to 2025-06' AS period_prior,
    (SELECT net_pkr FROM totals WHERE period = 'prior')
        AS revenue_prior_pkr,
    ROUND(((SELECT net_pkr FROM totals WHERE period = 'current')
           - (SELECT net_pkr FROM totals WHERE period = 'prior'))
          * 100.0
          / (SELECT net_pkr FROM totals WHERE period = 'prior'), 2)
        AS yoy_growth_pct;
