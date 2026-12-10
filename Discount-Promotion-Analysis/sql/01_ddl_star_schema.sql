-- ============================================================================
-- Project 5: Discount and Promotion Impact Analysis
-- Script 01: Oracle SQL DDL - Star Schema & Staging Layer
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- ============================================================================

-- Clean re-run safety (comment out on first run if tables do not exist)
-- DROP TABLE fact_sales CASCADE CONSTRAINTS;
-- DROP TABLE stg_retail_sales_raw CASCADE CONSTRAINTS;
-- DROP TABLE dim_promotion CASCADE CONSTRAINTS;
-- DROP TABLE dim_product CASCADE CONSTRAINTS;
-- DROP TABLE dim_region CASCADE CONSTRAINTS;
-- DROP TABLE dim_date CASCADE CONSTRAINTS;

CREATE TABLE dim_date (
    date_key                  NUMBER(8)     PRIMARY KEY,
    order_date                DATE          NOT NULL UNIQUE,
    calendar_year             NUMBER(4)     NOT NULL,
    calendar_quarter          VARCHAR2(2)   NOT NULL,
    month_num                 NUMBER(2)     NOT NULL,
    month_name                VARCHAR2(10)  NOT NULL,
    week_num                  NUMBER(2)     NOT NULL,
    day_of_week               NUMBER(1)     NOT NULL,
    day_name                  VARCHAR2(10)  NOT NULL,
    is_weekend                NUMBER(1)     DEFAULT 0 CHECK (is_weekend IN (0, 1)),
    is_promo_calendar_day     NUMBER(1)     DEFAULT 0 CHECK (is_promo_calendar_day IN (0, 1)),
    active_promo_count        NUMBER(2)     DEFAULT 0,
    primary_calendar_promo_id VARCHAR2(20)  NOT NULL
);

CREATE TABLE dim_product (
    product_id                VARCHAR2(20)  PRIMARY KEY,
    product_name              VARCHAR2(120) NOT NULL,
    category                  VARCHAR2(50)  NOT NULL,
    unit_price                NUMBER(10, 2) NOT NULL CHECK (unit_price > 0),
    unit_cost                 NUMBER(10, 2) NOT NULL CHECK (unit_cost >= 0)
);

CREATE TABLE dim_region (
    region_id                 VARCHAR2(10)  PRIMARY KEY,
    region_name               VARCHAR2(30)  NOT NULL UNIQUE
);

CREATE TABLE dim_promotion (
    promo_id                  VARCHAR2(20)  PRIMARY KEY,
    promo_name                VARCHAR2(100) NOT NULL,
    start_date                DATE          NOT NULL,
    end_date                  DATE          NOT NULL,
    planned_discount_pct      NUMBER(5, 2)  NOT NULL CHECK (planned_discount_pct BETWEEN 0 AND 100),
    target_category           VARCHAR2(50)  NOT NULL,
    campaign_type             VARCHAR2(40)  NOT NULL,
    duration_days             NUMBER(4)     NOT NULL,
    CONSTRAINT chk_promo_dates CHECK (end_date >= start_date)
);

-- Staging table for raw CSV ingestion via SQL*Loader / SQL Developer Import
CREATE TABLE stg_retail_sales_raw (
    transaction_id            VARCHAR2(30),
    order_date_raw            VARCHAR2(20),
    product_id                VARCHAR2(20),
    category_raw              VARCHAR2(50),
    region_raw                VARCHAR2(30),
    channel_raw               VARCHAR2(30),
    quantity                  NUMBER(10),
    unit_price                NUMBER(10, 2),
    unit_cost                 NUMBER(10, 2),
    discount_flag             NUMBER(1),
    promo_id                  VARCHAR2(20),
    discount_pct              NUMBER(6, 2),
    gross_amount              NUMBER(12, 2),
    discount_amount           NUMBER(12, 2),
    net_amount                NUMBER(12, 2)
);

-- Core Fact Table (Grain: 1 unique cleaned retail transaction)
CREATE TABLE fact_sales (
    transaction_id            VARCHAR2(30)  PRIMARY KEY,
    date_key                  NUMBER(8)     NOT NULL,
    order_date                DATE          NOT NULL,
    product_id                VARCHAR2(20)  NOT NULL,
    category                  VARCHAR2(50)  NOT NULL,
    region                    VARCHAR2(30)  NOT NULL,
    channel                   VARCHAR2(20)  NOT NULL CHECK (channel IN ('Online', 'In-Store')),
    quantity                  NUMBER(10)    NOT NULL CHECK (quantity > 0),
    unit_price                NUMBER(10, 2) NOT NULL CHECK (unit_price > 0),
    unit_cost                 NUMBER(10, 2) NOT NULL CHECK (unit_cost >= 0),
    discount_flag             NUMBER(1)     NOT NULL CHECK (discount_flag IN (0, 1)),
    promo_id                  VARCHAR2(20)  DEFAULT 'NONE' NOT NULL,
    discount_pct              NUMBER(5, 2)  DEFAULT 0 CHECK (discount_pct BETWEEN 0 AND 100),
    gross_amount              NUMBER(12, 2) NOT NULL,
    discount_amount           NUMBER(12, 2) NOT NULL,
    net_amount                NUMBER(12, 2) NOT NULL,
    cogs_amount               NUMBER(12, 2) NOT NULL,
    gross_profit              NUMBER(12, 2) NOT NULL,
    is_overlap_promo_day      NUMBER(1)     DEFAULT 0 CHECK (is_overlap_promo_day IN (0, 1)),
    CONSTRAINT fk_fact_date    FOREIGN KEY (date_key)   REFERENCES dim_date (date_key),
    CONSTRAINT fk_fact_product FOREIGN KEY (product_id) REFERENCES dim_product (product_id),
    CONSTRAINT fk_fact_promo   FOREIGN KEY (promo_id)   REFERENCES dim_promotion (promo_id),
    CONSTRAINT fk_fact_region  FOREIGN KEY (region)     REFERENCES dim_region (region_name)
);

-- Indexes for Power BI & Analytical Query Performance
CREATE INDEX idx_fact_sales_date_key   ON fact_sales (date_key);
CREATE INDEX idx_fact_sales_promo_id   ON fact_sales (promo_id);
CREATE INDEX idx_fact_sales_disc_flag  ON fact_sales (discount_flag, order_date);
CREATE INDEX idx_fact_sales_category   ON fact_sales (category, region);
