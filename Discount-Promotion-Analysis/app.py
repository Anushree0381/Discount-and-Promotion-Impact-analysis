"""
Discount and Promotion Impact Analysis — Interactive Analytics Dashboard
Built with Streamlit & Plotly on top of the audited FY 2025 Star Schema dataset.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# ---------------------------------------------------------------------------
# PAGE CONFIGURATION & THEME
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Discount & Promotion Impact Analysis",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
PROC_DIR = BASE_DIR / "data" / "processed"
DOC_DIR = BASE_DIR / "documentation"

NAVY = "#1B2A4A"
BLUE = "#1D4ED8"
TEAL = "#0D9488"
AMBER = "#F59E0B"
RED = "#EF4444"
SLATE = "#64748B"

BAND_ORDER = [
    "0% (No Discount)",
    "1% - 15% (Light)",
    "16% - 25% (Moderate)",
    "26%+ (Deep Discount)",
]


def assign_discount_band(discount_pct: float) -> str:
    if discount_pct == 0:
        return "0% (No Discount)"
    if discount_pct <= 15:
        return "1% - 15% (Light)"
    if discount_pct <= 25:
        return "16% - 25% (Moderate)"
    return "26%+ (Deep Discount)"


@st.cache_data
def load_all_data() -> dict:
    fact = pd.read_csv(PROC_DIR / "fact_sales_clean.csv")
    dim_date = pd.read_csv(PROC_DIR / "dim_date.csv")
    dim_product = pd.read_csv(PROC_DIR / "dim_product.csv")
    dim_promo = pd.read_csv(PROC_DIR / "dim_promotion.csv")
    dim_region = pd.read_csv(PROC_DIR / "dim_region.csv")
    daily = pd.read_csv(PROC_DIR / "daily_promo_vs_baseline.csv")
    uplift = pd.read_csv(PROC_DIR / "promotion_uplift_summary.csv")
    quarantined = pd.read_csv(PROC_DIR / "quarantined_rows.csv")

    with (PROC_DIR / "data_quality_metrics.json").open("r", encoding="utf-8") as f:
        dq = json.load(f)
    with (PROC_DIR / "eda_metrics.json").open("r", encoding="utf-8") as f:
        eda = json.load(f)

    testing_md = ""
    testing_path = DOC_DIR / "TESTING_RESULTS.md"
    if testing_path.exists():
        testing_md = testing_path.read_text(encoding="utf-8")

    # Enrich fact table with calendar and product attributes
    fact["order_date_dt"] = pd.to_datetime(fact["order_date"])
    fact["discount_band"] = fact["discount_pct"].apply(assign_discount_band)
    fact["margin_pct"] = (fact["gross_profit"] / fact["net_amount"] * 100).round(2)

    fact = fact.merge(
        dim_date[["date_key", "month_num", "month_name", "quarter"]],
        on="date_key",
        how="left",
    ).merge(
        dim_product[["product_id", "product_name"]],
        on="product_id",
        how="left",
    ).merge(
        dim_promo[["promo_id", "promo_name", "campaign_type"]],
        on="promo_id",
        how="left",
    )

    outlier_dates = {item["order_date"] for item in dq.get("outlier_days", [])}
    fact["is_outlier_day"] = fact["order_date"].isin(outlier_dates).astype(int)
    daily["order_date_dt"] = pd.to_datetime(daily["order_date"])

    return {
        "fact": fact,
        "dim_date": dim_date,
        "dim_product": dim_product,
        "dim_promo": dim_promo,
        "dim_region": dim_region,
        "daily": daily,
        "uplift": uplift,
        "quarantined": quarantined,
        "dq": dq,
        "eda": eda,
        "testing_md": testing_md,
    }


def inject_custom_css() -> None:
    st.markdown(
        f"""
        <style>
        .main-header {{
            background: linear-gradient(135deg, {NAVY} 0%, #1E40AF 100%);
            padding: 1.35rem 1.75rem;
            border-radius: 12px;
            color: #FFFFFF;
            margin-bottom: 1.1rem;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.12);
        }}
        .main-header h1 {{
            margin: 0;
            font-size: 1.75rem;
            font-weight: 700;
            color: #FFFFFF;
        }}
        .main-header p {{
            margin: 0.35rem 0 0 0;
            font-size: 0.95rem;
            color: #E2E8F0;
        }}
        .kpi-card {{
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 4px solid {BLUE};
            border-radius: 10px;
            padding: 0.9rem 1.1rem;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        }}
        .kpi-label {{
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
            margin-bottom: 0.25rem;
        }}
        .kpi-value {{
            font-size: 1.55rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.2;
        }}
        .kpi-sub {{
            font-size: 0.78rem;
            color: #475569;
            margin-top: 0.2rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, sub: str, accent: str = BLUE) -> None:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left-color: {accent};">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    inject_custom_css()
    data = load_all_data()
    fact = data["fact"]
    daily = data["daily"]
    uplift = data["uplift"]
    dq = data["dq"]
    eda = data["eda"]

    st.markdown(
        """
        <div class="main-header">
            <h1>📊 Discount and Promotion Impact Analysis</h1>
            <p>End-to-End FY 2025 Retail Analytics Dashboard &bull; Star Schema &bull; Overlap Resolution, 365-Day Spine &amp; IQR Outlier Governance</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # -----------------------------------------------------------------------
    # SIDEBAR FILTERS
    # -----------------------------------------------------------------------
    st.sidebar.header("🎛️ Dashboard Filters")

    min_date = fact["order_date_dt"].min().date()
    max_date = fact["order_date_dt"].max().date()
    date_range = st.sidebar.date_input(
        "Order Date Range (FY 2025)",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_dt, end_dt = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    else:
        start_dt, end_dt = pd.to_datetime(min_date), pd.to_datetime(max_date)

    categories = sorted(fact["category"].unique().tolist())
    sel_categories = st.sidebar.multiselect("Product Category", categories, default=categories)

    regions = sorted(fact["region"].unique().tolist())
    sel_regions = st.sidebar.multiselect("Region", regions, default=regions)

    channels = sorted(fact["channel"].unique().tolist())
    sel_channels = st.sidebar.multiselect("Sales Channel", channels, default=channels)

    sel_bands = st.sidebar.multiselect("Discount Band", BAND_ORDER, default=BAND_ORDER)

    exclude_outliers = st.sidebar.toggle(
        "Exclude IQR Outlier Days (9 flagged days)",
        value=False,
        help="Removes B2B/reseller spike days such as 2025-04-08 ($46.8K) and 2025-10-25 ($21.6K).",
    )

    filtered = fact[
        (fact["order_date_dt"] >= start_dt)
        & (fact["order_date_dt"] <= end_dt)
        & (fact["category"].isin(sel_categories))
        & (fact["region"].isin(sel_regions))
        & (fact["channel"].isin(sel_channels))
        & (fact["discount_band"].isin(sel_bands))
    ].copy()

    if exclude_outliers:
        filtered = filtered[filtered["is_outlier_day"] == 0]

    st.sidebar.markdown("---")
    st.sidebar.caption(
        f"**Active Slice:** {len(filtered):,} / {len(fact):,} orders  \n"
        f"**Raw Audited Rows:** {dq['data_quality']['raw_row_count']:,}  \n"
        f"**Calendar Spine:** {dq['calendar_days_total']} days"
    )

    if filtered.empty:
        st.warning("No transactions match the selected filters. Adjust sidebar selections to view analytics.")
        return

    # -----------------------------------------------------------------------
    # KPI SUMMARY ROW
    # -----------------------------------------------------------------------
    total_net = float(filtered["net_amount"].sum())
    total_gross = float(filtered["gross_amount"].sum())
    total_disc = float(filtered["discount_amount"].sum())
    total_profit = float(filtered["gross_profit"].sum())
    total_orders = int(len(filtered))
    total_units = int(filtered["quantity"].sum())
    blended_margin = (total_profit / total_net * 100) if total_net else 0.0
    avg_disc_all = float(filtered["discount_pct"].mean())
    disc_only_df = filtered[filtered["discount_flag"] == 1]
    avg_disc_only = float(disc_only_df["discount_pct"].mean()) if not disc_only_df.empty else 0.0
    eff_depth = (total_disc / total_gross * 100) if total_gross else 0.0

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Total Net Revenue", f"${total_net:,.2f}", f"Gross: ${total_gross:,.2f} | Disc Cost: ${total_disc:,.2f}", BLUE)
    with k2:
        render_kpi_card("Total Gross Profit", f"${total_profit:,.2f}", f"Blended Margin: {blended_margin:.2f}%", TEAL)
    with k3:
        render_kpi_card("Cleaned Orders", f"{total_orders:,}", f"Total Units Sold: {total_units:,}", NAVY)
    with k4:
        render_kpi_card("Avg Discount (All)", f"{avg_disc_all:.2f}%", f"Discounted Orders Only: {avg_disc_only:.2f}%", AMBER)
    with k5:
        render_kpi_card("Effective Disc Depth", f"{eff_depth:.2f}%", f"Discounted Share: {len(disc_only_df)}/{total_orders} orders", RED)

    st.markdown("<br/>", unsafe_allow_html=True)

    # -----------------------------------------------------------------------
    # MAIN TABS
    # -----------------------------------------------------------------------
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Executive Overview",
        "🏷️ Discount & Margin Analysis",
        "🚀 Promotion Uplift & Timeline",
        "🛡️ Data Quality & Edge Cases",
        "🔍 Data Explorer & Validation",
    ])

    # =======================================================================
    # TAB 1: EXECUTIVE OVERVIEW
    # =======================================================================
    with tab1:
        c1, c2 = st.columns([1.35, 1])
        with c1:
            monthly = (
                filtered.groupby(["month_num", "month_name"], as_index=False)
                .agg(
                    net_sales=("net_amount", "sum"),
                    gross_profit=("gross_profit", "sum"),
                    orders=("transaction_id", "count"),
                )
                .sort_values("month_num")
            )
            fig_m = make_subplots(specs=[[{"secondary_y": True}]])
            fig_m.add_trace(
                go.Bar(
                    x=monthly["month_name"],
                    y=monthly["net_sales"],
                    name="Net Sales ($)",
                    marker_color=BLUE,
                    opacity=0.88,
                ),
                secondary_y=False,
            )
            fig_m.add_trace(
                go.Scatter(
                    x=monthly["month_name"],
                    y=monthly["gross_profit"],
                    name="Gross Profit ($)",
                    mode="lines+markers",
                    line=dict(color=TEAL, width=3),
                    marker=dict(size=7),
                ),
                secondary_y=False,
            )
            fig_m.update_layout(
                title="Monthly Net Revenue & Gross Profit Trend",
                height=390,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                margin=dict(l=20, r=20, t=55, b=20),
                hovermode="x unified",
            )
            fig_m.update_yaxes(title_text="Amount ($ USD)", secondary_y=False)
            st.plotly_chart(fig_m, width="stretch")

        with c2:
            cat_df = (
                filtered.groupby("category", as_index=False)
                .agg(
                    net_sales=("net_amount", "sum"),
                    gross_profit=("gross_profit", "sum"),
                    orders=("transaction_id", "count"),
                )
                .sort_values("net_sales", ascending=True)
            )
            cat_df["margin_pct"] = (cat_df["gross_profit"] / cat_df["net_sales"] * 100).round(2)
            fig_cat = go.Figure()
            fig_cat.add_trace(
                go.Bar(y=cat_df["category"], x=cat_df["net_sales"], name="Net Sales", orientation="h", marker_color=BLUE)
            )
            fig_cat.add_trace(
                go.Bar(y=cat_df["category"], x=cat_df["gross_profit"], name="Gross Profit", orientation="h", marker_color=TEAL)
            )
            fig_cat.update_layout(
                title="Category-Wise Net Sales vs. Gross Profit",
                barmode="group",
                height=390,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                margin=dict(l=20, r=20, t=55, b=20),
                xaxis_title="Amount ($ USD)",
            )
            st.plotly_chart(fig_cat, width="stretch")

        c3, c4 = st.columns(2)
        with c3:
            reg_df = (
                filtered.groupby(["region", "channel"], as_index=False)
                .agg(net_sales=("net_amount", "sum"), gross_profit=("gross_profit", "sum"))
            )
            fig_reg = px.bar(
                reg_df,
                x="region",
                y="net_sales",
                color="channel",
                barmode="group",
                color_discrete_map={"Online": BLUE, "In-Store": TEAL},
                title="Regional Revenue Breakdown by Channel",
                labels={"net_sales": "Net Sales ($)", "region": "Region", "channel": "Channel"},
            )
            fig_reg.update_layout(height=360, margin=dict(l=20, r=20, t=50, b=20))
            st.plotly_chart(fig_reg, width="stretch")

        with c4:
            promo_mix = filtered.copy()
            promo_mix["Order Type"] = promo_mix["discount_flag"].map({1: "Discounted / Promo", 0: "Full-Price Baseline"})
            mix_monthly = (
                promo_mix.groupby(["month_num", "month_name", "Order Type"], as_index=False)["net_amount"]
                .sum()
                .sort_values("month_num")
            )
            fig_mix = px.bar(
                mix_monthly,
                x="month_name",
                y="net_amount",
                color="Order Type",
                barmode="stack",
                color_discrete_map={"Discounted / Promo": AMBER, "Full-Price Baseline": NAVY},
                title="Monthly Revenue Mix: Promo vs. Full-Price Baseline",
                labels={"net_amount": "Net Sales ($)", "month_name": "Month"},
            )
            fig_mix.update_layout(height=360, margin=dict(l=20, r=20, t=50, b=20))
            st.plotly_chart(fig_mix, width="stretch")

    # =======================================================================
    # TAB 2: DISCOUNT & MARGIN ANALYSIS
    # =======================================================================
    with tab2:
        d1, d2 = st.columns([1.15, 1])
        with d1:
            band_df = (
                filtered.groupby("discount_band", as_index=False)
                .agg(
                    orders=("transaction_id", "count"),
                    net_sales=("net_amount", "sum"),
                    discount_cost=("discount_amount", "sum"),
                    gross_profit=("gross_profit", "sum"),
                )
            )
            band_df["discount_band"] = pd.Categorical(band_df["discount_band"], categories=BAND_ORDER, ordered=True)
            band_df = band_df.sort_values("discount_band")
            band_df["margin_pct"] = (band_df["gross_profit"] / band_df["net_sales"] * 100).round(2)

            fig_band = make_subplots(specs=[[{"secondary_y": True}]])
            fig_band.add_trace(
                go.Bar(x=band_df["discount_band"], y=band_df["net_sales"], name="Net Sales ($)", marker_color=BLUE),
                secondary_y=False,
            )
            fig_band.add_trace(
                go.Bar(x=band_df["discount_band"], y=band_df["gross_profit"], name="Gross Profit ($)", marker_color=TEAL),
                secondary_y=False,
            )
            fig_band.add_trace(
                go.Scatter(
                    x=band_df["discount_band"],
                    y=band_df["margin_pct"],
                    name="Gross Margin (%)",
                    mode="lines+markers+text",
                    text=[f"{v:.1f}%" for v in band_df["margin_pct"]],
                    textposition="top center",
                    line=dict(color=RED, width=3),
                ),
                secondary_y=True,
            )
            fig_band.update_layout(
                title="Discount Band Sales & Gross Margin Compression",
                barmode="group",
                height=410,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                margin=dict(l=20, r=20, t=55, b=20),
            )
            fig_band.update_yaxes(title_text="Amount ($ USD)", secondary_y=False)
            fig_band.update_yaxes(title_text="Gross Margin (%)", range=[0, 65], secondary_y=True)
            st.plotly_chart(fig_band, width="stretch")

        with d2:
            disc_comp = filtered.copy()
            disc_comp["Status"] = disc_comp["discount_flag"].map({1: "Discounted", 0: "Non-Discounted"})
            comp_df = (
                disc_comp.groupby("Status", as_index=False)
                .agg(
                    Orders=("transaction_id", "count"),
                    Units=("quantity", "sum"),
                    Net_Sales=("net_amount", "sum"),
                    Gross_Profit=("gross_profit", "sum"),
                    Avg_Order=("net_amount", "mean"),
                )
            )
            comp_df["Margin_%"] = (comp_df["Gross_Profit"] / comp_df["Net_Sales"] * 100).round(2)

            fig_comp = px.bar(
                comp_df,
                x="Status",
                y=["Avg_Order", "Margin_%"],
                barmode="group",
                title="Basket Size Lift vs. Margin Trade-Off",
                color_discrete_map={"Avg_Order": BLUE, "Margin_%": AMBER},
                text_auto=".2f",
            )
            fig_comp.update_layout(height=410, margin=dict(l=20, r=20, t=55, b=20))
            st.plotly_chart(fig_comp, width="stretch")

        st.subheader("SKU-Level Profitability & Discount Depth Matrix")
        sku_df = (
            filtered.groupby(["product_id", "product_name", "category"], as_index=False)
            .agg(
                orders=("transaction_id", "count"),
                units=("quantity", "sum"),
                gross_sales=("gross_amount", "sum"),
                discount_cost=("discount_amount", "sum"),
                net_sales=("net_amount", "sum"),
                gross_profit=("gross_profit", "sum"),
            )
            .sort_values("net_sales", ascending=False)
        )
        sku_df["margin_pct"] = (sku_df["gross_profit"] / sku_df["net_sales"] * 100).round(2)
        sku_df["eff_discount_pct"] = (sku_df["discount_cost"] / sku_df["gross_sales"] * 100).round(2)

        s1, s2 = st.columns([1.05, 1])
        with s1:
            fig_scatter = px.scatter(
                sku_df,
                x="eff_discount_pct",
                y="margin_pct",
                size="net_sales",
                color="category",
                hover_name="product_name",
                title=f"SKU Effective Discount % vs. Gross Margin % (Global Pearson r = {eda['kpis']['pearson_r_discount_vs_margin']:.4f})",
                labels={"eff_discount_pct": "Effective Discount Depth (%)", "margin_pct": "Gross Margin (%)"},
            )
            fig_scatter.update_layout(height=360, margin=dict(l=20, r=20, t=50, b=20))
            st.plotly_chart(fig_scatter, width="stretch")
        with s2:
            st.dataframe(
                sku_df.rename(
                    columns={
                        "product_id": "SKU",
                        "product_name": "Product",
                        "category": "Category",
                        "orders": "Orders",
                        "units": "Units",
                        "net_sales": "Net Sales ($)",
                        "gross_profit": "Gross Profit ($)",
                        "margin_pct": "Margin %",
                        "eff_discount_pct": "Disc Depth %",
                    }
                )[["SKU", "Product", "Category", "Orders", "Net Sales ($)", "Gross Profit ($)", "Margin %", "Disc Depth %"]],
                width="stretch",
                hide_index=True,
                height=355,
            )

    # =======================================================================
    # TAB 3: PROMOTION UPLIFT & TIMELINE
    # =======================================================================
    with tab3:
        st.info(
            "Campaign uplift metrics below come from the audited 365-day `DIM_DATE` calendar spine "
            "with deterministic overlap precedence (`PROMO-03` > `PROMO-02` on Mar 12–14) and IQR outlier flagging."
        )

        u1, u2 = st.columns(2)
        with u1:
            uplift_melt = uplift.melt(
                id_vars=["promo_id", "promo_name"],
                value_vars=["uplift_vs_pre_pct", "uplift_outlier_excluded_pct", "profit_uplift_vs_pre_pct"],
                var_name="Metric",
                value_name="Uplift %",
            )
            uplift_melt["Metric"] = uplift_melt["Metric"].map(
                {
                    "uplift_vs_pre_pct": "Raw Revenue Uplift %",
                    "uplift_outlier_excluded_pct": "Outlier-Excluded Uplift %",
                    "profit_uplift_vs_pre_pct": "Gross Profit Uplift %",
                }
            )
            fig_up = px.bar(
                uplift_melt,
                x="promo_name",
                y="Uplift %",
                color="Metric",
                barmode="group",
                color_discrete_map={
                    "Raw Revenue Uplift %": BLUE,
                    "Outlier-Excluded Uplift %": TEAL,
                    "Gross Profit Uplift %": AMBER,
                },
                title="Campaign Revenue vs. Outlier-Excluded vs. Profit Uplift (%)",
            )
            fig_up.update_layout(height=400, xaxis_title="", margin=dict(l=20, r=20, t=55, b=20))
            st.plotly_chart(fig_up, width="stretch")

        with u2:
            bda_melt = uplift.melt(
                id_vars=["promo_id", "promo_name"],
                value_vars=["pre_avg_daily_net", "during_avg_daily_net", "post_avg_daily_net"],
                var_name="Window",
                value_name="Avg Daily Net ($)",
            )
            bda_melt["Window"] = bda_melt["Window"].map(
                {
                    "pre_avg_daily_net": "Before (Pre-14d)",
                    "during_avg_daily_net": "During Promo",
                    "post_avg_daily_net": "After (Post-14d)",
                }
            )
            fig_bda = px.bar(
                bda_melt,
                x="promo_name",
                y="Avg Daily Net ($)",
                color="Window",
                barmode="group",
                color_discrete_map={
                    "Before (Pre-14d)": SLATE,
                    "During Promo": BLUE,
                    "After (Post-14d)": RED,
                },
                title="Before / During / After Promotion Avg Daily Net Revenue",
            )
            fig_bda.update_layout(height=400, xaxis_title="", margin=dict(l=20, r=20, t=55, b=20))
            st.plotly_chart(fig_bda, width="stretch")

        # Daily Timeline
        daily_view = daily[(daily["order_date_dt"] >= start_dt) & (daily["order_date_dt"] <= end_dt)].copy()
        if exclude_outliers:
            daily_plot = daily_view[daily_view["is_outlier_day"] == 0]
        else:
            daily_plot = daily_view

        fig_line = go.Figure()
        fig_line.add_trace(
            go.Scatter(
                x=daily_plot["order_date_dt"],
                y=daily_plot["net_revenue"],
                mode="lines",
                name="Daily Net Revenue ($)",
                line=dict(color=BLUE, width=1.8),
            )
        )
        promo_pts = daily_plot[daily_plot["is_promo_calendar_day"] == 1]
        fig_line.add_trace(
            go.Scatter(
                x=promo_pts["order_date_dt"],
                y=promo_pts["net_revenue"],
                mode="markers",
                name="Promo Calendar Days",
                marker=dict(color=AMBER, size=7),
            )
        )
        zero_pts = daily_plot[daily_plot["is_zero_sales_day"] == 1]
        if not zero_pts.empty:
            fig_line.add_trace(
                go.Scatter(
                    x=zero_pts["order_date_dt"],
                    y=zero_pts["net_revenue"],
                    mode="markers",
                    name="Zero-Sales Outage Days",
                    marker=dict(color=RED, size=10, symbol="x"),
                )
            )
        if not exclude_outliers:
            out_pts = daily_plot[daily_plot["is_outlier_day"] == 1]
            if not out_pts.empty:
                fig_line.add_trace(
                    go.Scatter(
                        x=out_pts["order_date_dt"],
                        y=out_pts["net_revenue"],
                        mode="markers",
                        name="IQR Outlier Days",
                        marker=dict(color="#7C3AED", size=10, symbol="diamond"),
                    )
                )

        fig_line.update_layout(
            title="FY 2025 Daily Net Revenue Timeline (Promo Windows, Zero-Sales Outages & IQR Outliers)",
            height=380,
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
            margin=dict(l=20, r=20, t=55, b=20),
            yaxis_title="Net Revenue ($ USD)",
        )
        st.plotly_chart(fig_line, width="stretch")

        st.subheader("Full Campaign Uplift Scorecard")
        st.dataframe(uplift, width="stretch", hide_index=True)

    # =======================================================================
    # TAB 4: DATA QUALITY & EDGE CASES
    # =======================================================================
    with tab4:
        dqq = dq["data_quality"]
        q1, q2, q3, q4 = st.columns(4)
        with q1:
            render_kpi_card("Raw Audited Rows", f"{dqq['raw_row_count']:,}", "Loaded from retail_sales_raw.csv", NAVY)
        with q2:
            render_kpi_card("Duplicates Removed", f"{dqq['exact_duplicate_rows_removed']}", "Exact duplicate transaction lines", AMBER)
        with q3:
            quar_total = dqq["quarantined_negative_qty_or_price"] + dqq["quarantined_invalid_discount_pct"]
            render_kpi_card("Quarantined Rows", f"{quar_total}", "6 invalid qty/price + 2 invalid disc%", RED)
        with q4:
            render_kpi_card("Clean Fact Rows", f"{dqq['clean_row_count']:,}", "0 nulls, 0 dup TX, 4 overlaps resolved", TEAL)

        st.markdown("<br/>", unsafe_allow_html=True)
        e1, e2 = st.columns(2)
        with e1:
            st.subheader("1. Zero-Sales Outage Days Retained (365-Day Spine)")
            zero_df = daily[daily["is_zero_sales_day"] == 1][
                ["order_date", "day_name", "is_promo_calendar_day", "primary_calendar_promo_id", "tx_count", "net_revenue"]
            ]
            st.dataframe(zero_df, width="stretch", hide_index=True)

            st.subheader("2. Overlapping Promo Resolution (Mar 12–14)")
            overlap_df = fact[fact["is_overlap_promo_day"] == 1][
                ["transaction_id", "order_date", "category", "promo_id", "discount_pct", "net_amount"]
            ]
            st.caption("Deterministic precedence (`highest discount_pct -> category scope -> promo_id`) assigns `PROMO-03` (25%) over `PROMO-02` (10%) without double-counting.")
            st.dataframe(overlap_df.head(15), width="stretch", hide_index=True)

        with e2:
            st.subheader("3. Stratum-Level IQR Outlier Days Flagged")
            st.dataframe(pd.DataFrame(dq["outlier_days"]), width="stretch", hide_index=True)

            st.subheader("4. Quarantined Invalid Rows")
            st.dataframe(data["quarantined"], width="stretch", hide_index=True)

    # =======================================================================
    # TAB 5: DATA EXPLORER & VALIDATION
    # =======================================================================
    with tab5:
        st.subheader("Interactive Transaction Explorer")
        search_txt = st.text_input("Search by Transaction ID, Product Name, or Promo ID", "")
        explore_df = filtered[
            [
                "transaction_id",
                "order_date",
                "product_id",
                "product_name",
                "category",
                "region",
                "channel",
                "promo_id",
                "quantity",
                "unit_price",
                "discount_pct",
                "net_amount",
                "gross_profit",
                "margin_pct",
            ]
        ].copy()
        if search_txt.strip():
            mask = (
                explore_df["transaction_id"].str.contains(search_txt, case=False, na=False)
                | explore_df["product_name"].str.contains(search_txt, case=False, na=False)
                | explore_df["promo_id"].str.contains(search_txt, case=False, na=False)
            )
            explore_df = explore_df[mask]

        st.dataframe(explore_df.head(500), width="stretch", hide_index=True)
        csv_bytes = explore_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label=f"⬇️ Download Filtered Transactions CSV ({len(explore_df):,} rows)",
            data=csv_bytes,
            file_name="filtered_discount_promotion_sales.csv",
            mime="text/csv",
        )

        if data["testing_md"]:
            st.markdown("---")
            st.subheader("Automated Pipeline & SQL Reconciliation Test Log")
            st.markdown(data["testing_md"])


if __name__ == "__main__":
    main()
