"""
Generate deterministic raw retail sales and promotion datasets for
Project 5: Discount and Promotion Impact Analysis.

Intentional test cases & data quality anomalies embedded:
1. Overlapping promotions: PROMO-02 (Mar 05-14) & PROMO-03 (Mar 12-16) overlap Mar 12-14.
2. Zero-sales days: 2025-02-14, 2025-05-01, 2025-08-19 (non-promo) & 2025-10-22 (mid-promo).
3. Outlier days: 2025-04-08 (non-promo B2B bulk spike) & 2025-10-25 (promo reseller spike).
4. Data-quality errors: duplicate rows, negative quantity/price rows, mixed date formats,
   null discount_pct on promo rows, out-of-range discount_pct, inconsistent region/channel casing.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"

SEED = 42

PRODUCTS = [
    ("SKU-101", "Wireless Noise-Canceling Headphones", "Electronics", 149.99, 82.00),
    ("SKU-102", "4K Smart Streaming Stick", "Electronics", 59.99, 28.00),
    ("SKU-103", "Mechanical Gaming Keyboard", "Electronics", 119.99, 60.00),
    ("SKU-201", "Merino Wool Crewneck Sweater", "Apparel", 89.99, 36.00),
    ("SKU-202", "Slim Fit Stretch Chinos", "Apparel", 64.99, 24.00),
    ("SKU-203", "All-Weather Running Jacket", "Apparel", 129.99, 54.00),
    ("SKU-301", "Stainless Steel Espresso Maker", "Home & Kitchen", 249.99, 130.00),
    ("SKU-302", "Non-Stick Cast Iron Skillet", "Home & Kitchen", 79.99, 34.00),
    ("SKU-303", "HEPA Air Purifier Compact", "Home & Kitchen", 169.99, 88.00),
    ("SKU-401", "Vitamin C Brightening Serum", "Beauty & Personal Care", 44.99, 12.50),
    ("SKU-402", "Hydrating Mineral Sunscreen", "Beauty & Personal Care", 34.99, 10.00),
    ("SKU-403", "Ionic Ceramic Hair Dryer", "Beauty & Personal Care", 99.99, 45.00),
]

REGIONS = ["North", "South", "East", "West"]
CHANNELS = ["Online", "In-Store"]

PROMOTIONS = [
    ("PROMO-01", "New Year Clearance", "2025-01-10", "2025-01-19", 15.0, "Apparel", "Seasonal"),
    ("PROMO-02", "Spring Tech Fest", "2025-03-05", "2025-03-14", 10.0, "Electronics", "Category Flash"),
    ("PROMO-03", "Mid-Season Flash Sale", "2025-03-12", "2025-03-16", 25.0, "ALL", "Storewide Flash"),
    ("PROMO-04", "Summer Home Refresh", "2025-06-15", "2025-06-24", 20.0, "Home & Kitchen", "Seasonal"),
    ("PROMO-05", "Festive Mega Sale", "2025-10-18", "2025-10-27", 30.0, "ALL", "Mega Event"),
    ("PROMO-06", "Black Friday Blitz", "2025-11-28", "2025-12-01", 35.0, "Electronics", "Doorbuster"),
]

ZERO_SALES_DAYS = {
    date(2025, 2, 14),   # Planned platform maintenance
    date(2025, 5, 1),    # Warehouse inventory audit
    date(2025, 8, 19),   # Non-promo lull / system freeze
    date(2025, 10, 22),  # Mid-promo payment gateway outage
}

OUTLIER_DAYS = {
    date(2025, 4, 8): ("NON_PROMO_B2B", 8),    # Large corporate bulk order on non-promo day
    date(2025, 10, 25): ("PROMO_RESELLER", 6), # Massive reseller spike during PROMO-05
}


def parse_iso(s: str) -> date:
    return date.fromisoformat(s)


def active_promos_for_product(tx_date: date, category: str) -> list[tuple]:
    matches = []
    for promo in PROMOTIONS:
        p_id, _, start_s, end_s, disc_pct, target_cat, _ = promo
        if parse_iso(start_s) <= tx_date <= parse_iso(end_s):
            if target_cat == "ALL" or target_cat == category:
                matches.append(promo)
    return matches


def format_noisy_date(d: date, rng: random.Random) -> str:
    roll = rng.random()
    if roll < 0.04:
        return d.strftime("%d/%m/%Y")
    if roll < 0.07:
        return d.strftime("%m-%d-%Y")
    return d.isoformat()


def generate_datasets() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)

    # 1. Write raw promotions table
    promo_path = RAW_DIR / "promotions_raw.csv"
    with promo_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "promo_id", "promo_name", "start_date", "end_date",
            "planned_discount_pct", "target_category", "campaign_type",
        ])
        for p in PROMOTIONS:
            writer.writerow(p)

    # 2. Write raw product catalog table
    prod_path = RAW_DIR / "products_raw.csv"
    with prod_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id", "product_name", "category", "unit_price", "unit_cost"])
        for prod in PRODUCTS:
            writer.writerow(prod)

    # 3. Generate daily transactions across 2025
    sales_rows: list[list] = []
    tx_counter = 10001
    start_day = date(2025, 1, 1)
    end_day = date(2025, 12, 31)
    cur = start_day

    while cur <= end_day:
        if cur in ZERO_SALES_DAYS:
            cur += timedelta(days=1)
            continue

        # Weekend lift + holiday seasonality
        is_weekend = cur.weekday() >= 5
        month_factor = 1.25 if cur.month in (11, 12) else (1.10 if cur.month == 10 else 1.0)
        base_tx_count = rng.randint(8, 14) + (4 if is_weekend else 0)
        base_tx_count = int(round(base_tx_count * month_factor))

        # Check if any promo is active on this date
        any_promo_today = [
            p for p in PROMOTIONS if parse_iso(p[2]) <= cur <= parse_iso(p[3])
        ]
        if any_promo_today:
            # Promotions drive realistic traffic uplift
            max_disc = max(p[4] for p in any_promo_today)
            traffic_mult = 1.0 + (max_disc / 100.0) * 2.2
            base_tx_count = int(round(base_tx_count * traffic_mult))

        for _ in range(base_tx_count):
            prod = rng.choice(PRODUCTS)
            p_id, _, category, unit_price, unit_cost = prod
            region = rng.choice(REGIONS)
            channel = rng.choices(CHANNELS, weights=[0.58, 0.42])[0]

            matching_promos = active_promos_for_product(cur, category)
            # Post-promo slight hangover dampening (7 days after any promo ends)
            in_hangover = any(
                0 < (cur - parse_iso(p[3])).days <= 7 and (p[5] == "ALL" or p[5] == category)
                for p in PROMOTIONS
            )

            if matching_promos:
                # If multiple promos overlap on this date/category (e.g., PROMO-02 + PROMO-03),
                # raw POS sometimes records BOTH competing lines or picks one inconsistently.
                # On overlap days, emit transactions for competing promos to test deduplication/precedence.
                if len(matching_promos) > 1 and rng.random() < 0.50:
                    chosen_promos = matching_promos  # Emit both to simulate POS double-tagging
                else:
                    chosen_promos = [max(matching_promos, key=lambda x: x[4])]

                for idx, promo in enumerate(chosen_promos):
                    promo_id = promo[0]
                    disc_pct = promo[4]
                    qty = rng.choices([1, 2, 3, 4, 5], weights=[35, 30, 18, 10, 7])[0]
                    gross_amt = round(qty * unit_price, 2)
                    disc_amt = round(gross_amt * (disc_pct / 100.0), 2)
                    net_amt = round(gross_amt - disc_amt, 2)

                    # Inject subtle raw data issues on a tiny fraction
                    raw_region = f" {region.lower()} " if rng.random() < 0.03 else region
                    raw_channel = "In Store" if (channel == "In-Store" and rng.random() < 0.03) else channel
                    raw_disc_pct: str | float = disc_pct
                    if rng.random() < 0.012:
                        raw_disc_pct = ""  # Missing discount % despite discount_flag = 1

                    row_tx_id = f"TX-{tx_counter}"
                    sales_rows.append([
                        row_tx_id,
                        format_noisy_date(cur, rng),
                        p_id,
                        category,
                        raw_region,
                        raw_channel,
                        qty,
                        unit_price,
                        unit_cost,
                        1,
                        promo_id,
                        raw_disc_pct,
                        gross_amt,
                        disc_amt,
                        net_amt,
                    ])
                tx_counter += 1
            else:
                # Non-promo transaction (with occasional small ad-hoc loyalty discount or no discount)
                if in_hangover and rng.random() < 0.15:
                    continue
                qty = rng.choices([1, 2, 3], weights=[62, 28, 10])[0]
                gross_amt = round(qty * unit_price, 2)
                sales_rows.append([
                    f"TX-{tx_counter}",
                    format_noisy_date(cur, rng),
                    p_id,
                    category,
                    region,
                    channel,
                    qty,
                    unit_price,
                    unit_cost,
                    0,
                    "",
                    0.0,
                    gross_amt,
                    0.0,
                    gross_amt,
                ])
                tx_counter += 1

        # Inject intentional outlier bulk transactions on designated outlier days
        if cur in OUTLIER_DAYS:
            label, order_count = OUTLIER_DAYS[cur]
            for _ in range(order_count):
                prod = PRODUCTS[6] if label == "NON_PROMO_B2B" else PRODUCTS[0]
                p_id, _, category, unit_price, unit_cost = prod
                qty = rng.randint(18, 28)
                if label == "NON_PROMO_B2B":
                    promo_id, d_flag, disc_pct = "", 0, 0.0
                else:
                    promo_id, d_flag, disc_pct = "PROMO-05", 1, 30.0
                gross_amt = round(qty * unit_price, 2)
                disc_amt = round(gross_amt * (disc_pct / 100.0), 2)
                net_amt = round(gross_amt - disc_amt, 2)
                sales_rows.append([
                    f"TX-{tx_counter}",
                    cur.isoformat(),
                    p_id,
                    category,
                    "East",
                    "Online",
                    qty,
                    unit_price,
                    unit_cost,
                    d_flag,
                    promo_id,
                    disc_pct,
                    gross_amt,
                    disc_amt,
                    net_amt,
                ])
                tx_counter += 1

        cur += timedelta(days=1)

    # Inject intentional corrupted rows & exact duplicates for cleaning validation
    # 1. Exact duplicate rows (10 rows)
    for dup_idx in range(10):
        sales_rows.append(list(sales_rows[dup_idx * 45]))

    # 2. Negative quantity / corrupted price rows (6 rows)
    for bad_idx in range(6):
        corrupt = list(sales_rows[bad_idx * 70 + 5])
        corrupt[0] = f"TX-ERR-{bad_idx + 1}"
        corrupt[6] = -abs(int(corrupt[6]))
        corrupt[12] = -abs(float(corrupt[12]))
        corrupt[14] = -abs(float(corrupt[14]))
        sales_rows.append(corrupt)

    # 3. Invalid discount > 100% (2 rows)
    for inv_idx in range(2):
        corrupt = list(sales_rows[inv_idx * 100 + 12])
        corrupt[0] = f"TX-BADDISC-{inv_idx + 1}"
        corrupt[9] = 1
        corrupt[10] = "PROMO-01"
        corrupt[11] = 125.0
        sales_rows.append(corrupt)

    sales_path = RAW_DIR / "retail_sales_raw.csv"
    with sales_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "transaction_id", "order_date", "product_id", "category",
            "region", "channel", "quantity", "unit_price", "unit_cost",
            "discount_flag", "promo_id", "discount_pct",
            "gross_amount", "discount_amount", "net_amount",
        ])
        writer.writerows(sales_rows)

    print(f"Generated {len(sales_rows)} raw sales rows -> {sales_path}")
    print(f"Generated {len(PROMOTIONS)} promotions -> {promo_path}")
    print(f"Generated {len(PRODUCTS)} products -> {prod_path}")


if __name__ == "__main__":
    generate_datasets()
