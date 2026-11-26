-- m10 — Target Variance %: actual revenue vs the monthly target
-- (Power BI DAX Measures Pack, Mini #26 — SAMPLE data only)
--
-- PROBLEM: "we made PKR 1,739,180 in June" is not a verdict — the
-- verdict is "we beat June's target by 15.95%". Variance is the
-- measure that turns a dashboard into a management meeting: it
-- needs a second table (targets, one row per month), a relationship
-- from targets[month] to the Date table, and the discipline to
-- compare actual with plan in the same filter context.
--
-- DAX (dax/measures.dax, M10):
--   Target Variance % =
--   VAR ActualRevenue = [Total Revenue]
--   VAR TargetRevenue = SUM ( targets[target_revenue_pkr] )
--   RETURN DIVIDE ( ActualRevenue - TargetRevenue, TargetRevenue )
-- SUM ( targets[...] ) — not a measure reference — because the
-- target is a plain column in its own table. The relationship
-- targets[month] → 'Date'[Date] is what makes the target follow
-- the month filter; without it, every month shows the whole
-- half's target.
--
-- PERIOD: Jan–Jun 2026, one row per month plus a TOTAL row.
-- Targets were set from a planned growth path BEFORE the orders
-- were generated (see data/README.md) — actuals land above some
-- months and below others, which is what a real budget looks like.
--
-- RETURNS: 7 rows — 6 months, then TOTAL.
-- EXPECTED: H1 2026 actual PKR 7,715,820 vs target PKR 7,850,000,
-- variance −1.71% (PKR 134,180 short — essentially on target).
-- Monthly: Jan −8.29% · Feb −15.71% · Mar −17.53% · Apr +12.89% ·
-- May −4.33% · Jun +15.95%. The promo months beat or nearly met
-- target on volume; the quiet Q1 months missed it.
-- COMMON MISTAKE: relating targets to the ORDERS table instead of
-- the Date table — the target then filters by order, and a month
-- with no orders shows no target at all. Targets relate to TIME,
-- never to transactions. The second classic mistake is
-- (Actual − Target) / Actual — variance is always measured against
-- the TARGET, because the target is the base the plan was set on.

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
    SELECT month, SUM(net_pkr) AS actual_pkr
    FROM mart
    GROUP BY month
)
SELECT
    m.month,
    m.actual_pkr,
    t.target_revenue_pkr AS target_pkr,
    m.actual_pkr - t.target_revenue_pkr AS variance_pkr,
    ROUND((m.actual_pkr - t.target_revenue_pkr) * 100.0
          / t.target_revenue_pkr, 2) AS variance_pct
FROM monthly AS m
JOIN targets AS t ON t.month = m.month || '-01'
UNION ALL
SELECT
    'TOTAL' AS month,
    SUM(actual_pkr),
    SUM(target_pkr),
    SUM(actual_pkr) - SUM(target_pkr),
    ROUND((SUM(actual_pkr) - SUM(target_pkr)) * 100.0
          / SUM(target_pkr), 2)
FROM (
    SELECT m.actual_pkr, t.target_revenue_pkr AS target_pkr
    FROM monthly AS m
    JOIN targets AS t ON t.month = m.month || '-01'
)
ORDER BY month;
