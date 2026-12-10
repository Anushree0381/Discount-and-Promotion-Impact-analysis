# Screenshot Index (`Discount-Promotion-Analysis`)

All Python and SQLite pre-check screenshots below are genuine outputs captured directly from executed code. No screenshots were fabricated. Live Oracle SQL Developer and Power BI Desktop GUI screenshots are honestly marked **PENDING (Manual)** until executed on your local Oracle/Power BI installation.

---

## 1. Python Execution & Visualization Screenshots (`screenshots/python/`)

| # | Filename | Description | Related Report Section | Status |
| :-: | :--- | :--- | :--- | :---: |
| **1** | `01_terminal_dataset_preview_and_cleaning.png` | Raw CSV shapes, data types, first 6 rows, and verbatim execution output of `02_clean_and_analyze.py` | Section 14, 17 | Captured |
| **2** | `02_terminal_missing_duplicates_stats.png` | Missing value audit, 10 exact duplicates removed, 8 quarantined invalid rows, and descriptive stats | Section 17, 22 | Captured |
| **3** | `03_terminal_eda_and_reconciliation.png` | Core KPIs, discount band summary, campaign uplift scorecard, and `03_verify_reconciliation.py` pass output | Section 18, 22, 23 | Captured |
| **4** | `04_chart_daily_revenue_timeline.png` | FY 2025 daily net revenue timeline highlighting promo windows, 4 zero-sales days, and 9 IQR outlier days | Section 18, 19, 23 | Captured |
| **5** | `05_chart_campaign_uplift_comparison.png` | Grouped bar chart comparing Raw Revenue Uplift %, Outlier-Excluded Uplift %, and Gross Profit Uplift % | Section 19, 23 | Captured |
| **6** | `06_chart_before_during_after_promo.png` | Before (Pre-14d) vs. During vs. After (Post-14d) average daily net revenue across all 6 campaigns | Section 19, 23 | Captured |
| **7** | `07_chart_monthly_sales_and_profit.png` | Monthly Net Sales vs. Gross Profit line chart and Promo vs. Non-Promo stacked monthly revenue mix | Section 18, 19 | Captured |
| **8** | `08_chart_discount_band_margin.png` | Net Sales, Gross Profit, and Gross Margin (%) compression across 4 discount bands (`0%` to `26%+`) | Section 19, 23, 24 | Captured |
| **9** | `09_chart_category_and_product_perf.png` | Category-wise and SKU-wise (all 12 products) Net Sales vs. Gross Profit breakdown | Section 18, 19 | Captured |
| **10** | `10_chart_regional_channel_perf.png` | Regional (`East`, `North`, `West`, `South`) and Channel (`Online`, `In-Store`) Sales & Profit comparison | Section 18, 19 | Captured |
| **11** | `11_chart_discount_vs_profit_scatter.png` | Discount % vs. Transaction Gross Margin % boxplot (`r = -0.4876`) and campaign discount vs. uplift scatter | Section 19, 23 | Captured |
| **12** | `12_terminal_testing_suite.png` | Verbatim output of automated test suite `05_project_testing.py` (`TC-01` through `TC-09`) | Section 22 | Captured |

---

## 2. SQL Screenshots (`screenshots/sql/`)

| # | Filename | Description | Related Report Section | Status |
| :-: | :--- | :--- | :--- | :---: |
| **13** | `01_sqlite_sql_precheck_output.png` | Verbatim output of SQLite SQL pre-validation (Category Conditional Aggregation & Zero-Sales Calendar Spine) | Section 20, 22 | Captured (SQLite Pre-Check) |
| **14** | `02_oracle_tables_created.png` | Live Oracle SQL Developer screenshot showing `DIM_*` and `FACT_SALES` tables & constraints | Section 20 | **PENDING (Manual Oracle Run)** |
| **15** | `03_oracle_query_results.png` | Live Oracle SQL Developer screenshot of conditional aggregation & uplift query outputs | Section 20, 22 | **PENDING (Manual Oracle Run)** |

---

## 3. Power BI Screenshots (`screenshots/powerbi/`)

| # | Filename | Description | Related Report Section | Status |
| :-: | :--- | :--- | :--- | :---: |
| **16** | `01_executive_overview.png` | Power BI Page 1: Executive Overview (KPI cards, Monthly Sales Trend, Category Sales) | Section 21 | **PENDING (Manual Power BI Desktop)** |
| **17** | `02_discount_analysis.png` | Power BI Page 2: Discount Analysis (Discount vs Profit, Discount Bands, Product Matrix) | Section 21 | **PENDING (Manual Power BI Desktop)** |
| **18** | `03_promotion_performance.png` | Power BI Page 3: Promotion Performance (Promo Sales, Regional Performance, Before/During/After, Uplift) | Section 21 | **PENDING (Manual Power BI Desktop)** |
