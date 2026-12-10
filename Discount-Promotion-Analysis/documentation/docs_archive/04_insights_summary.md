# Executive Insights Summary: Discount & Promotion Impact Analysis (FY 2025)

## 1. Campaign Performance Scorecard

| Campaign | Discount | Days | Pre-14d Avg/Day | Promo Avg/Day | Post-14d Avg/Day | Raw Uplift % | Outlier-Excluded Uplift % | Profit Uplift % | Post Hangover % |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **PROMO-01: New Year Clearance** | 15% | 10 | $1,823.17 | $2,470.58 | $1,925.54 | **+35.51%** | **+35.51%** | +33.42% | +5.62% |
| **PROMO-02: Spring Tech Fest** | 10% | 10 | $2,028.02 | $2,316.71 | $1,575.68 | **+14.23%** | **+14.23%** | +3.20% | **-22.30%** |
| **PROMO-03: Mid-Season Flash Sale** | 25% | 5 | $1,857.67 | $3,400.91 | $1,790.18 | **+83.07%** | **+83.07%** | +30.64% | -3.63% |
| **PROMO-04: Summer Home Refresh** | 20% | 10 | $2,011.60 | $3,137.43 | $1,936.96 | **+55.97%** | **+55.97%** | +39.49% | -3.71% |
| **PROMO-05: Festive Mega Sale** | 30% | 10 | $2,104.45 | $5,369.96 | $2,388.00 | **+155.17%** | **+69.50%** | +43.24% | +13.47% |
| **PROMO-06: Black Friday Blitz** | 35% | 4 | $2,394.43 | $4,463.20 | $2,299.44 | **+86.40%** | **+74.00%** | +72.05% | -3.97% |

---

## 2. Key Analytical Findings

1. **Outlier Filtering Prevents 2x Overstatement on Mega Events**:
   - During `PROMO-05` (Festive Mega Sale), a single `$21,597.03` reseller bulk spike on `2025-10-25` pushed Raw Uplift to `+155.17%`. Removing IQR-flagged outlier days reveals the true organic campaign lift was **`+69.50%`** (even while absorbing the `2025-10-22` zero-sales gateway outage day).
2. **20%–25% Is the Margin-Efficient "Sweet Spot"**:
   - `PROMO-03` (25% Storewide) delivered **`+83.07%`** revenue uplift and **`+130.78%`** unit uplift with **`+30.64%`** gross profit uplift and minimal post-promo hangover (`-3.63%`).
   - By contrast, `PROMO-06` (35% Electronics) pushed Electronics promo margin down to **`20.30%`** (`$637.23` profit on `$3,139.23` promo-tagged net revenue), confirming diminishing marginal returns above 25%–30% on lower-margin Electronics SKUs.
3. **Overlapping Promotions Cannibalize Light Category Promos**:
   - When `PROMO-03` (25% Storewide) overlapped `PROMO-02` (10% Electronics) on `2025-03-12` to `2025-03-14`, customers migrated to the deeper discount and `PROMO-02` suffered a **`-22.30%`** post-promo hangover dip (`$1,575.68/day` vs `$2,028.02/day` pre-promo).
4. **Full-Year Baseline Discipline**:
   - Across FY 2025, total net revenue reached **`$845,167.17`** (`$98,678.50` promo-tagged vs `$746,488.67` non-promo) with **`$35,450.34`** in discount cost and **`$429,083.17`** gross profit (**`50.77%`** blended margin).

---

## 3. Actionable Business Recommendations
- **Cap Electronics Discounts at 20%–25%**: Use bundled accessories or tiered thresholds instead of flat 35% markdowns to protect Electronics gross margin.
- **Enforce a Promo Calendar Cooling Window**: Eliminate overlapping storewide and category campaigns (minimum 7-day buffer) to prevent cannibalization and `-22%` post-promo troughs.
- **Report Outlier-Excluded Uplift in Executive Reviews**: Require both Raw and IQR-winsorized Uplift % on Power BI scorecards so bulk B2B/reseller orders do not distort marketing ROI.
