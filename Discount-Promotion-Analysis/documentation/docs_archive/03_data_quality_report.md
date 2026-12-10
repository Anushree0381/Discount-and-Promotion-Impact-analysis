# Data Quality & Reconciliation Report

## 1. Ingestion & Cleaning Summary
Executed via `scripts/02_clean_and_analyze.py` and verified against SQLite conditional aggregation via `scripts/03_verify_reconciliation.py`:

| Check / Anomaly Category | Count | Resolution Action |
| :--- | ---: | :--- |
| **Raw Input Rows (`retail_sales_raw.csv`)** | **4,881** | Read & audited |
| Exact Duplicate Rows Removed | 10 | Dropped duplicate records |
| Non-Positive Quantity / Unit Price | 6 | Quarantined to `data/processed/quarantined_rows.csv` |
| Invalid Discount % (`< 0` or `> 100`) | 2 | Quarantined to `data/processed/quarantined_rows.csv` |
| Overlapping Promo Duplicate Lines | 4 | Resolved via precedence (`highest discount_pct`, then scope) |
| Missing `discount_pct` on Promo Rows | 5 | Imputed from `promotions_raw.csv` (`planned_discount_pct`) |
| Mixed Date Formats (`DD/MM/YYYY`, `MM-DD-YYYY`) | 311 | Standardized to ISO `YYYY-MM-DD` |
| Inconsistent `region` / `channel` Casing | 15 | Normalized (`Title Case`, `In Store` -> `In-Store`) |
| **Cleaned Fact Rows (`fact_sales_clean.csv`)** | **4,859** | Loaded to Star Schema & reconciled |

---

## 2. Key Rubric Test Cases Verification

### Test Case 1: Overlapping Promotions (`PROMO-02` & `PROMO-03`)
- **Overlap Window**: `2025-03-12` to `2025-03-14` (3 calendar days where `Spring Tech Fest` 10% Electronics overlapped `Mid-Season Flash Sale` 25% Storewide).
- **Finding**: `46` transactions occurred on overlap calendar days, including `4` raw POS double-tagged duplicate lines.
- **Resolution**: Deterministic precedence selected `PROMO-03` (25% > 10%), resulting in **0 duplicate `transaction_id` values** in `fact_sales_clean.csv` and zero double-counted revenue.

### Test Case 2: Zero-Sales Days
- **Zero-Sales Dates Found**: `2025-02-14`, `2025-05-01`, `2025-08-19` (Non-Promo), and `2025-10-22` (mid-campaign during `PROMO-05` Festive Mega Sale).
- **Impact Check**: Retaining `2025-10-22` in the 10-day `PROMO-05` calendar denominator yields `$5,369.96/day` instead of an inflated `$5,966.62/day` (which would occur if zero-sales days were dropped by an `INNER JOIN`).

### Test Case 3: Outlier Days (IQR Method)
- **Strata Thresholds (`Q3 + 1.5 * IQR`)**:
  - Non-Promo Stratum Upper Bound: **`$3,663.40`** (7 days flagged, notably `2025-04-08` B2B corporate bulk order at **`$46,823.02`**)
  - Promo Stratum Upper Bound: **`$6,652.24`** (2 days flagged: `2025-10-25` reseller spike at **`$21,597.03`** and `2025-11-29` Black Friday peak at **`$6,721.97`**)
- **Impact Check**: Filtering outlier days reduces `PROMO-05` uplift from **`+155.17%`** (distorted by the `$21.6K` reseller spike) to its true organic uplift of **`+69.50%`**.

---

## 3. Cross-Tool Reconciliation
- **Cleaned CSV Total Net Revenue**: `$845,167.17` (`4,859` rows)
- **SQL Conditional Aggregation Total**: Promo `$98,678.50` + Non-Promo `$746,488.67` = **`$845,167.17`** (`0.00` variance)
- **Total Gross Revenue**: `$880,617.51` | **Total Discount Cost**: `$35,450.34` | **Total Gross Profit**: `$429,083.17`
