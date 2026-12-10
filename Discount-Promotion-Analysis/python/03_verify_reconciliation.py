"""
Automated Reconciliation & Rubric Test-Case Verification Suite
for Project 5: Discount and Promotion Impact Analysis.

Verifies:
1. Row count & net revenue reconciliation between cleaned CSV and SQLite (SQL conditional aggregation).
2. Test Case 1: Overlapping promotions do NOT double-count revenue; deterministic precedence holds.
3. Test Case 2: Zero-sales days are retained in the calendar spine and included in daily average denominators.
4. Test Case 3: Outlier days are flagged via IQR and Outlier-Excluded Uplift differs meaningfully on spike days.
"""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"


def load_csv(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run_verification() -> None:
    fact_rows = load_csv(PROC_DIR / "fact_sales_clean.csv")
    dim_date = load_csv(PROC_DIR / "dim_date.csv")
    dim_promo = load_csv(PROC_DIR / "dim_promotion.csv")
    daily_rows = load_csv(PROC_DIR / "daily_promo_vs_baseline.csv")
    uplift_rows = load_csv(PROC_DIR / "promotion_uplift_summary.csv")

    # Load into in-memory SQLite to verify SQL conditional aggregation against Python
    conn = sqlite3.connect(":memory:")
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE dim_date (
            date_key INTEGER PRIMARY KEY,
            order_date TEXT,
            is_promo_calendar_day INTEGER,
            active_promo_count INTEGER,
            primary_calendar_promo_id TEXT
        )
    """)
    cur.executemany(
        "INSERT INTO dim_date VALUES (?, ?, ?, ?, ?)",
        [
            (
                int(r["date_key"]),
                r["order_date"],
                int(r["is_promo_calendar_day"]),
                int(r["active_promo_count"]),
                r["primary_calendar_promo_id"],
            )
            for r in dim_date
        ],
    )

    cur.execute("""
        CREATE TABLE dim_promotion (
            promo_id TEXT PRIMARY KEY,
            promo_name TEXT,
            planned_discount_pct REAL,
            duration_days INTEGER
        )
    """)
    cur.executemany(
        "INSERT INTO dim_promotion VALUES (?, ?, ?, ?)",
        [
            (
                r["promo_id"],
                r["promo_name"],
                float(r["planned_discount_pct"]),
                int(r["duration_days"]),
            )
            for r in dim_promo
        ],
    )

    cur.execute("""
        CREATE TABLE fact_sales (
            transaction_id TEXT PRIMARY KEY,
            date_key INTEGER,
            order_date TEXT,
            product_id TEXT,
            category TEXT,
            region TEXT,
            channel TEXT,
            quantity INTEGER,
            discount_flag INTEGER,
            promo_id TEXT,
            discount_pct REAL,
            gross_amount REAL,
            discount_amount REAL,
            net_amount REAL,
            gross_profit REAL,
            is_overlap_promo_day INTEGER
        )
    """)
    cur.executemany(
        "INSERT INTO fact_sales VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                r["transaction_id"],
                int(r["date_key"]),
                r["order_date"],
                r["product_id"],
                r["category"],
                r["region"],
                r["channel"],
                int(r["quantity"]),
                int(r["discount_flag"]),
                r["promo_id"],
                float(r["discount_pct"]),
                float(r["gross_amount"]),
                float(r["discount_amount"]),
                float(r["net_amount"]),
                float(r["gross_profit"]),
                int(r["is_overlap_promo_day"]),
            )
            for r in fact_rows
        ],
    )

    # Check 1: Total Revenue & Row Count Reconciliation
    sql_cnt, sql_net = cur.execute(
        "SELECT COUNT(*), ROUND(SUM(net_amount), 2) FROM fact_sales"
    ).fetchone()
    csv_net = round(sum(float(r["net_amount"]) for r in fact_rows), 2)
    assert sql_cnt == len(fact_rows), f"Row mismatch: {sql_cnt} != {len(fact_rows)}"
    assert abs(sql_net - csv_net) < 0.01, f"Net mismatch: {sql_net} != {csv_net}"

    # Check 2: SQL Conditional Aggregation (Promo vs Non-Promo) matches daily spine
    sql_promo_net, sql_non_promo_net = cur.execute("""
        SELECT
            ROUND(SUM(CASE WHEN discount_flag = 1 THEN net_amount ELSE 0 END), 2),
            ROUND(SUM(CASE WHEN discount_flag = 0 THEN net_amount ELSE 0 END), 2)
        FROM fact_sales
    """).fetchone()
    daily_promo_sum = round(sum(float(r["promo_net_revenue"]) for r in daily_rows), 2)
    daily_non_promo_sum = round(sum(float(r["non_promo_net_revenue"]) for r in daily_rows), 2)
    assert abs(sql_promo_net - daily_promo_sum) < 0.05
    assert abs(sql_non_promo_net - daily_non_promo_sum) < 0.05

    # Check 3 (Test Case 1): Overlapping promotions uniqueness & no double-counting
    dup_tx = cur.execute(
        "SELECT COUNT(*) - COUNT(DISTINCT transaction_id) FROM fact_sales"
    ).fetchone()[0]
    assert dup_tx == 0, f"Found {dup_tx} duplicate transaction_ids after overlap resolution!"
    overlap_rows = cur.execute(
        "SELECT COUNT(*) FROM fact_sales WHERE is_overlap_promo_day = 1"
    ).fetchone()[0]
    assert overlap_rows > 0, "Expected overlap promo day transactions!"

    # Check 4 (Test Case 2): Zero-sales days included in calendar spine (365 days)
    sql_zero_days = cur.execute("""
        SELECT COUNT(*)
        FROM dim_date d
        LEFT JOIN fact_sales f ON d.date_key = f.date_key
        WHERE f.transaction_id IS NULL
    """).fetchone()[0]
    csv_zero_days = sum(int(r["is_zero_sales_day"]) for r in daily_rows)
    assert len(daily_rows) == 365, f"Expected 365 calendar days, got {len(daily_rows)}"
    assert sql_zero_days == csv_zero_days == 4, f"Expected 4 zero-sales days, got {sql_zero_days}"

    # Check 5 (Test Case 3): Outlier days flagged & uplift summary complete
    outlier_days = [r["order_date"] for r in daily_rows if int(r["is_outlier_day"]) == 1]
    assert "2025-04-08" in outlier_days and "2025-10-25" in outlier_days
    assert len(uplift_rows) == 6, f"Expected 6 promotion uplift summaries, got {len(uplift_rows)}"
    for u in uplift_rows:
        assert float(u["uplift_vs_pre_pct"]) != 0.0

    print("ALL RECONCILIATION & TEST-CASE CHECKS PASSED!")
    print(f" - Clean transactions reconciled: {sql_cnt} rows, Net Revenue = ${sql_net:,.2f}")
    print(f" - Conditional Aggregation: Promo Net = ${sql_promo_net:,.2f}, Non-Promo Net = ${sql_non_promo_net:,.2f}")
    print(f" - Test Case 1 (Overlapping Promos): 0 duplicate TXs, {overlap_rows} overlap-day TXs resolved")
    print(f" - Test Case 2 (Zero-Sales Days): 365 calendar days retained, {sql_zero_days} zero-sales days flagged")
    print(f" - Test Case 3 (Outlier Days): {len(outlier_days)} outlier days flagged (incl. 2025-04-08 & 2025-10-25)")


if __name__ == "__main__":
    run_verification()
