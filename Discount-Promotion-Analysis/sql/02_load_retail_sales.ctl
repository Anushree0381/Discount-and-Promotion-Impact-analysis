-- ============================================================================
-- Project 5: Discount and Promotion Impact Analysis
-- SQL*Loader Control File for Cleaned Star-Schema Fact Load
-- Run: sqlldr userid=USER/PASS@DB control=sql/02_load_retail_sales.ctl log=fact_load.log
-- ============================================================================
OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=50)
LOAD DATA
INFILE 'data/processed/fact_sales_clean.csv'
BADFILE 'fact_sales_clean.bad'
DISCARDFILE 'fact_sales_clean.dsc'
TRUNCATE
INTO TABLE fact_sales
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    transaction_id,
    date_key,
    order_date        DATE "YYYY-MM-DD",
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
