-- ============================================================================
-- Project 5: Discount and Promotion Impact Analysis
-- Script 03: Oracle SQL Conditional Aggregation & Edge-Case Analysis Queries
-- ============================================================================

-- 1. Overall Promo vs Non-Promo Conditional Aggregation by Category
SELECT
    f.category,
    COUNT(*)                                                                  AS total_transactions,
    SUM(CASE WHEN f.discount_flag = 1 THEN 1 ELSE 0 END)                      AS promo_transactions,
    SUM(CASE WHEN f.discount_flag = 0 THEN 1 ELSE 0 END)                      AS non_promo_transactions,
    ROUND(SUM(CASE WHEN f.discount_flag = 1 THEN f.net_amount ELSE 0 END), 2) AS promo_net_revenue,
    ROUND(SUM(CASE WHEN f.discount_flag = 0 THEN f.net_amount ELSE 0 END), 2) AS non_promo_net_revenue,
    ROUND(SUM(CASE WHEN f.discount_flag = 1 THEN f.discount_amount ELSE 0 END), 2) AS total_discount_cost,
    ROUND(
        SUM(CASE WHEN f.discount_flag = 1 THEN f.gross_profit ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN f.discount_flag = 1 THEN f.net_amount ELSE 0 END), 0),
        2
    )                                                                         AS promo_margin_pct,
    ROUND(
        SUM(CASE WHEN f.discount_flag = 0 THEN f.gross_profit ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN f.discount_flag = 0 THEN f.net_amount ELSE 0 END), 0),
        2
    )                                                                         AS non_promo_margin_pct
FROM fact_sales f
GROUP BY f.category
ORDER BY promo_net_revenue DESC;


-- 2. Test Case 2 (Zero-Sales Days): Full Calendar Spine LEFT JOIN
-- Ensures maintenance/outage days are NOT omitted from daily average denominators
SELECT
    d.order_date,
    d.day_name,
    d.is_promo_calendar_day,
    d.primary_calendar_promo_id,
    COUNT(f.transaction_id)          AS tx_count,
    NVL(SUM(f.quantity), 0)          AS total_units,
    NVL(ROUND(SUM(f.net_amount), 2), 0) AS net_revenue
FROM dim_date d
LEFT JOIN fact_sales f ON d.date_key = f.date_key
GROUP BY d.order_date, d.day_name, d.is_promo_calendar_day, d.primary_calendar_promo_id
HAVING COUNT(f.transaction_id) = 0
ORDER BY d.order_date;


-- 3. Test Case 3 (Outlier Days): IQR Upper Threshold Detection per Stratum
WITH daily_totals AS (
    SELECT
        d.order_date,
        d.is_promo_calendar_day,
        NVL(SUM(f.net_amount), 0) AS daily_net_revenue,
        COUNT(f.transaction_id)   AS tx_count
    FROM dim_date d
    LEFT JOIN fact_sales f ON d.date_key = f.date_key
    GROUP BY d.order_date, d.is_promo_calendar_day
),
iqr_bounds AS (
    SELECT
        is_promo_calendar_day,
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY daily_net_revenue) AS q1,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY daily_net_revenue) AS q3
    FROM daily_totals
    WHERE tx_count > 0
    GROUP BY is_promo_calendar_day
)
SELECT
    dt.order_date,
    CASE WHEN dt.is_promo_calendar_day = 1 THEN 'Promo' ELSE 'Non-Promo' END AS stratum,
    ROUND(dt.daily_net_revenue, 2) AS daily_net_revenue,
    ROUND(ib.q3 + 1.5 * (ib.q3 - ib.q1), 2) AS iqr_upper_threshold
FROM daily_totals dt
JOIN iqr_bounds ib ON ib.is_promo_calendar_day = dt.is_promo_calendar_day
WHERE dt.daily_net_revenue > (ib.q3 + 1.5 * (ib.q3 - ib.q1))
ORDER BY dt.order_date;


-- 4. Before / During / After Promotion Uplift Comparison (Conditional Aggregation)
WITH daily_spine AS (
    SELECT
        d.order_date,
        d.is_promo_calendar_day,
        NVL(SUM(f.net_amount), 0)   AS daily_net_revenue,
        NVL(SUM(f.gross_profit), 0) AS daily_gross_profit,
        NVL(SUM(f.quantity), 0)     AS daily_units
    FROM dim_date d
    LEFT JOIN fact_sales f ON d.date_key = f.date_key
    GROUP BY d.order_date, d.is_promo_calendar_day
)
SELECT
    p.promo_id,
    p.promo_name,
    p.planned_discount_pct,
    p.duration_days,
    ROUND(AVG(CASE
        WHEN ds.order_date BETWEEN p.start_date - 14 AND p.start_date - 1
         AND ds.is_promo_calendar_day = 0
        THEN ds.daily_net_revenue
    END), 2) AS pre_avg_daily_net,
    ROUND(AVG(CASE
        WHEN ds.order_date BETWEEN p.start_date AND p.end_date
        THEN ds.daily_net_revenue
    END), 2) AS during_avg_daily_net,
    ROUND(AVG(CASE
        WHEN ds.order_date BETWEEN p.end_date + 1 AND p.end_date + 14
         AND ds.is_promo_calendar_day = 0
        THEN ds.daily_net_revenue
    END), 2) AS post_avg_daily_net,
    ROUND(
        (
            AVG(CASE WHEN ds.order_date BETWEEN p.start_date AND p.end_date THEN ds.daily_net_revenue END)
            - AVG(CASE WHEN ds.order_date BETWEEN p.start_date - 14 AND p.start_date - 1 AND ds.is_promo_calendar_day = 0 THEN ds.daily_net_revenue END)
        ) * 100.0
        / NULLIF(AVG(CASE WHEN ds.order_date BETWEEN p.start_date - 14 AND p.start_date - 1 AND ds.is_promo_calendar_day = 0 THEN ds.daily_net_revenue END), 0),
        2
    ) AS uplift_vs_pre_pct
FROM dim_promotion p
CROSS JOIN daily_spine ds
WHERE p.promo_id <> 'NONE'
GROUP BY p.promo_id, p.promo_name, p.planned_discount_pct, p.duration_days, p.start_date, p.end_date
ORDER BY p.start_date;


-- 5. Test Case 1 (Overlapping Promotions Audit): Verify zero duplicate transaction IDs
SELECT
    COUNT(*)                        AS total_fact_rows,
    COUNT(DISTINCT transaction_id)  AS distinct_tx_ids,
    SUM(is_overlap_promo_day)       AS overlap_calendar_day_rows
FROM fact_sales;
