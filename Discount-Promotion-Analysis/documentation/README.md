# Project 5: Discount and Promotion Impact Analysis

**Domain**: Retail & E-Commerce  
**Stack**: Python (`numpy` / `pandas` / `sqlite3`), Oracle SQL (DDL, SQL*Loader, Conditional Aggregation, Views), Power BI (Star Schema, DAX, Custom Theme)

---

## Project Overview
This project evaluates the revenue uplift, unit elasticity, gross profit impact, and post-promotion hangover of **6 retail promotional campaigns** across FY 2025 (`4,859` cleaned transactions, `$845,167.17` net revenue), comparing promotional windows against clean pre-promo (14-day) and full-year non-promo baselines.

### Key Edge Cases Tested & Resolved
1. **Overlapping Promotions (`PROMO-02` & `PROMO-03`, Mar 12–14)**: Deterministic precedence (`highest discount_pct -> category scope -> promo_id`) eliminates revenue double-counting (`0` duplicate `transaction_id` values).
2. **Zero-Sales Days (`2025-02-14`, `2025-05-01`, `2025-08-19`, `2025-10-22`)**: Full 365-day `DIM_DATE` calendar spine `LEFT JOIN` ensures outage days remain in daily average denominators.
3. **Outlier Days (`2025-04-08` B2B spike & `2025-10-25` reseller spike)**: Stratum-level IQR flagging (`Q3 + 1.5 * IQR`) provides both **Raw Uplift %** and **Outlier-Excluded Uplift %**.

---

## Repository Structure

```text
discount-promotion-impact-analysis/
├── data/
│   ├── raw/
│   │   ├── retail_sales_raw.csv          # 4,881 raw rows (with intentional anomalies)
│   │   ├── promotions_raw.csv            # 6 promotional campaigns
│   │   └── products_raw.csv              # 12 SKUs across 4 categories
│   └── processed/
│       ├── fact_sales_clean.csv          # 4,859 cleaned, deduplicated transactions
│       ├── dim_date.csv                  # 365-day FY 2025 calendar spine
│       ├── dim_product.csv               # Product dimension
│       ├── dim_promotion.csv             # Campaign dimension (+ NONE baseline)
│       ├── dim_region.csv                # Region dimension
│       ├── daily_promo_vs_baseline.csv   # Daily spine with zero-sales & IQR outlier flags
│       ├── promotion_uplift_summary.csv  # Pre / During / Post uplift scorecard
│       ├── quarantined_rows.csv          # Rejected negative/invalid rows
│       └── data_quality_metrics.json     # Audited DQ counts & totals
├── scripts/
│   ├── 01_generate_data.py               # Reproducible dataset generator
│   ├── 02_clean_and_analyze.py           # Cleaning, Star Schema export & uplift pipeline
│   └── 03_verify_reconciliation.py       # Automated SQLite/CSV & test-case verification
├── notebooks/
│   └── discount_impact_analysis.ipynb    # Interactive pandas/seaborn EDA notebook
├── sql/
│   ├── 01_ddl_star_schema.sql            # Oracle Star Schema & staging DDL
│   ├── 02_load_retail_sales.ctl          # SQL*Loader control file
│   ├── 02_etl_clean_and_load.sql         # Oracle staging-to-fact ETL
│   ├── 03_conditional_aggregation_queries.sql  # Promo vs baseline & test-case queries
│   └── 04_powerbi_views.sql              # Power BI-ready Oracle views
├── powerbi/
│   ├── DAX_MEASURES.md                   # Complete DAX measures & PBIX build guide
│   └── theme_retail_analytics.json       # Custom Power BI executive theme
├── docs/
│   ├── 01_problem_statement_and_kpis.md
│   ├── 02_star_schema_er_diagram.md
│   ├── 03_data_quality_report.md
│   ├── 04_insights_summary.md
│   └── 05_demo_video_script.md
├── requirements.txt
└── README.md
```

---

## Quickstart

```powershell
# 1. Generate raw dataset
python scripts/01_generate_data.py

# 2. Run cleaning, Star Schema export, and before/after uplift analysis
python scripts/02_clean_and_analyze.py

# 3. Run automated SQLite reconciliation & rubric test-case verification
python scripts/03_verify_reconciliation.py
```

See [powerbi/DAX_MEASURES.md](powerbi/DAX_MEASURES.md) for step-by-step instructions to build and save `powerbi/Discount_Promotion_Impact_Analysis.pbix`.
