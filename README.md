# Discount and Promotion Impact Analysis

An end-to-end retail analytics & interactive BI pipeline evaluating **revenue uplift**, **unit elasticity**, **gross profit impact**, **discount margin compression**, and **post-promotion hangover** across **6 FY 2025 promotional campaigns**.

> **Main Project Folder:** [`Discount-Promotion-Analysis/`](Discount-Promotion-Analysis/)

---

## Project Overview

- **Audited Dataset:** `4,881` raw transaction rows cleaned to **`4,859` verified orders** across a complete **365-day `DIM_DATE` calendar spine**.
- **FY 2025 Financial Totals:** **`$880,617.51`** gross revenue, **`$35,450.34`** discount cost, **`$845,167.17`** net revenue, and **`$429,083.17`** gross profit (**`50.77%`** blended margin).
- **Edge Cases Resolved:**
  1. **Overlapping Promotions (`PROMO-02` & `PROMO-03`, Mar 12–14):** Deterministic precedence (`highest discount_pct -> category scope -> promo_id`) eliminates double-counting.
  2. **Zero-Sales Days (`2025-02-14`, `2025-05-01`, `2025-08-19`, `2025-10-22`):** Full 365-day `LEFT JOIN` spine preserves outage days in daily average denominators.
  3. **IQR Outlier Days (`9` flagged days, incl. `2025-04-08` & `2025-10-25`):** Stratum-level IQR flagging (`Q3 + 1.5 × IQR`) provides both **Raw Uplift %** and **Outlier-Excluded Uplift %**.

---

## Technologies Used

- **Interactive Web App:** Python 3.13, Streamlit, Plotly
- **Data Engineering & EDA:** Pandas, NumPy, Matplotlib, Seaborn, Jupyter Notebook
- **SQL Warehousing:** Oracle SQL (DDL Star Schema, SQL*Loader, ETL, Conditional Aggregation, Power BI Views), SQLite3
- **BI & Reporting:** Microsoft Power BI (DAX Measures, Custom Theme, Build Guide), ReportLab (PDF), `python-docx` (DOCX)

---

## Screenshots

![Daily Revenue Timeline](Discount-Promotion-Analysis/screenshots/python/04_chart_daily_revenue_timeline.png)
![Campaign Uplift Comparison](Discount-Promotion-Analysis/screenshots/python/05_chart_campaign_uplift_comparison.png)
![Discount Band Margin](Discount-Promotion-Analysis/screenshots/python/08_chart_discount_band_margin.png)

---

## Quickstart

```bash
git clone https://github.com/Anushree0381/Discount-and-Promotion-Impact-analysis.git
cd Discount-and-Promotion-Impact-analysis/Discount-Promotion-Analysis
pip install -r requirements.txt
streamlit run app.py
```

See [`Discount-Promotion-Analysis/README.md`](Discount-Promotion-Analysis/README.md) for complete documentation, pipeline scripts, SQL setup, Power BI build guide, and validation results.
