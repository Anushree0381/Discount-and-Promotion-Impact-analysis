# Power BI Dashboard & Screenshot Status

## Status: Manual Power BI Desktop Build & Screenshots PENDING

Microsoft Power BI Desktop is an interactive Windows GUI application and is **not installed / cannot be driven headlessly** in this automated session. Therefore:
- **No fake Power BI screenshots were created.**
- Complete DAX measures (`powerbi/DAX_MEASURES.md`), custom executive theme (`powerbi/theme_retail_analytics.json`), and a step-by-step build guide (`powerbi/MANUAL_BUILD_GUIDE.md`) have been prepared and verified against the Star Schema CSVs.

## How to Capture Genuine Power BI Screenshots
1. Follow `powerbi/MANUAL_BUILD_GUIDE.md` in **Power BI Desktop**.
2. Save the dashboard as `powerbi/Discount_Promotion_Impact_Analysis.pbix`.
3. Capture full-screen PNGs of all three pages and save them here:
   - `01_executive_overview.png` (Page 1: Executive Overview)
   - `02_discount_analysis.png` (Page 2: Discount Analysis)
   - `03_promotion_performance.png` (Page 3: Promotion Performance)
