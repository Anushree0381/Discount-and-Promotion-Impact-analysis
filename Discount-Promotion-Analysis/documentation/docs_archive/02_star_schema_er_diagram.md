# Star-Schema & ER Diagram

## 1. Star-Schema Architecture
- **Fact Table**: `FACT_SALES` (Grain: 1 unique cleaned retail transaction)
- **Dimension Tables**:
  - `DIM_DATE` (365 calendar days in FY 2025, enabling zero-sales day retention)
  - `DIM_PRODUCT` (12 SKUs across 4 retail categories with `unit_price` and `unit_cost`)
  - `DIM_PROMOTION` (6 promotional campaigns + `NONE` baseline surrogate key)
  - `DIM_REGION` (4 sales regions: North, South, East, West)

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SALES : "date_key"
    DIM_PRODUCT ||--o{ FACT_SALES : "product_id"
    DIM_PROMOTION ||--o{ FACT_SALES : "promo_id"
    DIM_REGION ||--o{ FACT_SALES : "region"

    DIM_DATE {
        NUMBER date_key PK
        DATE order_date
        NUMBER calendar_year
        VARCHAR2 calendar_quarter
        NUMBER month_num
        VARCHAR2 month_name
        NUMBER is_weekend
        NUMBER is_promo_calendar_day
        NUMBER active_promo_count
        VARCHAR2 primary_calendar_promo_id
    }

    DIM_PRODUCT {
        VARCHAR2 product_id PK
        VARCHAR2 product_name
        VARCHAR2 category
        NUMBER unit_price
        NUMBER unit_cost
    }

    DIM_PROMOTION {
        VARCHAR2 promo_id PK
        VARCHAR2 promo_name
        DATE start_date
        DATE end_date
        NUMBER planned_discount_pct
        VARCHAR2 target_category
        VARCHAR2 campaign_type
        NUMBER duration_days
    }

    DIM_REGION {
        VARCHAR2 region_id PK
        VARCHAR2 region_name
    }

    FACT_SALES {
        VARCHAR2 transaction_id PK
        NUMBER date_key FK
        DATE order_date
        VARCHAR2 product_id FK
        VARCHAR2 category
        VARCHAR2 region FK
        VARCHAR2 channel
        NUMBER quantity
        NUMBER discount_flag
        VARCHAR2 promo_id FK
        NUMBER discount_pct
        NUMBER gross_amount
        NUMBER discount_amount
        NUMBER net_amount
        NUMBER cogs_amount
        NUMBER gross_profit
        NUMBER is_overlap_promo_day
    }
```

## 2. Analytical Summary Views (Oracle & Power BI)
- `VW_PROMO_IMPACT_DAILY` / `daily_promo_vs_baseline.csv`: Calendar-grain (`365` rows) left-join of `DIM_DATE` to `FACT_SALES` with `is_zero_sales_day` and `is_outlier_day` flags.
- `VW_PROMO_UPLIFT_SUMMARY` / `promotion_uplift_summary.csv`: Campaign-grain (`6` rows) pre/during/post comparison table.
