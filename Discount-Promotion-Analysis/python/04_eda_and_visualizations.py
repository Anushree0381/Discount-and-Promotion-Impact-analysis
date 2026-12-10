"""
Comprehensive Exploratory Data Analysis, Chart Generation, and Genuine Terminal Output Capture
for Discount and Promotion Impact Analysis.

Reads untouched raw data and cleaned Star Schema CSVs, computes all exact statistics dynamically
using Pandas, NumPy, Matplotlib, and Seaborn, saves high-resolution PNG charts and verbatim
execution output snapshots in screenshots/python/, and exports eda_metrics.json for reporting.
"""

from __future__ import annotations

import io
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "mpl_cache"))

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROC_DIR = BASE_DIR / "data" / "processed"
EDA_DIR = PROC_DIR / "eda_summaries"
PY_SHOTS = BASE_DIR / "screenshots" / "python"
SQL_SHOTS = BASE_DIR / "screenshots" / "sql"

EDA_DIR.mkdir(parents=True, exist_ok=True)
PY_SHOTS.mkdir(parents=True, exist_ok=True)
SQL_SHOTS.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams["figure.dpi"] = 140
plt.rcParams["savefig.dpi"] = 220


def render_text_screenshot(title: str, body_text: str, out_path: Path) -> None:
    """Render verbatim captured execution output to a crisp, readable dark-terminal PNG."""
    lines = [f"=== {title} ===", ""] + body_text.rstrip().splitlines()
    try:
        font = ImageFont.truetype("consola.ttf", 16)
        title_font = ImageFont.truetype("consolab.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
        title_font = font

    pad_x, pad_y = 28, 24
    line_h = 24
    max_chars = max((len(line) for line in lines), default=80)
    width = max(1100, min(1750, max_chars * 10 + pad_x * 2))
    height = max(420, len(lines) * line_h + pad_y * 2 + 12)

    img = Image.new("RGB", (width, height), color=(15, 23, 42))
    draw = ImageDraw.Draw(img)

    y = pad_y
    for idx, line in enumerate(lines):
        fnt = title_font if idx == 0 else font
        color = (56, 189, 248) if idx == 0 else (226, 232, 240)
        if "PASS" in line or "PASSED" in line:
            color = (74, 222, 128)
        elif "FAIL" in line or "PENDING" in line:
            color = (251, 191, 36)
        draw.text((pad_x, y), line, font=fnt, fill=color)
        y += line_h

    img.save(out_path, format="PNG")


def assign_discount_band(pct: float) -> str:
    if pct == 0:
        return "0% (No Discount)"
    if pct <= 15:
        return "1% - 15% (Light)"
    if pct <= 25:
        return "16% - 25% (Moderate)"
    return "26%+ (Deep Discount)"


def main() -> None:
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 140)
    pd.set_option("display.float_format", lambda x: f"{x:,.2f}")

    # ------------------------------------------------------------------
    # PART A: RAW DATASET INSPECTION & CLEANING AUDIT (Captured Verbatim)
    # ------------------------------------------------------------------
    buf_clean = io.StringIO()
    with redirect_stdout(buf_clean):
        raw_sales = pd.read_csv(RAW_DIR / "retail_sales_raw.csv")
        raw_promos = pd.read_csv(RAW_DIR / "promotions_raw.csv")
        raw_products = pd.read_csv(RAW_DIR / "products_raw.csv")

        print(f"Working Directory : {BASE_DIR}")
        print(f"Raw Sales Shape   : {raw_sales.shape[0]:,} rows x {raw_sales.shape[1]} columns")
        print(f"Raw Promos Shape  : {raw_promos.shape[0]:,} rows x {raw_promos.shape[1]} columns")
        print(f"Raw Products Shape: {raw_products.shape[0]:,} rows x {raw_products.shape[1]} columns\n")
        print("--- Raw Sales Columns & Dtypes ---")
        for col, dt in raw_sales.dtypes.items():
            print(f"  {col:<18s} : {str(dt)}")
        print("\n--- First 6 Rows of Raw Dataset ---")
        print(raw_sales.head(6).to_string(index=False))

    # Run cleaning script and capture its verbatim stdout
    clean_proc = subprocess.run(
        [sys.executable, str(BASE_DIR / "python" / "02_clean_and_analyze.py")],
        capture_output=True, text=True, check=True
    )
    clean_text = buf_clean.getvalue() + "\n--- Executed python/02_clean_and_analyze.py Output ---\n" + clean_proc.stdout
    render_text_screenshot(
        "PYTHON EXECUTION: RAW DATASET PREVIEW & CLEANING PIPELINE",
        clean_text,
        PY_SHOTS / "01_terminal_dataset_preview_and_cleaning.png",
    )

    # ------------------------------------------------------------------
    # PART B: MISSING VALUES, DUPLICATES & DESCRIPTIVE STATISTICS
    # ------------------------------------------------------------------
    fact = pd.read_csv(PROC_DIR / "fact_sales_clean.csv", parse_dates=["order_date"])
    dim_date = pd.read_csv(PROC_DIR / "dim_date.csv", parse_dates=["order_date"])
    dim_prod = pd.read_csv(PROC_DIR / "dim_product.csv")
    dim_promo = pd.read_csv(PROC_DIR / "dim_promotion.csv")
    daily = pd.read_csv(PROC_DIR / "daily_promo_vs_baseline.csv", parse_dates=["order_date"])
    uplift = pd.read_csv(PROC_DIR / "promotion_uplift_summary.csv")
    quarantined = pd.read_csv(PROC_DIR / "quarantined_rows.csv")
    with (PROC_DIR / "data_quality_metrics.json").open("r", encoding="utf-8") as f:
        dq_metrics = json.load(f)

    buf_stats = io.StringIO()
    with redirect_stdout(buf_stats):
        print("--- Missing Values Audit (Raw Sales CSV) ---")
        na_raw = raw_sales.isna().sum()
        print(na_raw[na_raw > 0].to_string() if (na_raw > 0).any() else "No missing values")
        print(f"\nExact duplicate rows in raw_sales_raw.csv : {int(raw_sales.duplicated().sum())}")
        print(f"Quarantined invalid rows saved            : {len(quarantined)}")
        print(quarantined[["transaction_id", "order_date", "quantity", "unit_price", "discount_pct", "quarantine_reason"]].to_string(index=False))

        print("\n--- Missing Values Audit (Cleaned Fact Sales) ---")
        print(f"Total missing cells in fact_sales_clean.csv: {int(fact.isna().sum().sum())}")
        print(f"Unique transaction_id count                : {fact['transaction_id'].nunique():,} / {len(fact):,} rows")

        print("\n--- Descriptive Statistics (Cleaned Numerical Metrics) ---")
        num_cols = ["quantity", "unit_price", "discount_pct", "gross_amount", "discount_amount", "net_amount", "gross_profit"]
        print(fact[num_cols].describe().T[["count", "mean", "std", "min", "50%", "max"]].to_string())

    render_text_screenshot(
        "PYTHON EXECUTION: MISSING VALUES, DUPLICATES & DESCRIPTIVE STATISTICS",
        buf_stats.getvalue(),
        PY_SHOTS / "02_terminal_missing_duplicates_stats.png",
    )

    # ------------------------------------------------------------------
    # PART C: COMPREHENSIVE EDA CALCULATIONS & RECONCILIATION CAPTURE
    # ------------------------------------------------------------------
    fact["discount_band"] = fact["discount_pct"].apply(assign_discount_band)
    band_order = ["0% (No Discount)", "1% - 15% (Light)", "16% - 25% (Moderate)", "26%+ (Deep Discount)"]
    fact["discount_band"] = pd.Categorical(fact["discount_band"], categories=band_order, ordered=True)
    fact["discount_status"] = np.where(fact["discount_flag"] == 1, "Discounted", "Non-Discounted")
    fact["month_num"] = fact["order_date"].dt.month
    fact["month_name"] = fact["order_date"].dt.strftime("%b")
    fact["gross_margin_pct"] = np.where(fact["net_amount"] > 0, fact["gross_profit"] / fact["net_amount"] * 100, np.nan)

    # Core KPIs
    total_orders = int(fact["transaction_id"].nunique())
    total_units = int(fact["quantity"].sum())
    total_gross = float(fact["gross_amount"].sum())
    total_disc_cost = float(fact["discount_amount"].sum())
    total_net = float(fact["net_amount"].sum())
    total_profit = float(fact["gross_profit"].sum())
    blended_margin_pct = (total_profit / total_net) * 100.0
    avg_disc_all = float(fact["discount_pct"].mean())
    avg_disc_promo = float(fact.loc[fact["discount_flag"] == 1, "discount_pct"].mean())
    effective_disc_depth = (total_disc_cost / total_gross) * 100.0

    # Discounted vs Non-Discounted
    disc_vs_non = (
        fact.groupby("discount_status")
        .agg(
            orders=("transaction_id", "count"),
            units=("quantity", "sum"),
            gross_revenue=("gross_amount", "sum"),
            discount_cost=("discount_amount", "sum"),
            net_sales=("net_amount", "sum"),
            avg_order_sales=("net_amount", "mean"),
            gross_profit=("gross_profit", "sum"),
        )
        .reset_index()
    )
    disc_vs_non["margin_pct"] = (disc_vs_non["gross_profit"] / disc_vs_non["net_sales"]) * 100.0
    disc_vs_non["sales_share_pct"] = (disc_vs_non["net_sales"] / total_net) * 100.0
    disc_vs_non.to_csv(EDA_DIR / "discounted_vs_non_discounted.csv", index=False)

    # Discount Band Performance
    band_perf = (
        fact.groupby("discount_band", observed=False)
        .agg(
            orders=("transaction_id", "count"),
            units=("quantity", "sum"),
            net_sales=("net_amount", "sum"),
            discount_cost=("discount_amount", "sum"),
            gross_profit=("gross_profit", "sum"),
            avg_profit_per_order=("gross_profit", "mean"),
        )
        .reset_index()
    )
    band_perf["margin_pct"] = (band_perf["gross_profit"] / band_perf["net_sales"]) * 100.0
    band_perf["sales_share_pct"] = (band_perf["net_sales"] / total_net) * 100.0
    band_perf.to_csv(EDA_DIR / "discount_band_performance.csv", index=False)

    # Category Performance (Overall & Promo Split)
    cat_perf = (
        fact.groupby("category")
        .agg(
            orders=("transaction_id", "count"),
            units=("quantity", "sum"),
            net_sales=("net_amount", "sum"),
            discount_cost=("discount_amount", "sum"),
            gross_profit=("gross_profit", "sum"),
            avg_discount_pct=("discount_pct", "mean"),
        )
        .reset_index()
        .sort_values("net_sales", ascending=False)
    )
    cat_perf["margin_pct"] = (cat_perf["gross_profit"] / cat_perf["net_sales"]) * 100.0
    cat_perf.to_csv(EDA_DIR / "category_performance.csv", index=False)

    # Product-wise Performance (12 SKUs)
    prod_perf = (
        fact.merge(dim_prod[["product_id", "product_name"]], on="product_id", how="left")
        .groupby(["product_id", "product_name", "category"])
        .agg(
            orders=("transaction_id", "count"),
            units=("quantity", "sum"),
            net_sales=("net_amount", "sum"),
            discount_cost=("discount_amount", "sum"),
            gross_profit=("gross_profit", "sum"),
            promo_sales=("net_amount", lambda s: s[fact.loc[s.index, "discount_flag"] == 1].sum()),
            non_promo_sales=("net_amount", lambda s: s[fact.loc[s.index, "discount_flag"] == 0].sum()),
        )
        .reset_index()
        .sort_values("net_sales", ascending=False)
    )
    prod_perf["margin_pct"] = (prod_perf["gross_profit"] / prod_perf["net_sales"]) * 100.0
    prod_perf.to_csv(EDA_DIR / "product_performance.csv", index=False)

    # Monthly Trends
    monthly = (
        fact.groupby(["month_num", "month_name"])
        .agg(
            orders=("transaction_id", "count"),
            units=("quantity", "sum"),
            net_sales=("net_amount", "sum"),
            gross_profit=("gross_profit", "sum"),
            promo_sales=("net_amount", lambda s: s[fact.loc[s.index, "discount_flag"] == 1].sum()),
            non_promo_sales=("net_amount", lambda s: s[fact.loc[s.index, "discount_flag"] == 0].sum()),
            avg_discount_pct=("discount_pct", "mean"),
        )
        .reset_index()
        .sort_values("month_num")
    )
    monthly["margin_pct"] = (monthly["gross_profit"] / monthly["net_sales"]) * 100.0
    monthly.to_csv(EDA_DIR / "monthly_trends.csv", index=False)

    # Regional & Channel Performance
    reg_perf = (
        fact.groupby("region")
        .agg(
            orders=("transaction_id", "count"),
            units=("quantity", "sum"),
            net_sales=("net_amount", "sum"),
            gross_profit=("gross_profit", "sum"),
            promo_sales=("net_amount", lambda s: s[fact.loc[s.index, "discount_flag"] == 1].sum()),
            avg_discount_pct=("discount_pct", "mean"),
        )
        .reset_index()
        .sort_values("net_sales", ascending=False)
    )
    reg_perf["margin_pct"] = (reg_perf["gross_profit"] / reg_perf["net_sales"]) * 100.0
    reg_perf["promo_share_pct"] = (reg_perf["promo_sales"] / reg_perf["net_sales"]) * 100.0
    reg_perf.to_csv(EDA_DIR / "regional_performance.csv", index=False)

    chan_perf = (
        fact.groupby("channel")
        .agg(
            orders=("transaction_id", "count"),
            net_sales=("net_amount", "sum"),
            gross_profit=("gross_profit", "sum"),
            promo_sales=("net_amount", lambda s: s[fact.loc[s.index, "discount_flag"] == 1].sum()),
        )
        .reset_index()
    )
    chan_perf["margin_pct"] = (chan_perf["gross_profit"] / chan_perf["net_sales"]) * 100.0
    chan_perf.to_csv(EDA_DIR / "channel_performance.csv", index=False)

    # Correlation: Discount % vs Margin % and Gross Profit (rank-Pearson avoids scipy dependency)
    pearson_margin = float(fact["discount_pct"].corr(fact["gross_margin_pct"], method="pearson"))
    spearman_margin = float(fact["discount_pct"].rank().corr(fact["gross_margin_pct"].rank(), method="pearson"))
    pearson_profit = float(fact["discount_pct"].corr(fact["gross_profit"], method="pearson"))

    # Capture EDA & reconciliation stdout
    verify_proc = subprocess.run(
        [sys.executable, str(BASE_DIR / "python" / "03_verify_reconciliation.py")],
        capture_output=True, text=True, check=True
    )

    buf_eda = io.StringIO()
    with redirect_stdout(buf_eda):
        print(f"Total Orders: {total_orders:,} | Units: {total_units:,} | Net Sales: ${total_net:,.2f}")
        print(f"Total Profit: ${total_profit:,.2f} | Margin: {blended_margin_pct:.2f}% | Discount Cost: ${total_disc_cost:,.2f}")
        print(f"Avg Discount (All Orders): {avg_disc_all:.2f}% | Avg Discount (Promo Only): {avg_disc_promo:.2f}% | Effective Depth: {effective_disc_depth:.2f}%")
        print(f"Correlation (Discount % vs Gross Margin %): Pearson r = {pearson_margin:.4f}, Spearman rho = {spearman_margin:.4f}")
        print("\n--- Discounted vs Non-Discounted ---")
        print(disc_vs_non.to_string(index=False))
        print("\n--- Performance by Discount Band ---")
        print(band_perf.to_string(index=False))
        print("\n--- Campaign Uplift Scorecard ---")
        print(uplift[["promo_id", "promo_name", "planned_discount_pct", "pre_avg_daily_net", "during_avg_daily_net", "post_avg_daily_net", "uplift_vs_pre_pct", "uplift_outlier_excluded_pct", "profit_uplift_vs_pre_pct"]].to_string(index=False))
        print("\n--- Reconciliation Output (python/03_verify_reconciliation.py) ---")
        print(verify_proc.stdout.strip())

    render_text_screenshot(
        "PYTHON EXECUTION: EDA RESULTS, UPLIFT SCORECARD & RECONCILIATION",
        buf_eda.getvalue(),
        PY_SHOTS / "03_terminal_eda_and_reconciliation.png",
    )

    # Save genuine SQLite SQL pre-validation snapshot in screenshots/sql/
    conn = sqlite3.connect(":memory:")
    fact.to_sql("fact_sales", conn, index=False)
    dim_date.to_sql("dim_date", conn, index=False)
    dim_prod.to_sql("dim_product", conn, index=False)
    dim_promo.to_sql("dim_promotion", conn, index=False)

    buf_sql = io.StringIO()
    with redirect_stdout(buf_sql):
        print("NOTE: Live Oracle Database was unavailable in this environment (Oracle execution PENDING).")
        print("Below is genuine SQLite SQL pre-validation executed directly on the Star Schema CSVs.\n")
        q1 = pd.read_sql_query("""
            SELECT category,
                   COUNT(*) AS tx_count,
                   ROUND(SUM(CASE WHEN discount_flag=1 THEN net_amount ELSE 0 END), 2) AS promo_net,
                   ROUND(SUM(CASE WHEN discount_flag=0 THEN net_amount ELSE 0 END), 2) AS non_promo_net,
                   ROUND(SUM(gross_profit), 2) AS gross_profit,
                   ROUND(SUM(gross_profit)*100.0 / NULLIF(SUM(net_amount),0), 2) AS margin_pct
            FROM fact_sales GROUP BY category ORDER BY promo_net DESC
        """, conn)
        print("-- Query 1: Category Conditional Aggregation --")
        print(q1.to_string(index=False))

        q2 = pd.read_sql_query("""
            SELECT d.order_date, d.day_name, d.is_promo_calendar_day, d.primary_calendar_promo_id,
                   COUNT(f.transaction_id) AS tx_count
            FROM dim_date d LEFT JOIN fact_sales f ON d.date_key = f.date_key
            GROUP BY d.order_date, d.day_name, d.is_promo_calendar_day, d.primary_calendar_promo_id
            HAVING COUNT(f.transaction_id) = 0 ORDER BY d.order_date
        """, conn)
        print("\n-- Query 2: Zero-Sales Days (365-Day Calendar Spine LEFT JOIN) --")
        print(q2.to_string(index=False))
    conn.close()

    render_text_screenshot(
        "SQL PRE-VALIDATION (SQLITE EXECUTED; ORACLE LIVE EXECUTION PENDING)",
        buf_sql.getvalue(),
        SQL_SHOTS / "01_sqlite_sql_precheck_output.png",
    )

    # ------------------------------------------------------------------
    # PART D: GENERATE PUBLICATION-QUALITY MATPLOTLIB / SEABORN CHARTS
    # ------------------------------------------------------------------
    # Chart 4: Daily Net Revenue Timeline (Promo Days, Zero-Sales Days, Outliers)
    fig, ax = plt.subplots(figsize=(13, 5))
    promo_d = daily[daily["is_promo_calendar_day"] == 1]
    out_d = daily[daily["is_outlier_day"] == 1]
    zero_d = daily[daily["is_zero_sales_day"] == 1]
    ax.plot(daily["order_date"], daily["net_revenue"], color="#94a3b8", linewidth=1.2, alpha=0.75, label="Daily Net Revenue")
    ax.scatter(promo_d["order_date"], promo_d["net_revenue"], color="#2563eb", s=34, zorder=3, label="Promo Calendar Day")
    ax.scatter(out_d["order_date"], out_d["net_revenue"], color="#dc2626", s=85, marker="^", zorder=4, label="IQR Outlier Day")
    ax.scatter(zero_d["order_date"], zero_d["net_revenue"], color="#0f172a", s=70, marker="X", zorder=5, label="Zero-Sales Outage Day")
    for _, r in out_d.nlargest(2, "net_revenue").iterrows():
        ax.annotate(f"{r['order_date'].strftime('%Y-%m-%d')}\n(${r['net_revenue']:,.0f})",
                    xy=(r["order_date"], r["net_revenue"]), xytext=(10, -10), textcoords="offset points",
                    fontsize=8.5, fontweight="bold", color="#991b1b")
    ax.set_title("FY 2025 Daily Net Revenue: Promotional Windows, Zero-Sales Days & IQR Outliers", fontweight="bold")
    ax.set_ylabel("Net Revenue ($)")
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax.legend(loc="upper left")
    plt.tight_layout()
    plt.savefig(PY_SHOTS / "04_chart_daily_revenue_timeline.png", bbox_inches="tight")
    plt.close(fig)

    # Chart 5: Raw Uplift % vs Outlier-Excluded Uplift % vs Gross Profit Uplift %
    fig, ax = plt.subplots(figsize=(12, 5.2))
    melted_up = uplift.melt(
        id_vars=["promo_name"],
        value_vars=["uplift_vs_pre_pct", "uplift_outlier_excluded_pct", "profit_uplift_vs_pre_pct"],
        var_name="Metric", value_name="Uplift (%)"
    )
    melted_up["Metric"] = melted_up["Metric"].map({
        "uplift_vs_pre_pct": "Raw Revenue Uplift %",
        "uplift_outlier_excluded_pct": "Outlier-Excluded Uplift %",
        "profit_uplift_vs_pre_pct": "Gross Profit Uplift %"
    })
    sns.barplot(data=melted_up, x="promo_name", y="Uplift (%)", hue="Metric",
                palette=["#2563eb", "#0ea5e9", "#16a34a"], ax=ax)
    for container in ax.containers:
        ax.bar_label(container, fmt="%.1f%%", padding=2, fontsize=7.5)
    ax.set_title("Campaign Uplift Comparison: Raw vs. Outlier-Excluded Revenue & Gross Profit Uplift", fontweight="bold")
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=18)
    plt.tight_layout()
    plt.savefig(PY_SHOTS / "05_chart_campaign_uplift_comparison.png", bbox_inches="tight")
    plt.close(fig)

    # Chart 6: Before / During / After Avg Daily Net Revenue per Campaign
    fig, ax = plt.subplots(figsize=(12, 5.2))
    melted_bda = uplift.melt(
        id_vars=["promo_name"],
        value_vars=["pre_avg_daily_net", "during_avg_daily_net", "post_avg_daily_net"],
        var_name="Window", value_name="Avg Daily Net ($)"
    )
    melted_bda["Window"] = melted_bda["Window"].map({
        "pre_avg_daily_net": "Before (Pre-14d Clean)",
        "during_avg_daily_net": "During (Promo Window)",
        "post_avg_daily_net": "After (Post-14d Clean)"
    })
    sns.barplot(data=melted_bda, x="promo_name", y="Avg Daily Net ($)", hue="Window",
                palette=["#64748b", "#ea580c", "#0f766e"], ax=ax)
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax.set_title("Before, During & After Promotion: Average Daily Net Revenue ($)", fontweight="bold")
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=18)
    plt.tight_layout()
    plt.savefig(PY_SHOTS / "06_chart_before_during_after_promo.png", bbox_inches="tight")
    plt.close(fig)

    # Chart 7: Monthly Sales & Profit Trend
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].plot(monthly["month_name"], monthly["net_sales"], marker="o", linewidth=2.2, color="#2563eb", label="Net Sales")
    axes[0].plot(monthly["month_name"], monthly["gross_profit"], marker="s", linewidth=2.2, color="#16a34a", label="Gross Profit")
    axes[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    axes[0].set_title("Monthly Net Sales vs. Gross Profit (FY 2025)", fontweight="bold")
    axes[0].set_ylabel("Amount ($)")
    axes[0].legend()

    axes[1].bar(monthly["month_name"], monthly["non_promo_sales"], color="#94a3b8", label="Non-Promo Sales")
    axes[1].bar(monthly["month_name"], monthly["promo_sales"], bottom=monthly["non_promo_sales"], color="#ea580c", label="Promo Sales")
    axes[1].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    axes[1].set_title("Monthly Revenue Mix: Promo vs. Non-Promo", fontweight="bold")
    axes[1].legend()
    plt.tight_layout()
    plt.savefig(PY_SHOTS / "07_chart_monthly_sales_and_profit.png", bbox_inches="tight")
    plt.close(fig)

    # Chart 8: Discount Band Performance & Discounted vs Non-Discounted
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))
    x = np.arange(len(band_perf))
    w = 0.38
    axes[0].bar(x - w/2, band_perf["net_sales"], w, color="#2563eb", label="Net Sales ($)")
    axes[0].bar(x + w/2, band_perf["gross_profit"], w, color="#16a34a", label="Gross Profit ($)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(band_perf["discount_band"].astype(str), rotation=15)
    axes[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    axes[0].set_title("Net Sales & Gross Profit by Discount Band", fontweight="bold")
    axes[0].legend()

    ax2 = axes[1]
    bars_m = ax2.bar(band_perf["discount_band"].astype(str), band_perf["margin_pct"],
                     color=["#16a34a", "#0ea5e9", "#f59e0b", "#dc2626"])
    ax2.bar_label(bars_m, fmt="%.2f%%", padding=3, fontweight="bold")
    ax2.set_ylim(0, max(band_perf["margin_pct"]) * 1.18)
    ax2.tick_params(axis="x", rotation=15)
    ax2.set_title("Gross Margin (%) Compression Across Discount Bands", fontweight="bold")
    ax2.set_ylabel("Gross Margin (%)")
    plt.tight_layout()
    plt.savefig(PY_SHOTS / "08_chart_discount_band_margin.png", bbox_inches="tight")
    plt.close(fig)

    # Chart 9: Category & Product-Wise Sales & Profit
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))
    cat_m = cat_perf.melt(id_vars="category", value_vars=["net_sales", "gross_profit"],
                          var_name="Metric", value_name="Amount ($)")
    cat_m["Metric"] = cat_m["Metric"].map({"net_sales": "Net Sales", "gross_profit": "Gross Profit"})
    sns.barplot(data=cat_m, x="category", y="Amount ($)", hue="Metric",
                palette=["#2563eb", "#16a34a"], ax=axes[0])
    axes[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    axes[0].set_title("Category-Wise Net Sales & Gross Profit", fontweight="bold")
    axes[0].set_xlabel("")
    axes[0].tick_params(axis="x", rotation=12)

    prod_top = prod_perf.sort_values("net_sales", ascending=True)
    axes[1].barh(prod_top["product_name"], prod_top["net_sales"], color="#2563eb", alpha=0.85, label="Net Sales")
    axes[1].barh(prod_top["product_name"], prod_top["gross_profit"], color="#16a34a", alpha=0.9, label="Gross Profit")
    axes[1].xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    axes[1].set_title("Product-Wise Net Sales vs. Gross Profit (All 12 SKUs)", fontweight="bold")
    axes[1].legend()
    plt.tight_layout()
    plt.savefig(PY_SHOTS / "09_chart_category_and_product_perf.png", bbox_inches="tight")
    plt.close(fig)

    # Chart 10: Regional & Channel Promotional Performance
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    reg_m = reg_perf.melt(id_vars="region", value_vars=["net_sales", "gross_profit"],
                          var_name="Metric", value_name="Amount ($)")
    reg_m["Metric"] = reg_m["Metric"].map({"net_sales": "Net Sales", "gross_profit": "Gross Profit"})
    sns.barplot(data=reg_m, x="region", y="Amount ($)", hue="Metric",
                palette=["#2563eb", "#16a34a"], ax=axes[0])
    axes[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    axes[0].set_title("Regional Net Sales & Gross Profit", fontweight="bold")
    axes[0].set_xlabel("Region")

    chan_m = chan_perf.melt(id_vars="channel", value_vars=["net_sales", "gross_profit"],
                            var_name="Metric", value_name="Amount ($)")
    chan_m["Metric"] = chan_m["Metric"].map({"net_sales": "Net Sales", "gross_profit": "Gross Profit"})
    sns.barplot(data=chan_m, x="channel", y="Amount ($)", hue="Metric",
                palette=["#0ea5e9", "#16a34a"], ax=axes[1])
    axes[1].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    axes[1].set_title("Channel Net Sales & Gross Profit (Online vs. In-Store)", fontweight="bold")
    axes[1].set_xlabel("Channel")
    plt.tight_layout()
    plt.savefig(PY_SHOTS / "10_chart_regional_channel_perf.png", bbox_inches="tight")
    plt.close(fig)

    # Chart 11: Discount % vs Gross Margin % Relationship
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    sns.boxplot(data=fact, x="discount_pct", y="gross_margin_pct", color="#93c5fd", ax=axes[0])
    axes[0].set_title(f"Gross Margin (%) Distribution by Discount %\n(Pearson r = {pearson_margin:.3f})", fontweight="bold")
    axes[0].set_xlabel("Discount (%)")
    axes[0].set_ylabel("Transaction Gross Margin (%)")

    # Scatter of Campaigns: Discount % vs Outlier-Excluded Uplift % & Profit Uplift %
    axes[1].scatter(uplift["planned_discount_pct"], uplift["uplift_outlier_excluded_pct"],
                    s=uplift["promo_tx_net_revenue"] / 120, color="#2563eb", alpha=0.75, label="Outlier-Excluded Rev Uplift %")
    axes[1].scatter(uplift["planned_discount_pct"], uplift["profit_uplift_vs_pre_pct"],
                    s=uplift["promo_tx_net_revenue"] / 120, color="#16a34a", marker="D", alpha=0.85, label="Gross Profit Uplift %")
    for _, r in uplift.iterrows():
        axes[1].annotate(r["promo_id"], (r["planned_discount_pct"], r["uplift_outlier_excluded_pct"]),
                         xytext=(4, 4), textcoords="offset points", fontsize=8.5)
    axes[1].set_title("Campaign Discount % vs. Organic Revenue & Profit Uplift %", fontweight="bold")
    axes[1].set_xlabel("Planned Discount (%)")
    axes[1].set_ylabel("Uplift vs Pre-14d Baseline (%)")
    axes[1].legend()
    plt.tight_layout()
    plt.savefig(PY_SHOTS / "11_chart_discount_vs_profit_scatter.png", bbox_inches="tight")
    plt.close(fig)

    # Export complete verified metrics JSON for Testing & Report Generation
    eda_metrics = {
        "kpis": {
            "total_orders": total_orders,
            "total_units": total_units,
            "total_gross_revenue": round(total_gross, 2),
            "total_discount_cost": round(total_disc_cost, 2),
            "total_net_sales": round(total_net, 2),
            "total_gross_profit": round(total_profit, 2),
            "blended_margin_pct": round(blended_margin_pct, 2),
            "avg_discount_pct_all": round(avg_disc_all, 2),
            "avg_discount_pct_discounted_only": round(avg_disc_promo, 2),
            "effective_discount_depth_pct": round(effective_disc_depth, 2),
            "pearson_r_discount_vs_margin": round(pearson_margin, 4),
            "spearman_rho_discount_vs_margin": round(spearman_margin, 4),
            "pearson_r_discount_vs_profit": round(pearson_profit, 4),
        },
        "data_quality": dq_metrics,
        "discounted_vs_non_discounted": disc_vs_non.round(2).to_dict(orient="records"),
        "discount_bands": band_perf.assign(discount_band=band_perf["discount_band"].astype(str)).round(2).to_dict(orient="records"),
        "categories": cat_perf.round(2).to_dict(orient="records"),
        "products": prod_perf.round(2).to_dict(orient="records"),
        "monthly": monthly.round(2).to_dict(orient="records"),
        "regions": reg_perf.round(2).to_dict(orient="records"),
        "channels": chan_perf.round(2).to_dict(orient="records"),
        "campaigns": uplift.round(2).to_dict(orient="records"),
    }
    with (PROC_DIR / "eda_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(eda_metrics, f, indent=2)

    print("EDA, charts, and genuine execution screenshots generated successfully!")


if __name__ == "__main__":
    main()
