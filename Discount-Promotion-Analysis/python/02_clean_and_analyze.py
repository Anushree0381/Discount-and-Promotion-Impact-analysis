"""
Python Cleaning, Star-Schema Preparation, and Before/After Promotion Uplift Pipeline
for Project 5: Discount and Promotion Impact Analysis.

Uses Python standard library + numpy so it runs in minimal environments without extra
third-party dependencies, while producing Power BI-ready Star Schema CSVs and audited
reconciliation metrics.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROC_DIR = BASE_DIR / "data" / "processed"

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y")


def parse_flexible_date(raw_val: str) -> date:
    text = raw_val.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date format: {raw_val!r}")


def normalize_channel(raw_val: str) -> str:
    cleaned = raw_val.strip().lower().replace("_", " ").replace("-", " ")
    if "online" in cleaned:
        return "Online"
    if "store" in cleaned:
        return "In-Store"
    return raw_val.strip().title()


def load_promotions() -> dict[str, dict]:
    promos: dict[str, dict] = {}
    with (RAW_DIR / "promotions_raw.csv").open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            promos[row["promo_id"]] = {
                "promo_id": row["promo_id"],
                "promo_name": row["promo_name"],
                "start_date": date.fromisoformat(row["start_date"]),
                "end_date": date.fromisoformat(row["end_date"]),
                "planned_discount_pct": float(row["planned_discount_pct"]),
                "target_category": row["target_category"],
                "campaign_type": row["campaign_type"],
            }
    return promos


def load_products() -> dict[str, dict]:
    products: dict[str, dict] = {}
    with (RAW_DIR / "products_raw.csv").open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            products[row["product_id"]] = {
                "product_id": row["product_id"],
                "product_name": row["product_name"],
                "category": row["category"],
                "unit_price": float(row["unit_price"]),
                "unit_cost": float(row["unit_cost"]),
            }
    return products


def promo_precedence_key(promo_id: str, promos: dict[str, dict]) -> tuple:
    """Deterministic tie-breaker: higher discount wins, then category-specific over ALL, then ID."""
    p = promos[promo_id]
    is_storewide = 1 if p["target_category"] == "ALL" else 0
    return (-p["planned_discount_pct"], is_storewide, promo_id)


def clean_and_build() -> dict:
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    promos = load_promotions()
    products = load_products()

    metrics = {
        "raw_row_count": 0,
        "exact_duplicate_rows_removed": 0,
        "quarantined_negative_qty_or_price": 0,
        "quarantined_invalid_discount_pct": 0,
        "missing_discount_pct_imputed": 0,
        "date_formats_standardized": 0,
        "region_channel_casing_fixed": 0,
        "overlapping_tx_lines_resolved": 0,
        "clean_row_count": 0,
    }

    seen_exact_rows: set[tuple] = set()
    quarantined_rows: list[dict] = []
    staged_by_tx: dict[str, list[dict]] = defaultdict(list)

    with (RAW_DIR / "retail_sales_raw.csv").open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            metrics["raw_row_count"] += 1
            row_sig = tuple(row.values())
            if row_sig in seen_exact_rows:
                metrics["exact_duplicate_rows_removed"] += 1
                continue
            seen_exact_rows.add(row_sig)

            # Standardize date
            raw_date = row["order_date"].strip()
            parsed_date = parse_flexible_date(raw_date)
            if raw_date != parsed_date.isoformat():
                metrics["date_formats_standardized"] += 1

            # Standardize region & channel
            norm_region = row["region"].strip().title()
            norm_channel = normalize_channel(row["channel"])
            if norm_region != row["region"] or norm_channel != row["channel"]:
                metrics["region_channel_casing_fixed"] += 1

            qty = int(row["quantity"])
            unit_price = float(row["unit_price"])
            unit_cost = float(row["unit_cost"])
            discount_flag = int(row["discount_flag"])
            promo_id = row["promo_id"].strip() or "NONE"

            # Quarantine invalid quantities / prices
            if qty <= 0 or unit_price <= 0:
                metrics["quarantined_negative_qty_or_price"] += 1
                quarantined_rows.append({
                    **row,
                    "quarantine_reason": "NON_POSITIVE_QTY_OR_PRICE",
                })
                continue

            # Validate / impute discount_pct
            raw_disc = row["discount_pct"].strip()
            if raw_disc == "":
                if discount_flag == 1 and promo_id in promos:
                    disc_pct = promos[promo_id]["planned_discount_pct"]
                    metrics["missing_discount_pct_imputed"] += 1
                else:
                    disc_pct = 0.0
            else:
                disc_pct = float(raw_disc)

            if disc_pct < 0.0 or disc_pct > 100.0:
                metrics["quarantined_invalid_discount_pct"] += 1
                quarantined_rows.append({
                    **row,
                    "quarantine_reason": "INVALID_DISCOUNT_PCT_RANGE",
                })
                continue

            gross_amt = round(qty * unit_price, 2)
            disc_amt = round(gross_amt * (disc_pct / 100.0), 2)
            net_amt = round(gross_amt - disc_amt, 2)
            cogs_amt = round(qty * unit_cost, 2)
            gross_profit = round(net_amt - cogs_amt, 2)

            staged_by_tx[row["transaction_id"]].append({
                "transaction_id": row["transaction_id"],
                "order_date": parsed_date,
                "date_key": int(parsed_date.strftime("%Y%m%d")),
                "product_id": row["product_id"],
                "category": products[row["product_id"]]["category"],
                "region": norm_region,
                "channel": norm_channel,
                "quantity": qty,
                "unit_price": unit_price,
                "unit_cost": unit_cost,
                "discount_flag": discount_flag,
                "promo_id": promo_id,
                "discount_pct": disc_pct,
                "gross_amount": gross_amt,
                "discount_amount": disc_amt,
                "net_amount": net_amt,
                "cogs_amount": cogs_amt,
                "gross_profit": gross_profit,
            })

    # Determine calendar overlap dates (dates covered by >= 2 active promotions)
    date_active_promos: dict[date, list[str]] = defaultdict(list)
    cur = date(2025, 1, 1)
    while cur <= date(2025, 12, 31):
        for p_id, p in promos.items():
            if p["start_date"] <= cur <= p["end_date"]:
                date_active_promos[cur].append(p_id)
        cur += timedelta(days=1)

    overlap_dates = {d for d, plist in date_active_promos.items() if len(plist) > 1}

    # Resolve overlapping promotions per transaction_id using deterministic precedence
    clean_rows: list[dict] = []
    for tx_id, candidates in staged_by_tx.items():
        if len(candidates) > 1:
            metrics["overlapping_tx_lines_resolved"] += len(candidates) - 1
            chosen = min(
                candidates,
                key=lambda r: promo_precedence_key(r["promo_id"], promos)
                if r["promo_id"] in promos
                else (0, 2, "ZZZ"),
            )
        else:
            chosen = candidates[0]

        chosen["is_overlap_promo_day"] = 1 if chosen["order_date"] in overlap_dates else 0
        clean_rows.append(chosen)

    clean_rows.sort(key=lambda r: (r["order_date"], r["transaction_id"]))
    metrics["clean_row_count"] = len(clean_rows)

    # Write quarantined rows
    if quarantined_rows:
        q_fields = list(quarantined_rows[0].keys())
        with (PROC_DIR / "quarantined_rows.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=q_fields)
            writer.writeheader()
            writer.writerows(quarantined_rows)

    # Write Star Schema Dimensions
    # 1. dim_date.csv (full 365 days)
    dim_date_rows: list[dict] = []
    cur = date(2025, 1, 1)
    while cur <= date(2025, 12, 31):
        active_list = date_active_promos.get(cur, [])
        # Assign primary calendar promo if any active on that date
        primary_cal_promo = (
            min(active_list, key=lambda pid: promo_precedence_key(pid, promos))
            if active_list
            else "NONE"
        )
        dim_date_rows.append({
            "date_key": int(cur.strftime("%Y%m%d")),
            "order_date": cur.isoformat(),
            "year": cur.year,
            "quarter": f"Q{(cur.month - 1) // 3 + 1}",
            "month_num": cur.month,
            "month_name": cur.strftime("%b"),
            "week_num": int(cur.strftime("%W")) + 1,
            "day_of_week": cur.isoweekday(),
            "day_name": cur.strftime("%a"),
            "is_weekend": 1 if cur.isoweekday() >= 6 else 0,
            "is_promo_calendar_day": 1 if active_list else 0,
            "active_promo_count": len(active_list),
            "primary_calendar_promo_id": primary_cal_promo,
        })
        cur += timedelta(days=1)

    with (PROC_DIR / "dim_date.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(dim_date_rows[0].keys()))
        writer.writeheader()
        writer.writerows(dim_date_rows)

    # 2. dim_product.csv
    with (PROC_DIR / "dim_product.csv").open("w", newline="", encoding="utf-8") as f:
        fields = ["product_id", "product_name", "category", "unit_price", "unit_cost"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for prod in products.values():
            writer.writerow(prod)

    # 3. dim_region.csv
    regions = sorted({r["region"] for r in clean_rows})
    with (PROC_DIR / "dim_region.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["region_id", "region_name"])
        writer.writeheader()
        for idx, reg in enumerate(regions, start=1):
            writer.writerow({"region_id": f"REG-{idx:02d}", "region_name": reg})

    # 4. dim_promotion.csv (including NONE row for Star Schema referential integrity)
    with (PROC_DIR / "dim_promotion.csv").open("w", newline="", encoding="utf-8") as f:
        fields = [
            "promo_id", "promo_name", "start_date", "end_date",
            "planned_discount_pct", "target_category", "campaign_type", "duration_days",
        ]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerow({
            "promo_id": "NONE",
            "promo_name": "Non-Promo Baseline",
            "start_date": "2025-01-01",
            "end_date": "2025-12-31",
            "planned_discount_pct": 0.0,
            "target_category": "NONE",
            "campaign_type": "Baseline",
            "duration_days": 365,
        })
        for p in promos.values():
            dur = (p["end_date"] - p["start_date"]).days + 1
            writer.writerow({
                "promo_id": p["promo_id"],
                "promo_name": p["promo_name"],
                "start_date": p["start_date"].isoformat(),
                "end_date": p["end_date"].isoformat(),
                "planned_discount_pct": p["planned_discount_pct"],
                "target_category": p["target_category"],
                "campaign_type": p["campaign_type"],
                "duration_days": dur,
            })

    # 5. fact_sales_clean.csv
    fact_fields = [
        "transaction_id", "date_key", "order_date", "product_id", "category",
        "region", "channel", "quantity", "unit_price", "unit_cost",
        "discount_flag", "promo_id", "discount_pct", "gross_amount",
        "discount_amount", "net_amount", "cogs_amount", "gross_profit",
        "is_overlap_promo_day",
    ]
    with (PROC_DIR / "fact_sales_clean.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fact_fields)
        writer.writeheader()
        for r in clean_rows:
            out = dict(r)
            out["order_date"] = r["order_date"].isoformat()
            writer.writerow(out)

    # 6. Aggregate daily spine (handles Zero-Sales Days & flags Outlier Days)
    daily_agg: dict[date, dict] = defaultdict(lambda: {
        "tx_count": 0,
        "total_units": 0,
        "gross_revenue": 0.0,
        "discount_amount": 0.0,
        "net_revenue": 0.0,
        "gross_profit": 0.0,
        "promo_net_revenue": 0.0,
        "non_promo_net_revenue": 0.0,
    })
    for r in clean_rows:
        d = r["order_date"]
        agg = daily_agg[d]
        agg["tx_count"] += 1
        agg["total_units"] += r["quantity"]
        agg["gross_revenue"] += r["gross_amount"]
        agg["discount_amount"] += r["discount_amount"]
        agg["net_revenue"] += r["net_amount"]
        agg["gross_profit"] += r["gross_profit"]
        if r["discount_flag"] == 1:
            agg["promo_net_revenue"] += r["net_amount"]
        else:
            agg["non_promo_net_revenue"] += r["net_amount"]

    daily_records: list[dict] = []
    for drow in dim_date_rows:
        d = date.fromisoformat(drow["order_date"])
        agg = daily_agg[d]
        is_zero = 1 if agg["tx_count"] == 0 else 0
        daily_records.append({
            "date_key": drow["date_key"],
            "order_date": drow["order_date"],
            "month_name": drow["month_name"],
            "day_name": drow["day_name"],
            "is_weekend": drow["is_weekend"],
            "is_promo_calendar_day": drow["is_promo_calendar_day"],
            "active_promo_count": drow["active_promo_count"],
            "primary_calendar_promo_id": drow["primary_calendar_promo_id"],
            "is_zero_sales_day": is_zero,
            "tx_count": agg["tx_count"],
            "total_units": agg["total_units"],
            "gross_revenue": round(agg["gross_revenue"], 2),
            "discount_amount": round(agg["discount_amount"], 2),
            "net_revenue": round(agg["net_revenue"], 2),
            "gross_profit": round(agg["gross_profit"], 2),
            "promo_net_revenue": round(agg["promo_net_revenue"], 2),
            "non_promo_net_revenue": round(agg["non_promo_net_revenue"], 2),
        })

    # Outlier detection via IQR on non-zero daily net revenue within Promo vs Non-Promo strata
    for stratum_flag in (0, 1):
        vals = [
            r["net_revenue"]
            for r in daily_records
            if r["is_promo_calendar_day"] == stratum_flag and r["is_zero_sales_day"] == 0
        ]
        q1, q3 = np.percentile(vals, [25, 75])
        iqr = q3 - q1
        upper_bound = q3 + 1.5 * iqr
        for r in daily_records:
            if r["is_promo_calendar_day"] == stratum_flag:
                r["iqr_upper_threshold"] = round(float(upper_bound), 2)
                r["is_outlier_day"] = 1 if r["net_revenue"] > upper_bound else 0

    with (PROC_DIR / "daily_promo_vs_baseline.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(daily_records[0].keys()))
        writer.writeheader()
        writer.writerows(daily_records)

    # 7. Before / During / After Promotion Uplift Summary
    daily_by_date = {date.fromisoformat(r["order_date"]): r for r in daily_records}
    non_promo_all = [r for r in daily_records if r["is_promo_calendar_day"] == 0]
    non_promo_no_outlier = [r for r in non_promo_all if r["is_outlier_day"] == 0]
    fy_baseline_raw = sum(r["net_revenue"] for r in non_promo_all) / len(non_promo_all)
    fy_baseline_clean = sum(r["net_revenue"] for r in non_promo_no_outlier) / len(non_promo_no_outlier)

    uplift_rows: list[dict] = []
    for p_id, p in promos.items():
        s_date, e_date = p["start_date"], p["end_date"]
        dur_days = (e_date - s_date).days + 1

        # Calendar days in promo window (all calendar days, including zero-sales days)
        during_days = [daily_by_date[s_date + timedelta(days=i)] for i in range(dur_days)]

        # Effective promo-tagged sales on fact rows assigned to p_id (after overlap deduplication)
        tx_for_promo = [r for r in clean_rows if r["promo_id"] == p_id]
        promo_tx_net = sum(r["net_amount"] for r in tx_for_promo)
        promo_tx_gross = sum(r["gross_amount"] for r in tx_for_promo)
        promo_tx_disc = sum(r["discount_amount"] for r in tx_for_promo)
        promo_tx_profit = sum(r["gross_profit"] for r in tx_for_promo)
        promo_tx_units = sum(r["quantity"] for r in tx_for_promo)

        # Total store daily revenue during the promo window (all categories + zero-sales days)
        during_total_net = sum(r["net_revenue"] for r in during_days)
        during_total_profit = sum(r["gross_profit"] for r in during_days)
        during_total_units = sum(r["total_units"] for r in during_days)
        during_avg_daily_net = during_total_net / dur_days
        during_avg_daily_profit = during_total_profit / dur_days
        during_avg_daily_units = during_total_units / dur_days

        # Outlier-excluded during average
        during_no_outlier = [r for r in during_days if r["is_outlier_day"] == 0]
        during_avg_no_outlier = (
            sum(r["net_revenue"] for r in during_no_outlier) / len(during_no_outlier)
        )

        # Pre-Promo 14-day clean baseline (excluding days that fall in another promo)
        pre_days = [
            daily_by_date[s_date - timedelta(days=i)]
            for i in range(1, 15)
            if (s_date - timedelta(days=i)) in daily_by_date
            and daily_by_date[s_date - timedelta(days=i)]["is_promo_calendar_day"] == 0
        ]
        pre_avg_daily_net = sum(r["net_revenue"] for r in pre_days) / len(pre_days)
        pre_avg_daily_profit = sum(r["gross_profit"] for r in pre_days) / len(pre_days)
        pre_avg_daily_units = sum(r["total_units"] for r in pre_days) / len(pre_days)
        pre_no_outlier = [r for r in pre_days if r["is_outlier_day"] == 0]
        pre_avg_no_outlier = sum(r["net_revenue"] for r in pre_no_outlier) / len(pre_no_outlier)

        # Post-Promo 14-day hangover window (excluding days that fall in another promo)
        post_days = [
            daily_by_date[e_date + timedelta(days=i)]
            for i in range(1, 15)
            if (e_date + timedelta(days=i)) in daily_by_date
            and daily_by_date[e_date + timedelta(days=i)]["is_promo_calendar_day"] == 0
        ]
        post_avg_daily_net = sum(r["net_revenue"] for r in post_days) / len(post_days)

        uplift_vs_pre_pct = ((during_avg_daily_net - pre_avg_daily_net) / pre_avg_daily_net) * 100.0
        uplift_vs_fy_pct = ((during_avg_daily_net - fy_baseline_raw) / fy_baseline_raw) * 100.0
        uplift_no_outlier_pct = (
            (during_avg_no_outlier - pre_avg_no_outlier) / pre_avg_no_outlier
        ) * 100.0
        profit_uplift_vs_pre_pct = (
            (during_avg_daily_profit - pre_avg_daily_profit) / pre_avg_daily_profit
        ) * 100.0
        units_uplift_vs_pre_pct = (
            (during_avg_daily_units - pre_avg_daily_units) / pre_avg_daily_units
        ) * 100.0
        post_hangover_pct = ((post_avg_daily_net - pre_avg_daily_net) / pre_avg_daily_net) * 100.0
        incremental_revenue = round((during_avg_daily_net - pre_avg_daily_net) * dur_days, 2)

        uplift_rows.append({
            "promo_id": p_id,
            "promo_name": p["promo_name"],
            "start_date": s_date.isoformat(),
            "end_date": e_date.isoformat(),
            "duration_days": dur_days,
            "planned_discount_pct": p["planned_discount_pct"],
            "target_category": p["target_category"],
            "promo_tx_count": len(tx_for_promo),
            "promo_tx_units": promo_tx_units,
            "promo_tx_gross_revenue": round(promo_tx_gross, 2),
            "promo_tx_discount_cost": round(promo_tx_disc, 2),
            "promo_tx_net_revenue": round(promo_tx_net, 2),
            "promo_tx_gross_profit": round(promo_tx_profit, 2),
            "pre_baseline_days": len(pre_days),
            "pre_avg_daily_net": round(pre_avg_daily_net, 2),
            "during_avg_daily_net": round(during_avg_daily_net, 2),
            "post_avg_daily_net": round(post_avg_daily_net, 2),
            "fy_non_promo_avg_daily_net": round(fy_baseline_raw, 2),
            "uplift_vs_pre_pct": round(uplift_vs_pre_pct, 2),
            "uplift_vs_fy_pct": round(uplift_vs_fy_pct, 2),
            "uplift_outlier_excluded_pct": round(uplift_no_outlier_pct, 2),
            "units_uplift_vs_pre_pct": round(units_uplift_vs_pre_pct, 2),
            "profit_uplift_vs_pre_pct": round(profit_uplift_vs_pre_pct, 2),
            "post_hangover_vs_pre_pct": round(post_hangover_pct, 2),
            "incremental_revenue_vs_pre": incremental_revenue,
            "zero_sales_days_in_window": sum(r["is_zero_sales_day"] for r in during_days),
            "outlier_days_in_window": sum(r["is_outlier_day"] for r in during_days),
            "overlap_days_in_window": sum(1 for r in during_days if r["active_promo_count"] > 1),
        })

    with (PROC_DIR / "promotion_uplift_summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(uplift_rows[0].keys()))
        writer.writeheader()
        writer.writerows(uplift_rows)

    # Save audit metrics JSON
    summary_stats = {
        "data_quality": metrics,
        "calendar_days_total": len(daily_records),
        "zero_sales_days": [r["order_date"] for r in daily_records if r["is_zero_sales_day"] == 1],
        "outlier_days": [
            {
                "order_date": r["order_date"],
                "stratum": "Promo" if r["is_promo_calendar_day"] == 1 else "Non-Promo",
                "net_revenue": r["net_revenue"],
                "iqr_upper_threshold": r["iqr_upper_threshold"],
            }
            for r in daily_records
            if r["is_outlier_day"] == 1
        ],
        "overlap_calendar_days": sorted(d.isoformat() for d in overlap_dates),
        "total_clean_net_revenue": round(sum(r["net_amount"] for r in clean_rows), 2),
        "total_clean_gross_revenue": round(sum(r["gross_amount"] for r in clean_rows), 2),
        "total_clean_discount_cost": round(sum(r["discount_amount"] for r in clean_rows), 2),
        "total_clean_gross_profit": round(sum(r["gross_profit"] for r in clean_rows), 2),
        "fy_non_promo_avg_daily_net_raw": round(fy_baseline_raw, 2),
        "fy_non_promo_avg_daily_net_no_outlier": round(fy_baseline_clean, 2),
    }
    with (PROC_DIR / "data_quality_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(summary_stats, f, indent=2)

    print("Cleaning & uplift analysis complete:")
    print(json.dumps(summary_stats, indent=2))
    return summary_stats


if __name__ == "__main__":
    clean_and_build()
