# 3-Minute Demo Video Walkthrough Script

1. **0:00 – 0:30 | Problem & Architecture**:
   - Introduce Project 5: *Discount and Promotion Impact Analysis (Retail & E-Commerce)*.
   - Show `docs/01_problem_statement_and_kpis.md` and `docs/02_star_schema_er_diagram.md` (Star Schema with `FACT_SALES` and `DIM_DATE`, `DIM_PRODUCT`, `DIM_PROMOTION`, `DIM_REGION`).
2. **0:30 – 1:15 | Python Cleaning & Edge-Case Handling**:
   - Run `python scripts/02_clean_and_analyze.py` and `python scripts/03_verify_reconciliation.py` in terminal.
   - Highlight how 4,881 raw rows become 4,859 clean rows (`$845,167.17` net revenue) while resolving:
     - Overlapping promos (`2025-03-12` to `2025-03-14`)
     - Zero-sales days (`365` calendar days kept via `DIM_DATE` spine)
     - IQR outlier days (`2025-04-08` and `2025-10-25`)
3. **1:15 – 2:00 | Oracle SQL Conditional Aggregation**:
   - Walk through `sql/03_conditional_aggregation_queries.sql` and `sql/04_powerbi_views.sql` showing `SUM(CASE WHEN discount_flag = 1 ...)` and `PERCENTILE_CONT` IQR thresholds.
4. **2:00 – 3:00 | Power BI Dashboard Walkthrough**:
   - Show Page 1 (*Executive Overview*): demonstrate `Month`, `Category`, `Region`, and `Channel` slicers updating KPI cards and Promo vs Baseline comparison chart.
   - Show Page 2 (*Drill-Down*): drill from `Category -> Product Name` to inspect the 35% discount margin compression on Electronics.
   - Show Page 3 (*Data Quality & Audit*): show the 4 Zero-Sales Days and IQR Outlier Days table.
