# Final Project Acceptance Checklist (`Discount-Promotion-Analysis`)

**Project Title:** Discount and Promotion Impact Analysis  
**Project Folder:** `c:\Users\ARUN KUMAR\Desktop\MT1-LABEXAM\Discount-Promotion-Analysis`  
**Original Backup Preserved:** `c:\Users\ARUN KUMAR\Desktop\MT1-LABEXAM\discount-promotion-impact-analysis` (untouched)

---

## 1. Completed Tasks

| Phase | Task | Verified Output / Artifact | Status |
| :---: | :--- | :--- | :---: |
| **Phase 1** | Inspect workspace & preserve backup | Original `discount-promotion-impact-analysis/` kept intact | **COMPLETED** |
| **Phase 2** | Install dependencies (`pandas`, `matplotlib`, `seaborn`, `nbconvert`, `reportlab`, `python-docx`, `pillow`) | Python 3.13 environment verified | **COMPLETED** |
| **Phase 2** | Execute Python cleaning & uplift pipeline | `python/02_clean_and_analyze.py` (`4,881` raw -> `4,859` clean rows) | **COMPLETED** |
| **Phase 2** | Execute EDA, correlations & chart generation | `python/04_eda_and_visualizations.py` -> `eda_metrics.json` + 11 PNGs | **COMPLETED** |
| **Phase 2** | Execute Jupyter Notebook with visible outputs | `notebooks/discount_impact_analysis.ipynb` executed via `nbconvert` | **COMPLETED** |
| **Phase 3** | Review & expand Oracle SQL scripts + SQLite pre-check | `sql/01`–`05` reviewed; SQLite pre-check passed (`$845,167.17` net, `0.00` variance) | **COMPLETED (SQLite Pre-Check)** |
| **Phase 4** | Verify DAX measures, theme & Power BI build guide | `powerbi/DAX_MEASURES.md`, `powerbi/MANUAL_BUILD_GUIDE.md`, `powerbi/theme_retail_analytics.json` | **COMPLETED (Specs Ready)** |
| **Phase 5** | Run automated testing & validation suite | `python/05_project_testing.py` -> `documentation/TESTING_RESULTS.md` (`8 PASS`, `2 PENDING`) | **COMPLETED** |
| **Phase 6** | Organize screenshots & screenshot index | `12` PNGs in `screenshots/python/`, `1` SQLite pre-check PNG in `screenshots/sql/`, `documentation/SCREENSHOT_INDEX.md` | **COMPLETED** |
| **Phase 7–8** | Generate A4 PDF & editable DOCX project reports | `reports/Discount_Promotion_Impact_Analysis_Report.pdf` (17 pages) & `.docx` (62 paragraphs, 7 tables, 13 embedded images) | **COMPLETED** |
| **Phase 9–10** | Final folder structure & re-execution verification | Re-ran `02`–`06` end-to-end; inspected PDF pages & DOCX structure | **COMPLETED** |

---

## 2. Pending Tasks (Require Manual Local Tools)

| Item | Reason Pending | Exact Manual Action Required |
| :--- | :--- | :--- |
| **Live Oracle SQL Execution & Screenshots (`screenshots/sql/`)** | Oracle Database / SQL Developer is not running in this environment | Connect to `localhost:1521/FREEPDB1` in Oracle SQL Developer, run `sql/01`–`05`, verify row reconciliation (`4,859` rows), and save screenshots in `screenshots/sql/` |
| **Power BI `.pbix` Build & Screenshots (`screenshots/powerbi/`)** | Power BI Desktop requires Windows GUI interaction | Follow `powerbi/MANUAL_BUILD_GUIDE.md`, save `powerbi/Discount_Promotion_Impact_Analysis.pbix`, verify KPIs match SQL, and capture Pages 1–3 into `screenshots/powerbi/` |
| **Personal / Institutional Report Placeholders** | Academic metadata not provided | Replace `[Student Full Name]`, `[Roll Number]`, `[Project Guide Name]`, `[College / University Name]` in `reports/Discount_Promotion_Impact_Analysis_Report.docx` and re-export PDF if needed |

---

## 3. Failed Tasks
* **None** among automated tasks (`0` failed tests in `TESTING_RESULTS.md`; `TC-01` through `TC-07a` and `TC-09` all **PASS**).
