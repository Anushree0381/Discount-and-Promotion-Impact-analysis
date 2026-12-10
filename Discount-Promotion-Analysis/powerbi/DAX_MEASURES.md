# Power BI Desktop Build Guide & DAX Measures

## 1. Data Sources to Import
Load either:
- **Option A (CSV Star Schema — fastest)**: From `data/processed/`, import:
  1. `fact_sales_clean.csv` (rename query to `FactSales`)
  2. `dim_date.csv` (`DimDate`)
  3. `dim_product.csv` (`DimProduct`)
  4. `dim_promotion.csv` (`DimPromotion`)
  5. `dim_region.csv` (`DimRegion`)
  6. `daily_promo_vs_baseline.csv` (`DailyPromoVsBaseline`)
  7. `promotion_uplift_summary.csv` (`PromotionUpliftSummary`)
- **Option B (Oracle DB)**: Connect to Oracle Database (`Get Data -> Database -> Oracle database`) and load `FACT_SALES`, `DIM_DATE`, `DIM_PRODUCT`, `DIM_PROMOTION`, `DIM_REGION`, plus views `VW_PROMO_IMPACT_DAILY` and `VW_PROMO_UPLIFT_SUMMARY`.

Import the custom theme: **View -> Themes -> Browse for themes ->** `powerbi/theme_retail_analytics.json`.

---

## 2. Star-Schema Relationships (Model View)
Create **Many-to-One (`*:1`) Single-Direction** relationships:
- `FactSales[date_key]` -> `DimDate[date_key]`
- `FactSales[product_id]` -> `DimProduct[product_id]`
- `FactSales[promo_id]` -> `DimPromotion[promo_id]`
- `FactSales[region]` -> `DimRegion[region_name]`
- `DailyPromoVsBaseline[date_key]` -> `DimDate[date_key]`

Mark `DimDate` as the **Date Table** (`Table tools -> Mark as date table -> order_date`).

---

## 3. Core DAX Measures (Create in a `_Measures` Table)

```dax
Total Gross Revenue = SUM(FactSales[gross_amount])

Total Discount Cost = SUM(FactSales[discount_amount])

Total Net Revenue = SUM(FactSales[net_amount])

Total Gross Profit = SUM(FactSales[gross_profit])

Total Units Sold = SUM(FactSales[quantity])

Gross Margin % =
DIVIDE([Total Gross Profit], [Total Net Revenue], 0)

Effective Discount Depth % =
DIVIDE([Total Discount Cost], [Total Gross Revenue], 0)

Promo Net Revenue =
CALCULATE([Total Net Revenue], FactSales[discount_flag] = 1)

Non-Promo Net Revenue =
CALCULATE([Total Net Revenue], FactSales[discount_flag] = 0)

Promo Revenue Share % =
DIVIDE([Promo Net Revenue], [Total Net Revenue], 0)

-- Calendar-spine aware Daily Averages (retains Zero-Sales Days!)
Avg Daily Net Revenue =
DIVIDE([Total Net Revenue], COUNTROWS(DimDate), 0)

Baseline Avg Daily Net (Non-Promo Days) =
CALCULATE(
    DIVIDE(SUM(DailyPromoVsBaseline[net_revenue]), COUNTROWS(DailyPromoVsBaseline), 0),
    DailyPromoVsBaseline[is_promo_calendar_day] = 0
)

Promo Avg Daily Net (Promo Days) =
CALCULATE(
    DIVIDE(SUM(DailyPromoVsBaseline[net_revenue]), COUNTROWS(DailyPromoVsBaseline), 0),
    DailyPromoVsBaseline[is_promo_calendar_day] = 1
)

Overall Promo Uplift % =
DIVIDE(
    [Promo Avg Daily Net (Promo Days)] - [Baseline Avg Daily Net (Non-Promo Days)],
    [Baseline Avg Daily Net (Non-Promo Days)],
    0
)

-- Outlier-Excluded Uplift % (Test Case 3)
Outlier-Excluded Promo Uplift % =
VAR PromoClean =
    CALCULATE(
        AVERAGE(DailyPromoVsBaseline[net_revenue]),
        DailyPromoVsBaseline[is_promo_calendar_day] = 1,
        DailyPromoVsBaseline[is_outlier_day] = 0
    )
VAR BaseClean =
    CALCULATE(
        AVERAGE(DailyPromoVsBaseline[net_revenue]),
        DailyPromoVsBaseline[is_promo_calendar_day] = 0,
        DailyPromoVsBaseline[is_outlier_day] = 0
    )
RETURN
DIVIDE(PromoClean - BaseClean, BaseClean, 0)

Selected Campaign Uplift % (vs Pre-14d) =
AVERAGE(PromotionUpliftSummary[uplift_vs_pre_pct]) / 100

Selected Campaign Clean Uplift % =
AVERAGE(PromotionUpliftSummary[uplift_outlier_excluded_pct]) / 100
```

---

## 4. Dashboard Pages, Slicers & Drill-Down Hierarchy

### Page 1: Executive Promotion Impact Overview
- **5+ KPI Cards (Top Row)**:
  1. `Total Net Revenue` (`$845.17K`)
  2. `Total Discount Cost` (`$35.45K`)
  3. `Gross Margin %` (`50.77%`)
  4. `Overall Promo Uplift %` (`Avg Promo Day vs Baseline`)
  5. `Outlier-Excluded Promo Uplift %`
- **4 Slicers (Left/Top Filter Bar)**:
  1. `DimDate[month_name]` (Dropdown / Tile)
  2. `DimProduct[category]`
  3. `DimRegion[region_name]`
  4. `FactSales[channel]` (`Online` vs `In-Store`)
- **Comparison Visuals**:
  1. **Line + Clustered Column / Highlighted Trend**: `DimDate[order_date]` on X-axis, `DailyPromoVsBaseline[net_revenue]` on Y-axis, legend/markers for `is_promo_calendar_day` & `is_outlier_day` (shows baseline vs promo spikes & zero-sales drops).
  2. **Clustered Bar Chart (Promo vs Baseline)**: `PromotionUpliftSummary[promo_name]` comparing `pre_avg_daily_net`, `during_avg_daily_net`, and `post_avg_daily_net`.
  3. **Donut / Stacked Bar**: `Promo Net Revenue` vs `Non-Promo Net Revenue` by `DimProduct[category]`.

### Page 2: Campaign Uplift & Margin Trade-off (Drill-Down Page)
- **Drill-Down Hierarchy**: Create a hierarchy `Category -> Product Name` on `DimProduct` and `Quarter -> Month -> Date` on `DimDate`.
- **Visuals**:
  1. **Scatter Plot (Discount Elasticity vs Margin)**: X-axis = `planned_discount_pct`, Y-axis = `uplift_outlier_excluded_pct`, Size = `promo_tx_net_revenue`, Legend = `promo_name`.
  2. **Clustered Column Chart**: `uplift_vs_pre_pct` vs `uplift_outlier_excluded_pct` vs `profit_uplift_vs_pre_pct` per campaign.
  3. **Matrix with Drill-Down**: Rows = `DimProduct[category]` -> `DimProduct[product_name]`; Values = `Promo Net Revenue`, `Non-Promo Net Revenue`, `Effective Discount Depth %`, `Gross Margin %`.

### Page 3: Data Quality & Edge-Case Audit
- **Slicer**: `DailyPromoVsBaseline[is_outlier_day]`, `DailyPromoVsBaseline[is_zero_sales_day]`
- **Tables & Cards**:
  1. **Zero-Sales Days Table**: Filtered to `is_zero_sales_day = 1` (4 dates: `2025-02-14`, `2025-05-01`, `2025-08-19`, `2025-10-22`).
  2. **Outlier Days Table**: Filtered to `is_outlier_day = 1` (showing `2025-04-08` Non-Promo B2B spike & `2025-10-25` Promo reseller spike + IQR threshold).
  3. **Overlap Calendar Days Table**: Filtered to `active_promo_count > 1` (`2025-03-12` to `2025-03-14`, `PROMO-02` vs `PROMO-03`).

Save the completed file as `powerbi/Discount_Promotion_Impact_Analysis.pbix`.
