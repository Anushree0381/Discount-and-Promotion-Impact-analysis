# Problem Statement & KPI Definitions

## 1. Business Problem Statement
Retail and e-commerce promotions drive short-term traffic and unit volume, but deep discounts often mask two costly traps:
1. **Margin Erosion**: Revenue increases while gross profit shrinks due to excessive discount depth.
2. **Distorted Uplift Measurement**: Naive before/after averages overstate campaign performance when overlapping promotions double-count revenue, zero-sales outage days are silently omitted from denominators, or one-off B2B bulk orders create outlier spikes.

**Objective**: Build an end-to-end, reconciled analytical pipeline across **Python**, **Oracle SQL**, and **Power BI** to measure true promotion uplift, gross profit impact, and post-promotion hangover across 6 campaigns in FY 2025 (`4,859` cleaned transactions across `365` calendar days).

---

## 2. Uplift Methodology (Documented Baseline & Edge-Case Rules)

### A. Pre-Promo & Post-Promo Windows
- **During-Promo Window**: All calendar days `[start_date, end_date]` inclusive (using the 365-day `DIM_DATE` spine so zero-sales days remain in the denominator).
- **Pre-Promo Clean Baseline**: The 14 calendar days immediately preceding `start_date` (`[start_date - 14, start_date - 1]`), **excluding any days belonging to another active promotion**.
- **Post-Promo Hangover Window**: The 14 calendar days immediately following `end_date` (`[end_date + 1, end_date + 14]`), excluding other promo days, to detect demand pull-forward dips.
- **Full-Year Non-Promo Baseline**: Average daily net revenue across all non-promo calendar days in 2025 (`$2,146.60/day` raw; `$1,971.44/day` outlier-excluded).

### B. Edge-Case Handling Rules
1. **Overlapping Promotions**: When multiple promotions cover the same transaction (`PROMO-02` and `PROMO-03` overlap on `2025-03-12` to `2025-03-14`), assign one deterministic `effective_promo_id` using precedence:
   `(1) Highest discount_pct` -> `(2) Category-specific over Storewide ("ALL")` -> `(3) Lowest promo_id`.
2. **Zero-Sales Days**: Always left-join `FACT_SALES` onto `DIM_DATE` (`365` rows) and coerce missing revenue/units to `0`, preventing upward bias in daily averages.
3. **Outlier Days**: Flag daily revenue exceeding `Q3 + 1.5 * IQR` separately within Promo and Non-Promo strata, reporting both **Raw Uplift %** and **Outlier-Excluded Uplift %**.

---

## 3. KPI Definitions

| KPI Name | Formula | Business Purpose |
| :--- | :--- | :--- |
| **Gross Revenue** | $\sum (\text{Quantity} \times \text{Unit Price})$ | Pre-discount top-line demand |
| **Discount Cost** | $\sum (\text{Gross Revenue} \times \text{Discount \%})$ | Total promotional markdown spend |
| **Net Revenue** | $\sum (\text{Gross Revenue} - \text{Discount Cost})$ | Actual realized sales |
| **Gross Profit** | $\sum (\text{Net Revenue} - \text{COGS})$ | Profit retained after product cost & markdowns |
| **Gross Margin %** | $\frac{\text{Gross Profit}}{\text{Net Revenue}} \times 100$ | Profitability health check |
| **Revenue Uplift % (vs Pre-14d)** | $\frac{\text{Avg Daily Promo Net} - \text{Avg Daily Pre-14d Net}}{\text{Avg Daily Pre-14d Net}} \times 100$ | Primary promotion lift metric |
| **Outlier-Excluded Uplift %** | Same formula after filtering `is_outlier_day = 0` | Organic campaign lift free of bulk-order spikes |
| **Profit Uplift %** | $\frac{\text{Avg Daily Promo Profit} - \text{Avg Daily Pre-14d Profit}}{\text{Avg Daily Pre-14d Profit}} \times 100$ | Measures whether discount paid off in profit |
| **Post-Promo Hangover %** | $\frac{\text{Avg Daily Post-14d Net} - \text{Avg Daily Pre-14d Net}}{\text{Avg Daily Pre-14d Net}} \times 100$ | Detects post-sale demand cannibalization |
| **Incremental Revenue** | $(\text{Avg Daily Promo Net} - \text{Avg Daily Pre-14d Net}) \times \text{Promo Days}$ | Net dollar gain attributable to campaign |
