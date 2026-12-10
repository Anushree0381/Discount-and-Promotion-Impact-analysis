-- ============================================================================
-- Project 5: Discount and Promotion Impact Analysis
-- Script 04: Oracle Views for Power BI Consumption
-- ============================================================================

CREATE OR REPLACE VIEW vw_promo_impact_daily AS
WITH daily_base AS (
    SELECT
        d.date_key,
        d.order_date,
        d.calendar_year,
        d.calendar_quarter,
        d.month_num,
        d.month_name,
        d.day_name,
        d.is_weekend,
        d.is_promo_calendar_day,
        d.active_promo_count,
        d.primary_calendar_promo_id,
        COUNT(f.transaction_id)                                              AS tx_count,
        NVL(SUM(f.quantity), 0)                                              AS total_units,
        NVL(ROUND(SUM(f.gross_amount), 2), 0)                                AS gross_revenue,
        NVL(ROUND(SUM(f.discount_amount), 2), 0)                             AS discount_amount,
        NVL(ROUND(SUM(f.net_amount), 2), 0)                                  AS net_revenue,
        NVL(ROUND(SUM(f.gross_profit), 2), 0)                                AS gross_profit,
        NVL(ROUND(SUM(CASE WHEN f.discount_flag = 1 THEN f.net_amount ELSE 0 END), 2), 0) AS promo_net_revenue,
        NVL(ROUND(SUM(CASE WHEN f.discount_flag = 0 THEN f.net_amount ELSE 0 END), 2), 0) AS non_promo_net_revenue,
        CASE WHEN COUNT(f.transaction_id) = 0 THEN 1 ELSE 0 END              AS is_zero_sales_day
    FROM dim_date d
    LEFT JOIN fact_sales f ON d.date_key = f.date_key
    GROUP BY
        d.date_key, d.order_date, d.calendar_year, d.calendar_quarter,
        d.month_num, d.month_name, d.day_name, d.is_weekend,
        d.is_promo_calendar_day, d.active_promo_count, d.primary_calendar_promo_id
),
iqr_bounds AS (
    SELECT
        is_promo_calendar_day,
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY net_revenue) AS q1,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY net_revenue) AS q3
    FROM daily_base
    WHERE is_zero_sales_day = 0
    GROUP BY is_promo_calendar_day
)
SELECT
    db.*,
    ROUND(ib.q3 + 1.5 * (ib.q3 - ib.q1), 2) AS iqr_upper_threshold,
    CASE WHEN db.net_revenue > (ib.q3 + 1.5 * (ib.q3 - ib.q1)) THEN 1 ELSE 0 END AS is_outlier_day
FROM daily_base db
JOIN iqr_bounds ib ON ib.is_promo_calendar_day = db.is_promo_calendar_day;


CREATE OR REPLACE VIEW vw_promo_uplift_summary AS
SELECT
    p.promo_id,
    p.promo_name,
    p.start_date,
    p.end_date,
    p.duration_days,
    p.planned_discount_pct,
    p.target_category,
    ROUND(AVG(CASE
        WHEN d.order_date BETWEEN p.start_date - 14 AND p.start_date - 1
         AND d.is_promo_calendar_day = 0
        THEN d.net_revenue
    END), 2) AS pre_avg_daily_net,
    ROUND(AVG(CASE
        WHEN d.order_date BETWEEN p.start_date AND p.end_date
        THEN d.net_revenue
    END), 2) AS during_avg_daily_net,
    ROUND(AVG(CASE
        WHEN d.order_date BETWEEN p.end_date + 1 AND p.end_date + 14
         AND d.is_promo_calendar_day = 0
        THEN d.net_revenue
    END), 2) AS post_avg_daily_net,
    ROUND(AVG(CASE
        WHEN d.order_date BETWEEN p.start_date AND p.end_date
         AND d.is_outlier_day = 0
        THEN d.net_revenue
    END), 2) AS during_avg_no_outlier,
    SUM(CASE
        WHEN d.order_date BETWEEN p.start_date AND p.end_date
        THEN d.is_zero_sales_day ELSE 0
    END) AS zero_sales_days_in_window,
    SUM(CASE
        WHEN d.order_date BETWEEN p.start_date AND p.end_date
        THEN d.is_outlier_day ELSE 0
    END) AS outlier_days_in_window
FROM dim_promotion p
CROSS JOIN vw_promo_impact_daily d
WHERE p.promo_id <> 'NONE'
GROUP BY
    p.promo_id, p.promo_name, p.start_date, p.end_date,
    p.duration_days, p.planned_discount_pct, p.target_category;


CREATE OR REPLACE VIEW vw_category_discount_bands AS
SELECT
    f.category,
    f.region,
    f.channel,
    CASE
        WHEN f.discount_pct = 0 THEN '0% (No Discount)'
        WHEN f.discount_pct <= 15 THEN '1% - 15% (Light)'
        WHEN f.discount_pct <= 25 THEN '16% - 25% (Moderate)'
        ELSE '26%+ (Deep Discount)'
    END AS discount_band,
    COUNT(*)                        AS transaction_count,
    SUM(f.quantity)                 AS total_units,
    ROUND(SUM(f.gross_amount), 2)   AS gross_revenue,
    ROUND(SUM(f.discount_amount), 2) AS discount_cost,
    ROUND(SUM(f.net_amount), 2)     AS net_revenue,
    ROUND(SUM(f.gross_profit), 2)   AS gross_profit,
    ROUND(SUM(f.gross_profit) * 100.0 / NULLIF(SUM(f.net_amount), 0), 2) AS gross_margin_pct
FROM fact_sales f
GROUP BY
    f.category, f.region, f.channel,
    CASE
        WHEN f.discount_pct = 0 THEN '0% (No Discount)'
        WHEN f.discount_pct <= 15 THEN '1% - 15% (Light)'
        WHEN f.discount_pct <= 25 THEN '16% - 25% (Moderate)'
        ELSE '26%+ (Deep Discount)'
    END;
