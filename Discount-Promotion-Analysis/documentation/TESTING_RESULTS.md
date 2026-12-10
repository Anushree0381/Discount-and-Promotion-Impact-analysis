# Testing and Validation Results (`TESTING_RESULTS.md`)

Automated and manual verification log for **Discount and Promotion Impact Analysis**.

## 1. Summary Test Matrix

| Test ID | Test Case | Expected Result | Actual Measured Result | Status |
| :--- | :--- | :--- | :--- | :---: |
| **TC-01** | Missing & Duplicate Values | 0 nulls in cleaned fact; 0 duplicate transaction_ids; raw exact duplicates removed | nulls=0, dup_tx=0, raw_dups_removed=10 | **PASS** |
| **TC-02** | Date & Numeric Data Types | All order_date values valid YYYY-MM-DD; numeric metrics properly typed | bad_dates=0, mixed_dates_standardized=311 | **PASS** |
| **TC-03** | Invalid Discount Values | 0 clean rows outside [0, 100]; invalid raw discounts quarantined | clean_invalid_disc=0, quarantined_invalid_disc=2 | **PASS** |
| **TC-04** | Negative / Invalid Quantities & Prices | 0 clean rows with quantity <= 0 or unit_price <= 0; invalid rows quarantined | clean_invalid_qp=0, quarantined_qp=6 | **PASS** |
| **TC-05** | Financial Calculation Accuracy | gross_amount, discount_amount, net_amount, and gross_profit match formulas within +/-0.02 | max_net_diff=0.0100, max_profit_diff=0.0100 | **PASS** |
| **TC-06** | Edge Cases: Overlaps, Zero-Sales & Outliers | 365 calendar days retained; 3 overlap days resolved; 4 zero-sales & 9 IQR outlier days flagged | cal_days=365, overlap_days=3, zero_days=4, outlier_days=9 | **PASS** |
| **TC-07a** | Python vs. SQLite SQL Pre-Check | Row count, Net Revenue, and Gross Profit match SQL conditional aggregation | rows=4859, net=$845,167.17 (diff=$0.00), profit=$429,083.17 | **PASS** |
| **TC-07b** | Live Oracle Database Execution | Execute sql/01..05 against live Oracle 19c/21c/23ai Free & verify via oracledb | Oracle Database / SQL*Plus / SQL Developer not installed/running in environment | **PENDING (Manual)** |
| **TC-08** | Power BI Dashboard & KPI Verification | Saved .pbix file built with 3 pages; KPI cards match SQL totals ($845,167.17 net, $429,083.17 profit) | DAX_MEASURES.md & MANUAL_BUILD_GUIDE.md verified; .pbix present=False | **PENDING (Manual)** |
| **TC-09** | Graphs & Report Metrics Consistency | All 11 Python visual/terminal PNGs valid; eda_metrics.json matches fact_sales totals | valid_pngs=11/11, eda_net=$845,167.17 | **PASS** |

## 2. Items That Could Not Be Automated (Marked Pending)
1. **Live Oracle Database Execution (`TC-07b`):** Oracle Database / SQL Developer is not running in this environment. All Oracle DDL, ETL, conditional aggregation, and Power BI view scripts (`sql/01` through `sql/05`) have been syntax-reviewed and pre-validated via SQLite (`TC-07a`), and must be run in Oracle SQL Developer to capture `screenshots/sql/`.
2. **Interactive Power BI Desktop Build (`TC-08`):** Power BI Desktop requires manual GUI interaction to create `powerbi/Discount_Promotion_Impact_Analysis.pbix` and capture `screenshots/powerbi/` following `powerbi/MANUAL_BUILD_GUIDE.md`.
