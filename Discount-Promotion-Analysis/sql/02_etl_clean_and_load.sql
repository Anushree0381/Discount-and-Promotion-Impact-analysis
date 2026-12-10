-- ============================================================================
-- Project 5: Discount and Promotion Impact Analysis
-- Script 02: Oracle SQL Staging-to-Fact ETL (Alternative to Python/SQL*Loader)
-- Handles: date normalization, region/channel casing, invalid row filtering,
--          missing discount imputation, and overlapping promotion precedence.
-- ============================================================================

INSERT INTO fact_sales (
    transaction_id,
    date_key,
    order_date,
    product_id,
    category,
    region,
    channel,
    quantity,
    unit_price,
    unit_cost,
    discount_flag,
    promo_id,
    discount_pct,
    gross_amount,
    discount_amount,
    net_amount,
    cogs_amount,
    gross_profit,
    is_overlap_promo_day
)
WITH parsed_staging AS (
    SELECT
        s.transaction_id,
        CASE
            WHEN REGEXP_LIKE(TRIM(s.order_date_raw), '^\d{4}-\d{2}-\d{2}$')
                THEN TO_DATE(TRIM(s.order_date_raw), 'YYYY-MM-DD')
            WHEN REGEXP_LIKE(TRIM(s.order_date_raw), '^\d{2}/\d{2}/\d{4}$')
                THEN TO_DATE(TRIM(s.order_date_raw), 'DD/MM/YYYY')
            WHEN REGEXP_LIKE(TRIM(s.order_date_raw), '^\d{2}-\d{2}-\d{4}$')
                THEN TO_DATE(TRIM(s.order_date_raw), 'MM-DD-YYYY')
        END AS order_date,
        s.product_id,
        p.category,
        INITCAP(TRIM(s.region_raw)) AS region,
        CASE
            WHEN LOWER(REPLACE(TRIM(s.channel_raw), '-', ' ')) = 'in store' THEN 'In-Store'
            WHEN LOWER(TRIM(s.channel_raw)) = 'online' THEN 'Online'
            ELSE INITCAP(TRIM(s.channel_raw))
        END AS channel,
        s.quantity,
        s.unit_price,
        s.unit_cost,
        s.discount_flag,
        NVL(TRIM(s.promo_id), 'NONE') AS promo_id,
        CASE
            WHEN s.discount_pct IS NULL AND s.discount_flag = 1 AND pr.planned_discount_pct IS NOT NULL
                THEN pr.planned_discount_pct
            ELSE NVL(s.discount_pct, 0)
        END AS effective_discount_pct
    FROM stg_retail_sales_raw s
    JOIN dim_product p ON p.product_id = s.product_id
    LEFT JOIN dim_promotion pr ON pr.promo_id = NVL(TRIM(s.promo_id), 'NONE')
    WHERE s.quantity > 0
      AND s.unit_price > 0
      AND NVL(s.discount_pct, 0) BETWEEN 0 AND 100
),
deduplicated_overlap AS (
    SELECT
        ps.*,
        ROW_NUMBER() OVER (
            PARTITION BY ps.transaction_id
            ORDER BY
                ps.effective_discount_pct DESC,
                CASE WHEN pr.target_category = 'ALL' THEN 1 ELSE 0 END ASC,
                ps.promo_id ASC
        ) AS rn
    FROM parsed_staging ps
    LEFT JOIN dim_promotion pr ON pr.promo_id = ps.promo_id
)
SELECT
    d.transaction_id,
    TO_NUMBER(TO_CHAR(d.order_date, 'YYYYMMDD')) AS date_key,
    d.order_date,
    d.product_id,
    d.category,
    d.region,
    d.channel,
    d.quantity,
    d.unit_price,
    d.unit_cost,
    d.discount_flag,
    d.promo_id,
    d.effective_discount_pct,
    ROUND(d.quantity * d.unit_price, 2) AS gross_amount,
    ROUND((d.quantity * d.unit_price) * (d.effective_discount_pct / 100), 2) AS discount_amount,
    ROUND((d.quantity * d.unit_price) * (1 - d.effective_discount_pct / 100), 2) AS net_amount,
    ROUND(d.quantity * d.unit_cost, 2) AS cogs_amount,
    ROUND(((d.quantity * d.unit_price) * (1 - d.effective_discount_pct / 100)) - (d.quantity * d.unit_cost), 2) AS gross_profit,
    CASE WHEN dd.active_promo_count > 1 THEN 1 ELSE 0 END AS is_overlap_promo_day
FROM deduplicated_overlap d
JOIN dim_date dd ON dd.order_date = d.order_date
WHERE d.rn = 1;

COMMIT;
