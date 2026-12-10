# Discount and Promotion Impact Analysis

An end-to-end retail analytics & interactive BI pipeline evaluating **revenue uplift**, **unit elasticity**, **gross profit impact**, **discount margin compression**, and **post-promotion hangover** across **6 FY 2025 promotional campaigns**.

---

## Project Overview

Promotions drive higher basket sizes and short-term order volume, but unmonitored discounting erodes gross margin and naive before/after reporting suffers from overlapping campaign double-counting, omitted zero-sales days, and B2B bulk-order distortion.

This project implements a full Star Schema analytics pipeline across **Python**, **Streamlit**, **Oracle SQL**, **SQLite**, and **Power BI**:

- **Audited Dataset:** `4,881` raw transaction rows cleaned to **`4,859` verified orders** (`10` exact duplicates removed, `8` invalid rows quarantined, `311` mixed date formats standardized, `4` overlapping promotion lines resolved).
- **FY 2025 Financial Totals:** **`$880,617.51`** gross revenue, **`$35,450.34`** discount cost, **`$845,167.17`** net revenue, and **`$429,083.17`** gross profit (**`50.77%`** blended margin).
- **Edge-Case Governance:**
  1. **Overlapping Promotions (`PROMO-02` & `PROMO-03`, Mar 12–14):** Deterministic precedence (`highest discount_pct -> category scope -> promo_id`) eliminates revenue double-counting (`0` duplicate `transaction_id` values).
  2. **Zero-Sales Days (`2025-02-14`, `2025-05-01`, `2025-08-19`, `2025-10-22`):** Full **365-day `DIM_DATE` calendar spine** `LEFT JOIN` retains outage days in daily average denominators.
  3. **IQR Outlier Days (`9` flagged days, incl. `2025-04-08` & `2025-10-25`):** Stratum-level IQR flagging (`Q3 + 1.5 × IQR`) separates bulk reseller spikes from organic demand (e.g., `PROMO-05` drops from `+155.17%` raw lift to `+69.50%` outlier-excluded lift).

---

## Technologies Used

| Layer | Tools & Libraries |
| :--- | :--- |
| **Interactive Web Dashboard** | Streamlit, Plotly |
| **Data Engineering & EDA** | Python 3.13, Pandas, NumPy, Matplotlib, Seaborn, Jupyter Notebook (`nbconvert`) |
| **Database & Warehousing** | Oracle SQL (DDL Star Schema, SQL*Loader, ETL, Conditional Aggregation, Power BI Views), SQLite3 |
| **Business Intelligence** | Microsoft Power BI (3-Page Spec, DAX Measures, Custom JSON Theme, Build Guide) |
| **Automated Testing & Reports** | Automated Validation Suite (`TC-01`–`TC-09`), ReportLab (PDF), `python-docx` (DOCX), Pillow |

---

## Key Features

- **Interactive Streamlit Dashboard (`app.py`):** Multi-tab executive dashboard with dynamic filters (Date Range, Category, Region, Channel, Discount Band, IQR Outlier Toggle), KPI cards, Plotly charts, Data Quality audit tables, and CSV export.
- **Star Schema Architecture:** Normalized `FACT_SALES` linked to `DIM_DATE`, `DIM_PRODUCT`, `DIM_PROMOTION`, and `DIM_REGION`.
- **Reproducible ETL & Testing:** End-to-end Python pipeline (`python/01`–`06`) plus automated reconciliation verifying `$0.00` variance between Python CSVs and SQLite SQL aggregation.
- **Executive Documentation & Final Reports:** Ready-to-submit A4 PDF and editable DOCX reports with embedded charts, terminal captures, and business recommendations.

---

## Folder Structure

```text
Discount-Promotion-Analysis/
├── app.py                                 # Interactive Streamlit & Plotly web application
├── requirements.txt                       # Python & Streamlit dependencies
├── .gitignore                             # Excludes venvs, credentials, logs, and temp files
├── FINAL_CHECKLIST.md                     # Phase-by-phase completion checklist
├── data/
│   ├── raw/                               # 3 raw CSV inputs (sales, products, promotions)
│   └── processed/                         # Cleaned Star Schema tables, JSON metrics & EDA summaries
├── python/
│   ├── 01_generate_data.py                # Reproducible FY 2025 retail dataset generator
│   ├── 02_clean_and_analyze.py            # Cleaning, overlap resolution, Star Schema & uplift ETL
│   ├── 03_verify_reconciliation.py        # SQLite vs. Python financial reconciliation
│   ├── 04_eda_and_visualizations.py       # EDA metrics & 11 high-resolution PNG charts
│   ├── 05_project_testing.py              # Automated test suite (TC-01 through TC-09)
│   └── 06_generate_reports.py             # ReportLab PDF & python-docx DOCX report generator
├── notebooks/
│   └── discount_impact_analysis.ipynb     # Executed Jupyter Notebook with inline outputs
├── sql/
│   ├── 01_ddl_star_schema.sql             # Oracle Star Schema & staging DDL
│   ├── 02_load_retail_sales.ctl           # SQL*Loader control file
│   ├── 02_etl_clean_and_load.sql          # Oracle staging-to-fact ETL & deduplication
│   ├── 03_conditional_aggregation_queries.sql
│   ├── 04_powerbi_views.sql               # Power BI-ready Oracle views
│   └── 05_evaluator_validation_queries.sql
├── powerbi/
│   ├── DAX_MEASURES.md                    # Complete DAX measure definitions
│   ├── MANUAL_BUILD_GUIDE.md              # Step-by-step Power BI Desktop build guide
│   └── theme_retail_analytics.json        # Custom executive theme
├── screenshots/
│   ├── python/                            # 12 genuine terminal & visualization PNGs
│   ├── sql/                               # SQLite SQL pre-check screenshot & Oracle notes
│   └── powerbi/                           # Power BI build instructions
├── documentation/
│   ├── SCREENSHOT_INDEX.md                # Full index of captured & pending screenshots
│   ├── TESTING_RESULTS.md                 # Expected vs. actual test matrix (8 PASS, 2 Pending)
│   └── docs_archive/                      # Problem statement, ER diagram, DQ & insights docs
└── reports/
    ├── Discount_Promotion_Impact_Analysis_Report.docx
    └── Discount_Promotion_Impact_Analysis_Report.pdf
```

---

## Screenshots & Visual Results

### Daily Net Revenue Timeline & Campaign Uplift
![Daily Revenue Timeline](screenshots/python/04_chart_daily_revenue_timeline.png)
![Campaign Uplift Comparison](screenshots/python/05_chart_campaign_uplift_comparison.png)

### Discount Band Margin Compression & Before/During/After Promo Impact
![Discount Band Margin](screenshots/python/08_chart_discount_band_margin.png)
![Before During After Promo](screenshots/python/06_chart_before_during_after_promo.png)

### Automated Verification & SQLite Pre-Check
![Automated Testing Suite](screenshots/python/12_terminal_testing_suite.png)
![SQLite SQL Pre-Check](screenshots/sql/01_sqlite_sql_precheck_output.png)

---

## Setup & Installation Instructions

### 1. Clone the Repository
```bash
git clone https://github.com/Anushree0381/Discount-and-Promotion-Impact-analysis.git
cd Discount-and-Promotion-Impact-analysis/Discount-Promotion-Analysis
```

### 2. Create a Virtual Environment & Install Dependencies
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Launch the Interactive Streamlit Dashboard
```bash
streamlit run app.py
```

### 4. Re-run the Full Data, Testing & Report Pipeline (Optional)
```bash
python python/02_clean_and_analyze.py
python python/03_verify_reconciliation.py
python python/04_eda_and_visualizations.py
python python/05_project_testing.py
python python/06_generate_reports.py
```

### 5. Oracle SQL & Power BI Setup (Optional Local Tools)
- **Oracle SQL:** Connect to Oracle 19c/21c/23ai Free in SQL Developer and execute `sql/01_ddl_star_schema.sql` through `sql/05_evaluator_validation_queries.sql` in order.
- **Power BI Desktop:** Follow [`powerbi/MANUAL_BUILD_GUIDE.md`](powerbi/MANUAL_BUILD_GUIDE.md) and [`powerbi/DAX_MEASURES.md`](powerbi/DAX_MEASURES.md) to build the 3-page `.pbix` dashboard using `data/processed/*.csv` and `powerbi/theme_retail_analytics.json`.

---

## Validation Summary

- **Automated Checks (`8/8 PASS`):** `TC-01` (Nulls & Duplicates), `TC-02` (Date & Numeric Types), `TC-03` (Discount Range), `TC-04` (Qty/Price Quarantine), `TC-05` (Financial Precision `<= $0.01`), `TC-06` (Overlaps, Zero-Sales & Outliers), `TC-07a` (Python vs. SQLite `$0.00` variance), and `TC-09` (Chart & Metric Consistency).
- **Manual Environment Checks (`2 PENDING`):** `TC-07b` (Live Oracle DB GUI run) and `TC-08` (Power BI Desktop `.pbix` GUI build).
