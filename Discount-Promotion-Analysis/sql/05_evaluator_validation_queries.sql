-- ============================================================================
-- Project: Discount and Promotion Impact Analysis
-- Script 05: Complete Analytical & Power BI KPI Validation Queries (Oracle SQL)
-- Covers Page 1, Page 2, and Page 3 KPIs + Python Reconciliation Targets
-- ============================================================================

-- 1. PAGE 1: EXECUTIVE OVERVIEW KPIs (Total Sales, Profit, Orders, Avg Discount, Margin %)
SELECT
    COUNT(*)                                                                  AS total_transactions,
    COUNT(DISTINCT transaction_id)                                            AS total_orders,
    SUM(quantity)                                                             AS total_units_sold,
    ROUND(SUM(gross_amount), 2)                                               AS total_gross_revenue,
    ROUND(SUM(discount_amount), 2)                                            AS total_discount_cost,
    ROUND(SUM(net_amount), 2)                                                 AS total_net_sales,
    ROUND(SUM(gross_profit), 2)                                               AS total_gross_profit,
    ROUND(SUM(gross_profit) * 100.0 / NULLIF(SUM(net_amount), 0), 2)          AS gross_margin_pct,
    ROUND(AVG(discount_pct), 2)                                               AS avg_discount_pct_all,
    ROUND(AVG(CASE WHEN discount_flag = 1 THEN discount_pct END), 2)          AS avg_discount_pct_promo_only
FROM fact_sales;


-- 2. PAGE 1: MONTHLY SALES & PROFIT TREND (Calendar-Year 2025)
SELECT
    d.calendar_year,
    d.month_num,
    d.month_name,
    COUNT(f.transaction_id)                                                   AS total_orders,
    NVL(SUM(f.quantity), 0)                                                   AS total_units,
    NVL(ROUND(SUM(f.net_amount), 2), 0)                                       AS net_sales,
    NVL(ROUND(SUM(f.gross_profit), 2), 0)                                     AS gross_profit,
    ROUND(NVL(SUM(f.gross_profit), 0) * 100.0 / NULLIF(SUM(f.net_amount), 0), 2) AS margin_pct,
    NVL(ROUND(SUM(CASE WHEN f.discount_flag = 1 THEN f.net_amount ELSE 0 END), 2), 0) AS promo_sales,
    NVL(ROUND(SUM(CASE WHEN f.discount_flag = 0 THEN f.net_amount ELSE 0 END), 2), 0) AS non_promo_sales
FROM dim_date d
LEFT JOIN fact_sales f ON d.date_key = f.date_key
GROUP BY d.calendar_year, d.month_num, d.month_name
ORDER BY d.calendar_year, d.month_num;


-- 3. PAGE 2: SALES & PROFIT BY DISCOUNT CATEGORY (Find Most Profitable Discount Range)
SELECT
    CASE
        WHEN discount_pct = 0  THEN '0% (No Discount)'
        WHEN discount_pct <= 15 THEN '1% - 15% (Light)'
        WHEN discount_pct <= 25 THEN '16% - 25% (Moderate)'
        ELSE '26%+ (Deep Discount)'
    END                                                                       AS discount_category,
    COUNT(*)                                                                  AS order_count,
    SUM(quantity)                                                             AS total_units,
    ROUND(SUM(net_amount), 2)                                                 AS net_sales,
    ROUND(SUM(net_amount) * 100.0 / SUM(SUM(net_amount)) OVER (), 2)          AS sales_share_pct,
    ROUND(SUM(gross_profit), 2)                                               AS total_profit,
    ROUND(AVG(gross_profit), 2)                                               AS avg_profit_per_order,
    ROUND(SUM(gross_profit) * 100.0 / NULLIF(SUM(net_amount), 0), 2)          AS gross_margin_pct
FROM fact_sales
GROUP BY
    CASE
        WHEN discount_pct = 0  THEN '0% (No Discount)'
        WHEN discount_pct <= 15 THEN '1% - 15% (Light)'
        WHEN discount_pct <= 25 THEN '16% - 25% (Moderate)'
        ELSE '26%+ (Deep Discount)'
    END
ORDER BY MIN(discount_pct);


-- 4. PAGE 2: DISCOUNTED VS. NON-DISCOUNTED SALES & PROFIT
SELECT
    CASE WHEN discount_flag = 1 THEN 'Discounted' ELSE 'Non-Discounted' END   AS discount_status,
    COUNT(*)                                                                  AS order_count,
    SUM(quantity)                                                             AS total_units,
    ROUND(SUM(net_amount), 2)                                                 AS net_sales,
    ROUND(AVG(net_amount), 2)                                                 AS avg_order_sales,
    ROUND(SUM(gross_profit), 2)                                               AS total_profit,
    ROUND(SUM(gross_profit) * 100.0 / NULLIF(SUM(net_amount), 0), 2)          AS gross_margin_pct
FROM fact_sales
GROUP BY discount_flag
ORDER BY discount_flag DESC;


-- 5. PAGE 2: PRODUCT-WISE DISCOUNT PERFORMANCE (All 12 SKUs)
SELECT
    p.product_id,
    p.product_name,
    p.category,
    COUNT(*)                                                                  AS order_count,
    SUM(f.quantity)                                                           AS total_units,
    ROUND(SUM(f.net_amount), 2)                                               AS total_net_sales,
    ROUND(SUM(f.gross_profit), 2)                                             AS total_gross_profit,
    ROUND(SUM(f.gross_profit) * 100.0 / NULLIF(SUM(f.net_amount), 0), 2)      AS gross_margin_pct,
    ROUND(SUM(CASE WHEN f.discount_flag = 1 THEN f.net_amount ELSE 0 END), 2) AS promo_sales,
    ROUND(SUM(CASE WHEN f.discount_flag = 0 THEN f.net_amount ELSE 0 END), 2) AS non_promo_sales,
    ROUND(AVG(CASE WHEN f.discount_flag = 1 THEN f.discount_pct END), 2)      AS avg_promo_discount_pct
FROM fact_sales f
JOIN dim_product p ON f.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.category
ORDER BY total_net_sales DESC;


-- 6. PAGE 3: REGIONAL & CHANNEL PROMOTIONAL PERFORMANCE
SELECT
    f.region,
    f.channel,
    COUNT(*)                                                                  AS order_count,
    SUM(f.quantity)                                                           AS total_units,
    ROUND(SUM(f.net_amount), 2)                                               AS total_net_sales,
    ROUND(SUM(f.gross_profit), 2)                                             AS total_gross_profit,
    ROUND(SUM(f.gross_profit) * 100.0 / NULLIF(SUM(f.net_amount), 0), 2)      AS gross_margin_pct,
    ROUND(SUM(CASE WHEN f.discount_flag = 1 THEN f.net_amount ELSE 0 END), 2) AS promo_net_sales,
    ROUND(SUM(CASE WHEN f.discount_flag = 1 THEN f.net_amount ELSE 0 END) * 100.0
          / NULLIF(SUM(f.net_amount), 0), 2)                                  AS promo_sales_share_pct
FROM fact_sales f
GROUP BY f.region, f.channel
ORDER BY f.region, f.channel;


-- 7. PAGE 3: PROMOTION-WISE SALES & MARGIN SUMMARY (Excludes 'NONE')
SELECT
    pr.promo_id,
    pr.promo_name,
    pr.planned_discount_pct,
    pr.target_category,
    pr.duration_days,
    COUNT(f.transaction_id)                                                   AS promo_orders,
    SUM(f.quantity)                                                           AS promo_units,
    ROUND(SUM(f.gross_amount), 2)                                             AS promo_gross_revenue,
    ROUND(SUM(f.discount_amount), 2)                                          AS promo_discount_cost,
    ROUND(SUM(f.net_amount), 2)                                               AS promo_net_sales,
    ROUND(SUM(f.gross_profit), 2)                                             AS promo_gross_profit,
    ROUND(SUM(f.gross_profit) * 100.0 / NULLIF(SUM(f.net_amount), 0), 2)      AS promo_margin_pct
FROM dim_promotion pr
LEFT JOIN fact_sales f ON pr.promo_id = f.promo_id
WHERE pr.promo_id <> 'NONE'
GROUP BY pr.promo_id, pr.promo_name, pr.planned_discount_pct, pr.target_category, pr.duration_days
ORDER BY pr.promo_id;
