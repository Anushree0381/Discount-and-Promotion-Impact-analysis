# Power BI Desktop Build & Verification Guide (Manual Click-by-Click)

> **Important Honesty Note:** Microsoft Power BI Desktop is a Windows GUI application and is not automated headless in this environment. Follow these exact click-by-click steps to build `powerbi/Discount_Promotion_Impact_Analysis.pbix` and capture your genuine screenshots into `screenshots/powerbi/`.

---

## Step 1: Load Data & Theme
1. Open **Power BI Desktop**.
2. Click **Get Data -> Text/CSV** (or **Oracle database** if your local Oracle 23ai Free instance is running) and load all 7 processed files from `data/processed/`:
   - `fact_sales_clean.csv` (rename table to `FactSales`)
   - `dim_date.csv` (rename to `DimDate`)
   - `dim_product.csv` (rename to `DimProduct`)
   - `dim_promotion.csv` (rename to `DimPromotion`)
   - `dim_region.csv` (rename to `DimRegion`)
   - `daily_promo_vs_baseline.csv` (rename to `DailyPromoVsBaseline`)
   - `promotion_uplift_summary.csv` (rename to `PromotionUpliftSummary`)
3. Click **View -> Themes (dropdown) -> Browse for themes** and select `powerbi/theme_retail_analytics.json`.

---

## Step 2: Configure Star-Schema Relationships & Sort Orders
1. Switch to **Model view** (left sidebar) and verify **Many-to-One (`*:1`) Single-Direction** relationships:
   - `FactSales[date_key]` -> `DimDate[date_key]`
   - `FactSales[product_id]` -> `DimProduct[product_id]`
   - `FactSales[promo_id]` -> `DimPromotion[promo_id]`
   - `FactSales[region]` -> `DimRegion[region_name]`
   - `DailyPromoVsBaseline[date_key]` -> `DimDate[date_key]`
2. Select `DimDate` -> **Table tools -> Mark as date table ->** select `order_date`.
3. Select `DimDate[month_name]` -> **Column tools -> Sort by column ->** select `month_num` (prevents alphabetical month sorting).
4. Create Drill-Down Hierarchies:
   - Right-click `DimDate[calendar_quarter]` -> **Create hierarchy** (`Date Hierarchy`) -> add `month_name` and `order_date`.
   - Right-click `DimProduct[category]` -> **Create hierarchy** (`Product Hierarchy`) -> add `product_name`.

---

## Step 3: Add Calculated Column & DAX Measures
1. In `FactSales`, click **New column**:
   ```dax
   Discount Category =
   SWITCH(
       TRUE(),
       FactSales[discount_pct] = 0, "0% (No Discount)",
       FactSales[discount_pct] <= 15, "1% - 15% (Light)",
       FactSales[discount_pct] <= 25, "16% - 25% (Moderate)",
       "26%+ (Deep Discount)"
   )
   ```
   And add `Discount Category Sort`:
   ```dax
   Discount Category Sort =
   SWITCH(
       FactSales[Discount Category],
       "0% (No Discount)", 1,
       "1% - 15% (Light)", 2,
       "16% - 25% (Moderate)", 3,
       4
   )
   ```
   Sort `FactSales[Discount Category]` by `Discount Category Sort`.
2. Create a `_Measures` table (**Home -> Enter Data -> Load**) and paste all measures from `powerbi/DAX_MEASURES.md` plus:
   ```dax
   Total Transactions = DISTINCTCOUNT(FactSales[transaction_id])
   Avg Discount % (All Orders) = AVERAGE(FactSales[discount_pct]) / 100
   Avg Discount % (Discounted Only) =
   CALCULATE(AVERAGE(FactSales[discount_pct]), FactSales[discount_flag] = 1) / 100
   ```

---

## Step 4: Build the 3 Required Dashboard Pages

### Global Slicers (Place on Top Bar, Sync Across All 3 Pages via **View -> Sync slicers**)
- **Month:** `DimDate[month_name]` (Dropdown)
- **Category:** `DimProduct[category]` (Dropdown)
- **Region:** `DimRegion[region_name]` (Tile buttons)
- **Discount Category:** `FactSales[Discount Category]` (Dropdown)

### Page 1: Executive Overview (`screenshots/powerbi/01_executive_overview.png`)
- **5 KPI Cards:** `Total Net Revenue` (`$845.17K`), `Total Gross Profit` (`$429.08K`), `Total Transactions` (`4,859`), `Avg Discount % (All Orders)` (`4.47%` — tooltip: `Avg Discount % (Discounted Only)` = `22.74%`), `Gross Margin %` (`50.77%`).
- **Monthly Sales Trend (Line and clustered column chart):** X-axis = `Date Hierarchy` (`calendar_quarter` -> `month_name` -> `order_date`), Column Y-axis = `Total Net Revenue`, Line Y-axis = `Total Gross Profit`.
- **Category-wise Sales (Clustered bar chart):** Y-axis = `Product Hierarchy` (`category` -> `product_name`), X-axis = `Total Net Revenue`, Tooltips = `Total Gross Profit`, `Gross Margin %`.

### Page 2: Discount Analysis (`screenshots/powerbi/02_discount_analysis.png`)
- **Discount vs. Profit (Scatter chart):** Values = `DimProduct[product_name]`, X-axis = `Effective Discount Depth %`, Y-axis = `Gross Margin %`, Size = `Total Net Revenue`, Legend = `DimProduct[category]`.
- **Sales by Discount Category (Line and clustered column chart):** X-axis = `FactSales[Discount Category]`, Column Y-axis = `Total Net Revenue` & `Total Gross Profit`, Line Y-axis = `Gross Margin %`.
- **Discounted vs. Non-Discounted Sales (Clustered column chart):** X-axis = `FactSales[discount_flag]` (or calculated label `"Discounted"` / `"Non-Discounted"`), Y-axis = `Total Net Revenue` & `Total Gross Profit`.
- **Product-wise Performance (Matrix):** Rows = `Product Hierarchy`, Values = `Total Net Revenue`, `Total Gross Profit`, `Gross Margin %`, `Effective Discount Depth %` (with Red/Green background formatting on `Gross Margin %`).
- **Most Profitable Discount Range (Card):** Shows top discount range (`0% (No Discount)` for highest total profit `$394.46K` and `52.84%` margin; `16% - 25%` for best discounted net revenue `$30,795.73` and profit `$11,663.65`).

### Page 3: Promotion Performance (`screenshots/powerbi/03_promotion_performance.png`)
- **Promotion-wise Sales (Clustered bar chart):** Y-axis = `PromotionUpliftSummary[promo_name]`, X-axis = `SUM(PromotionUpliftSummary[promo_tx_net_revenue])`.
- **Regional Performance (Clustered column chart):** X-axis = `DimRegion[region_name]`, Y-axis = `Total Net Revenue` & `Total Gross Profit`, Legend = `FactSales[channel]`.
- **Before, During and After Promotion Comparison (Clustered column chart):** X-axis = `PromotionUpliftSummary[promo_name]`, Y-axis = `pre_avg_daily_net`, `during_avg_daily_net`, `post_avg_daily_net`.
- **Promotion Uplift Analysis (Clustered column chart):** X-axis = `PromotionUpliftSummary[promo_name]`, Y-axis = `uplift_vs_pre_pct` (Raw) vs. `uplift_outlier_excluded_pct` (Outlier-Excluded).

---

## Step 5: Save & Capture Screenshots
1. Verify unfiltered KPI cards match Oracle/SQL outputs (`$845,167.17` Net Revenue, `$429,083.17` Gross Profit, `4,859` Orders, `50.77%` Margin).
2. Save as `powerbi/Discount_Promotion_Impact_Analysis.pbix`.
3. Capture full-window PNG screenshots of each page (`01_executive_overview.png`, `02_discount_analysis.png`, `03_promotion_performance.png`) and save them in `screenshots/powerbi/`.
