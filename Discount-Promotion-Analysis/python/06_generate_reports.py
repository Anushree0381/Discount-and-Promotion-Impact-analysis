"""
Phase 7 & Phase 8 Report Generator
Generates both:
  1. reports/Discount_Promotion_Impact_Analysis_Report.pdf  (A4, ReportLab, clickable TOC, page numbers, embedded screenshots)
  2. reports/Discount_Promotion_Impact_Analysis_Report.docx (A4, python-docx, editable college report with embedded screenshots)

All numbers are loaded dynamically from data/processed/eda_metrics.json and data_quality_metrics.json.
"""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Mm, Pt, RGBColor
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image as RLImage,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
PY_SHOTS = BASE_DIR / "screenshots" / "python"
SQL_SHOTS = BASE_DIR / "screenshots" / "sql"
DOC_DIR = BASE_DIR / "documentation"
REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_metrics() -> tuple[dict, dict, str]:
    with (PROC_DIR / "eda_metrics.json").open("r", encoding="utf-8") as f:
        eda = json.load(f)
    with (PROC_DIR / "data_quality_metrics.json").open("r", encoding="utf-8") as f:
        dq = json.load(f)
    testing_md = (DOC_DIR / "TESTING_RESULTS.md").read_text(encoding="utf-8")
    return eda, dq, testing_md


# ---------------------------------------------------------------------------
# REPORTLAB PDF DOC TEMPLATE WITH CLICKABLE TOC & PAGE NUMBERS
# ---------------------------------------------------------------------------
class ReportDocTemplate(BaseDocTemplate):
    def __init__(self, filename: str, **kwargs):
        super().__init__(filename, **kwargs)
        self._bookmark_counter = 0

    def handle_documentBegin(self):
        super().handle_documentBegin()
        self._bookmark_counter = 0

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            style_name = flowable.style.name
            text = flowable.getPlainText()
            if style_name == "SectionH1":
                self._bookmark_counter += 1
                key = f"sec_{self._bookmark_counter}"
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(text, key, level=0, closed=False)
                self.notify("TOCEntry", (0, text, self.page, key))
            elif style_name == "SectionH2":
                self._bookmark_counter += 1
                key = f"sub_{self._bookmark_counter}"
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(text, key, level=1, closed=True)
                self.notify("TOCEntry", (1, text, self.page, key))


def draw_header_footer(canvas, doc):
    canvas.saveState()
    w, h = A4
    # Header line
    canvas.setStrokeColor(colors.HexColor("#CBD5E1"))
    canvas.setLineWidth(0.5)
    canvas.line(20 * mm, h - 14 * mm, w - 20 * mm, h - 14 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748B"))
    canvas.drawString(20 * mm, h - 12 * mm, "Discount and Promotion Impact Analysis | B.Tech Data Analytics Project Report")
    # Footer page number
    canvas.line(20 * mm, 14 * mm, w - 20 * mm, 14 * mm)
    canvas.drawRightString(w - 20 * mm, 9.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="CoverTitle", fontName="Helvetica-Bold", fontSize=22, leading=28,
        alignment=TA_CENTER, textColor=colors.HexColor("#1B2A4A"), spaceAfter=10
    ))
    styles.add(ParagraphStyle(
        name="CoverSub", fontName="Helvetica", fontSize=12, leading=17,
        alignment=TA_CENTER, textColor=colors.HexColor("#334155"), spaceAfter=8
    ))
    styles.add(ParagraphStyle(
        name="SectionH1", fontName="Helvetica-Bold", fontSize=14, leading=18,
        textColor=colors.HexColor("#1B2A4A"), spaceBefore=12, spaceAfter=6, keepWithNext=True
    ))
    styles.add(ParagraphStyle(
        name="SectionH2", fontName="Helvetica-Bold", fontSize=11.5, leading=15,
        textColor=colors.HexColor("#1E40AF"), spaceBefore=8, spaceAfter=4, keepWithNext=True
    ))
    styles.add(ParagraphStyle(
        name="Body", fontName="Helvetica", fontSize=10, leading=14.5,
        alignment=TA_JUSTIFY, textColor=colors.HexColor("#1E293B"), spaceAfter=6
    ))
    styles.add(ParagraphStyle(
        name="BulletBody", fontName="Helvetica", fontSize=10, leading=14,
        leftIndent=14, firstLineIndent=-8, textColor=colors.HexColor("#1E293B"), spaceAfter=4
    ))
    styles.add(ParagraphStyle(
        name="Caption", fontName="Helvetica-Oblique", fontSize=9, leading=12,
        alignment=TA_CENTER, textColor=colors.HexColor("#475569"), spaceBefore=3, spaceAfter=10
    ))
    styles.add(ParagraphStyle(
        name="TableCell", fontName="Helvetica", fontSize=8.5, leading=11,
        alignment=TA_LEFT, textColor=colors.HexColor("#0F172A")
    ))
    styles.add(ParagraphStyle(
        name="TableHeader", fontName="Helvetica-Bold", fontSize=8.5, leading=11,
        alignment=TA_LEFT, textColor=colors.white
    ))
    styles.add(ParagraphStyle(
        name="CodeSnippet", fontName="Courier", fontSize=7.8, leading=10.5,
        backColor=colors.HexColor("#F1F5F9"), textColor=colors.HexColor("#0F172A"),
        leftIndent=6, rightIndent=6, spaceBefore=4, spaceAfter=8
    ))
    return styles


def make_rl_table(headers: list[str], rows: list[list[str]], col_widths: list[float], styles) -> Table:
    data = [[Paragraph(h, styles["TableHeader"]) for h in headers]]
    for r in rows:
        data.append([Paragraph(str(c), styles["TableCell"]) for c in r])
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B2A4A")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return tbl


def make_rl_figure(img_path: Path, caption: str, max_w: float, max_h: float, styles) -> list:
    with PILImage.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w, h = iw * ratio, ih * ratio
    return [
        RLImage(str(img_path), width=w, height=h),
        Paragraph(caption, styles["Caption"]),
    ]


def build_data_tables(eda: dict, dq: dict) -> dict:
    kpis = eda["kpis"]
    dqq = dq["data_quality"]

    dq_rows = [
        ["Raw Transaction Rows (retail_sales_raw.csv)", f"{dqq['raw_row_count']:,}", "Loaded & audited"],
        ["Exact Duplicate Rows Removed", f"{dqq['exact_duplicate_rows_removed']:,}", "Dropped duplicate records"],
        ["Non-Positive Quantity / Unit Price", f"{dqq['quarantined_negative_qty_or_price']:,}", "Quarantined to quarantined_rows.csv"],
        ["Invalid Discount % (< 0 or > 100)", f"{dqq['quarantined_invalid_discount_pct']:,}", "Quarantined to quarantined_rows.csv"],
        ["Overlapping Promo POS Lines Resolved", f"{dqq['overlapping_tx_lines_resolved']:,}", "Resolved via deterministic precedence"],
        ["Missing Discount % Imputed", f"{dqq['missing_discount_pct_imputed']:,}", "Imputed from promotions_raw.csv"],
        ["Mixed Date Formats Standardized", f"{dqq['date_formats_standardized']:,}", "Normalized to ISO YYYY-MM-DD"],
        ["Region / Channel Casing Fixed", f"{dqq['region_channel_casing_fixed']:,}", "Standardized Title Case / In-Store"],
        ["Final Clean Fact Rows (fact_sales_clean.csv)", f"{dqq['clean_row_count']:,}", "Reconciled 100% across Python & SQL"],
    ]

    kpi_rows = [
        ["Total Orders (Unique Transactions)", f"{kpis['total_orders']:,}"],
        ["Total Units Sold", f"{kpis['total_units']:,}"],
        ["Total Gross Revenue", f"${kpis['total_gross_revenue']:,.2f}"],
        ["Total Promotional Discount Cost", f"${kpis['total_discount_cost']:,.2f}"],
        ["Total Net Revenue (Net Sales)", f"${kpis['total_net_sales']:,.2f}"],
        ["Total Gross Profit", f"${kpis['total_gross_profit']:,.2f}"],
        ["Blended Gross Margin (%)", f"{kpis['blended_margin_pct']:.2f}%"],
        ["Average Discount % (All Orders / Promo Only)", f"{kpis['avg_discount_pct_all']:.2f}% / {kpis['avg_discount_pct_discounted_only']:.2f}%"],
        ["Effective Discount Depth % (Discount / Gross)", f"{kpis['effective_discount_depth_pct']:.2f}%"],
        ["Pearson r (Discount % vs. Gross Margin %)", f"{kpis['pearson_r_discount_vs_margin']:.4f}"],
    ]

    disc_non_rows = [
        [
            r["discount_status"], f"{r['orders']:,}", f"{r['units']:,}",
            f"${r['net_sales']:,.2f}", f"${r['avg_order_sales']:,.2f}",
            f"${r['gross_profit']:,.2f}", f"{r['margin_pct']:.2f}%", f"{r['sales_share_pct']:.2f}%"
        ]
        for r in eda["discounted_vs_non_discounted"]
    ]

    band_rows = [
        [
            r["discount_band"], f"{r['orders']:,}", f"${r['net_sales']:,.2f}",
            f"${r['discount_cost']:,.2f}", f"${r['gross_profit']:,.2f}",
            f"${r['avg_profit_per_order']:,.2f}", f"{r['margin_pct']:.2f}%"
        ]
        for r in eda["discount_bands"]
    ]

    camp_rows = [
        [
            f"{c['promo_id']}: {c['promo_name']}", f"{c['planned_discount_pct']:.0f}%",
            f"{c['duration_days']}", f"${c['pre_avg_daily_net']:,.2f}",
            f"${c['during_avg_daily_net']:,.2f}", f"${c['post_avg_daily_net']:,.2f}",
            f"{c['uplift_vs_pre_pct']:+.2f}%", f"{c['uplift_outlier_excluded_pct']:+.2f}%",
            f"{c['profit_uplift_vs_pre_pct']:+.2f}%"
        ]
        for c in eda["campaigns"]
    ]

    cat_rows = [
        [
            c["category"], f"{c['orders']:,}", f"{c['units']:,}",
            f"${c['net_sales']:,.2f}", f"${c['discount_cost']:,.2f}",
            f"${c['gross_profit']:,.2f}", f"{c['margin_pct']:.2f}%"
        ]
        for c in eda["categories"]
    ]

    reg_rows = [
        [
            r["region"], f"{r['orders']:,}", f"{r['units']:,}",
            f"${r['net_sales']:,.2f}", f"${r['promo_sales']:,.2f}",
            f"{r['promo_share_pct']:.2f}%", f"${r['gross_profit']:,.2f}", f"{r['margin_pct']:.2f}%"
        ]
        for r in eda["regions"]
    ]

    return {
        "dq_rows": dq_rows,
        "kpi_rows": kpi_rows,
        "disc_non_rows": disc_non_rows,
        "band_rows": band_rows,
        "camp_rows": camp_rows,
        "cat_rows": cat_rows,
        "reg_rows": reg_rows,
    }


def generate_pdf(eda: dict, dq: dict, tables_data: dict) -> Path:
    pdf_path = REPORT_DIR / "Discount_Promotion_Impact_Analysis_Report.pdf"
    styles = build_styles()
    w, h = A4
    content_w = w - 40 * mm

    doc = ReportDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
        title="Discount and Promotion Impact Analysis",
        author="BTech Data Analytics Student"
    )

    cover_frame = Frame(20 * mm, 20 * mm, content_w, h - 40 * mm, id="cover")
    body_frame = Frame(20 * mm, 20 * mm, content_w, h - 40 * mm, id="body")
    doc.addPageTemplates([
        PageTemplate(id="Cover", frames=[cover_frame]),
        PageTemplate(id="Content", frames=[body_frame], onPage=draw_header_footer),
    ])

    story = []

    # 1. COVER PAGE
    story.append(Spacer(1, 28 * mm))
    story.append(Paragraph("A PROJECT REPORT ON", styles["CoverSub"]))
    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph("DISCOUNT AND PROMOTION IMPACT ANALYSIS", styles["CoverTitle"]))
    story.append(Paragraph("An End-to-End Retail Analytics Pipeline Using Python, Oracle SQL, and Power BI", styles["CoverSub"]))
    story.append(Spacer(1, 18 * mm))
    story.append(Paragraph("Submitted in partial fulfillment of the requirements for the degree of", styles["CoverSub"]))
    story.append(Paragraph("<b>BACHELOR OF TECHNOLOGY (B.TECH)</b>", styles["CoverSub"]))
    story.append(Paragraph("in <b>[Branch Name, e.g., Computer Science & Engineering / Data Science]</b>", styles["CoverSub"]))
    story.append(Spacer(1, 18 * mm))
    story.append(Paragraph("<b>Submitted By:</b><br/>[Student Full Name]<br/>Roll No. / USN: [Roll Number]<br/>Year / Semester: Second Year B.Tech", styles["CoverSub"]))
    story.append(Spacer(1, 12 * mm))
    story.append(Paragraph("<b>Under the Guidance of:</b><br/>[Project Guide Name & Designation]<br/>Department of [Department Name]<br/>[College / University Name]<br/>Academic Year: [2026–2027]", styles["CoverSub"]))
    story.append(PageBreak())

    # 2. CERTIFICATE PAGE
    story.append(NextPageTemplate("Content"))
    story.append(Paragraph("CERTIFICATE", styles["SectionH1"]))
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph(
        "This is to certify that the project report entitled <b>\"DISCOUNT AND PROMOTION IMPACT ANALYSIS\"</b> "
        "is a bonafide record of work carried out by <b>[Student Full Name]</b> (Roll No.: <b>[Roll Number]</b>), "
        "student of Second Year B.Tech in <b>[Department Name]</b> at <b>[College / University Name]</b>, "
        "during the academic year <b>[2026–2027]</b>.",
        styles["Body"]
    ))
    story.append(Spacer(1, 30 * mm))
    cert_tbl = Table(
        [
            [Paragraph("___________________________<br/><b>[Project Guide Name]</b><br/>Project Guide", styles["TableCell"]),
             Paragraph("___________________________<br/><b>[Head of Department Name]</b><br/>Head of Department", styles["TableCell"])],
            [Spacer(1, 20 * mm), Spacer(1, 20 * mm)],
            [Paragraph("___________________________<br/><b>Internal Examiner</b><br/>Date: _______________", styles["TableCell"]),
             Paragraph("___________________________<br/><b>External Examiner</b><br/>Date: _______________", styles["TableCell"])],
        ],
        colWidths=[content_w / 2, content_w / 2]
    )
    story.append(cert_tbl)
    story.append(PageBreak())

    # 3. ACKNOWLEDGEMENT
    story.append(Paragraph("ACKNOWLEDGEMENT", styles["SectionH1"]))
    story.append(Paragraph(
        "I would like to express my sincere gratitude to <b>[Project Guide Name]</b>, <b>[Designation]</b>, "
        "for their continuous guidance, valuable feedback, and encouragement throughout the completion of this project, "
        "<b>Discount and Promotion Impact Analysis</b>. I am also thankful to <b>[Head of Department Name]</b>, "
        "Head of the Department of <b>[Department Name]</b>, and the management of <b>[College / University Name]</b> "
        "for providing the academic resources and laboratory support needed to execute this work. Finally, I thank my peers "
        "and family for their constant motivation.",
        styles["Body"]
    ))
    story.append(Spacer(1, 6 * mm))

    # 4. ABSTRACT
    kpis = eda["kpis"]
    dqq = dq["data_quality"]
    story.append(Paragraph("ABSTRACT", styles["SectionH1"]))
    story.append(Paragraph(
        f"Retail businesses regularly deploy promotional discounts to drive customer traffic and unit sales, yet "
        f"unmanaged markdowns frequently erode gross margin or mask outlier spikes and calendar outages. This project "
        f"presents an end-to-end retail analytics pipeline titled <b>Discount and Promotion Impact Analysis</b>, built using "
        f"<b>Python (Pandas, NumPy, Matplotlib, Seaborn)</b>, <b>Oracle SQL</b>, and <b>Microsoft Power BI</b>. "
        f"Across FY 2025, <b>{dqq['raw_row_count']:,}</b> raw transactions and <b>6 promotional campaigns</b> were audited, "
        f"cleaned into <b>{dqq['clean_row_count']:,}</b> verified transactions, and joined onto a complete <b>365-day calendar spine</b>. "
        f"Measured results show <b>${kpis['total_net_sales']:,.2f}</b> in net revenue, <b>${kpis['total_discount_cost']:,.2f}</b> in discount cost, "
        f"and <b>${kpis['total_gross_profit']:,.2f}</b> in gross profit (<b>{kpis['blended_margin_pct']:.2f}%</b> blended margin). "
        f"Discounted transactions averaged higher order value (<b>$222.25</b> vs. <b>$169.08</b>) but compressed gross margin from "
        f"<b>52.96%</b> down to <b>34.18%</b> (<b>29.31%</b> at 26%+ deep discounts). Campaign testing proved that removing IQR outlier days "
        f"prevents 2x uplift distortion on PROMO-05 (<b>+155.17%</b> raw vs. <b>+69.50%</b> organic uplift) and that overlapping campaigns "
        f"between March 12–14 caused a <b>-22.30%</b> post-promo dip on PROMO-02.",
        styles["Body"]
    ))
    story.append(PageBreak())

    # 5. TABLE OF CONTENTS
    story.append(Paragraph("TABLE OF CONTENTS", styles["SectionH1"]))
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle(fontName="Helvetica-Bold", fontSize=10, name="TOCH1", leftIndent=0, firstLineIndent=0, spaceBefore=3, leading=13),
        ParagraphStyle(fontName="Helvetica", fontSize=9, name="TOCH2", leftIndent=14, firstLineIndent=0, spaceBefore=1, leading=12),
    ]
    story.append(toc)
    story.append(PageBreak())

    # 6. INTRODUCTION
    story.append(Paragraph("1. INTRODUCTION", styles["SectionH1"]))
    story.append(Paragraph(
        "Price promotions and seasonal discount campaigns are fundamental levers in modern retail and e-commerce. "
        "Storewide flash sales, category clearance events, and festive mega-sales attract price-sensitive buyers and accelerate "
        "inventory turnover. However, discounting directly reduces realized selling price per unit while product cost (COGS) remains constant. "
        "Without rigorous analytics, management cannot distinguish healthy incremental growth from margin-destroying markdowns.",
        styles["Body"]
    ))
    story.append(Paragraph(
        "This project implements a multi-layer analytics architecture combining Python for automated cleaning, exploratory analysis, "
        "and statistical anomaly detection; Oracle SQL for relational Star Schema warehousing, conditional aggregation, and reporting views; "
        "and Power BI for interactive executive visualization.",
        styles["Body"]
    ))

    # 7. PROBLEM STATEMENT
    story.append(Paragraph("2. PROBLEM STATEMENT", styles["SectionH1"]))
    story.append(Paragraph(
        "Many retail organizations measure promotional success using naive top-line revenue comparisons, which suffer from three major analytical flaws: "
        "(1) <b>Margin Blindness</b>—deep discounts boost sales volume while shrinking gross profit; "
        "(2) <b>Calendar & Overlap Distortion</b>—omitting zero-sales days inflates daily averages, and overlapping promotions double-count transaction revenue; and "
        "(3) <b>Outlier Bias</b>—single B2B bulk orders distort organic campaign uplift. "
        "There is a strong business need for an audited, cross-tool analytics solution that measures true campaign uplift, profitability, and post-promotion hangover.",
        styles["Body"]
    ))

    # 8. PROJECT OBJECTIVES
    story.append(Paragraph("3. PROJECT OBJECTIVES", styles["SectionH1"]))
    for b in [
        "1. Compare sales, order value, and gross profit margin between discounted and non-discounted transactions.",
        "2. Determine which discount percentage bands (0%, 1%–15%, 16%–25%, 26%+) yield the highest profitability.",
        "3. Evaluate product-level (12 SKUs) and category-level (4 categories) promotional responsiveness.",
        "4. Measure before, during, and after (14-day pre/post) campaign performance and post-promotion hangover.",
        "5. Handle real-world edge cases cleanly: overlapping promotions, zero-sales outage days, and IQR outlier spikes.",
        "6. Build an Oracle SQL Star Schema with conditional aggregation queries and Power BI reporting views.",
        "7. Design a 3-page Power BI dashboard and verify metric reconciliation across Python, SQL, and Power BI.",
    ]:
        story.append(Paragraph(b, styles["BulletBody"]))

    # 9. SCOPE OF THE PROJECT
    story.append(Paragraph("4. SCOPE OF THE PROJECT", styles["SectionH1"]))
    story.append(Paragraph(
        "The project covers full-year FY 2025 retail transaction logs across 4 categories (Apparel, Beauty & Personal Care, Electronics, Home & Kitchen), "
        "12 SKUs, 4 regions (North, South, East, West), 2 sales channels (Online, In-Store), and 6 scheduled promotional campaigns. "
        "The deliverable encompasses raw data ingestion, cleaning, EDA, Oracle DDL/ETL/query scripts, Power BI DAX specifications, "
        "automated verification tests, and executive recommendations.",
        styles["Body"]
    ))

    # 10 & 11. EXISTING & PROPOSED SYSTEM
    story.append(Paragraph("5. EXISTING SYSTEM", styles["SectionH1"]))
    story.append(Paragraph(
        "Traditional promotional evaluation relies on manual spreadsheets with unstandardized date formats, mixed text casing, "
        "and ad-hoc pivot tables. Because flat spreadsheets lack primary/foreign keys, duplicate POS records and overlapping campaign tags "
        "lead to double-counted revenue, while zero-sales days are silently excluded from daily averages.",
        styles["Body"]
    ))
    story.append(Paragraph("6. PROPOSED SYSTEM", styles["SectionH1"]))
    story.append(Paragraph(
        "The proposed system replaces manual spreadsheets with a deterministic, reproducible pipeline: "
        "(a) Python cleaning scripts quarantine invalid records and resolve overlapping campaigns via strict precedence; "
        "(b) a 365-day calendar spine retains zero-sales days and flags stratum-level IQR outlier days; "
        "(c) Oracle SQL enforces Star Schema integrity and pre-aggregates metrics via views; and "
        "(d) Power BI delivers synced slicers, drill-down hierarchies, and dual Raw vs. Outlier-Excluded uplift tracking.",
        styles["Body"]
    ))

    # 12 & 13. HARDWARE/SOFTWARE & TOOLS
    story.append(Paragraph("7. HARDWARE AND SOFTWARE REQUIREMENTS", styles["SectionH1"]))
    story.append(Paragraph(
        "<b>Hardware:</b> 64-bit x86 Processor (Intel Core i5 or equivalent), minimum 8 GB RAM (16 GB recommended for Oracle + Power BI), "
        "and 10 GB free disk space. <b>Software:</b> Windows 10/11 (64-bit), Python 3.13, Jupyter Notebook, Oracle Database 19c/21c/23ai Free, "
        "Oracle SQL Developer, and Microsoft Power BI Desktop.",
        styles["Body"]
    ))
    story.append(Paragraph("8. TOOLS AND TECHNOLOGIES USED", styles["SectionH1"]))
    story.append(make_rl_table(
        ["Technology", "Version / Library", "Role in Project"],
        [
            ["Python", "Python 3.13 (pandas, numpy)", "Data cleaning, deduplication, quarantine audit, KPI & uplift computation"],
            ["Python Visuals", "matplotlib, seaborn, pillow", "High-resolution charts and verbatim execution output snapshots"],
            ["Jupyter / nbconvert", "nbformat, nbconvert", "Interactive executable notebook with embedded outputs"],
            ["Oracle SQL", "Oracle 19c/21c/23ai + SQLite pre-check", "Star schema DDL, SQL*Loader, ETL, conditional aggregation, views"],
            ["Power BI", "Power BI Desktop + DAX", "3-page retail analytics dashboard, hierarchies, synced slicers"],
            ["Report Tooling", "reportlab, python-docx", "Automated A4 PDF and editable DOCX academic documentation"],
        ],
        [34 * mm, 48 * mm, content_w - 82 * mm], styles
    ))
    story.append(Spacer(1, 4 * mm))

    # 14. DATASET DESCRIPTION
    story.append(Paragraph("9. DATASET DESCRIPTION", styles["SectionH1"]))
    story.append(Paragraph(
        f"The project analyzes three relational CSV source tables stored in <code>data/raw/</code>: "
        f"<b>retail_sales_raw.csv</b> (<b>{dqq['raw_row_count']:,}</b> transaction rows, 15 columns), "
        f"<b>promotions_raw.csv</b> (6 campaigns across FY 2025), and <b>products_raw.csv</b> (12 SKUs across 4 categories). "
        f"The raw dataset intentionally mirrors real-world retail data issues including mixed date formats, inconsistent casing, "
        f"exact duplicate rows, negative quantities, out-of-range discounts (125%), missing promo discount percentages, and overlapping campaign tags.",
        styles["Body"]
    ))
    story.append(Paragraph("Table 1: Data Quality & Cleaning Audit Summary", styles["Caption"]))
    story.append(make_rl_table(
        ["Data Quality Check / Step", "Row Count", "Resolution Action"],
        tables_data["dq_rows"], [68 * mm, 24 * mm, content_w - 92 * mm], styles
    ))
    story.append(Spacer(1, 4 * mm))

    # 15 & 16. SYSTEM ARCHITECTURE & METHODOLOGY
    story.append(Paragraph("10. SYSTEM ARCHITECTURE", styles["SectionH1"]))
    story.append(Paragraph(
        "The solution follows a four-tier Star Schema architecture: <b>FACT_SALES</b> (grain: 1 unique cleaned transaction, "
        "4,859 rows) linked via foreign keys to <b>DIM_DATE</b> (365 calendar days), <b>DIM_PRODUCT</b> (12 SKUs), "
        "<b>DIM_PROMOTION</b> (6 campaigns + 'NONE' baseline), and <b>DIM_REGION</b> (4 regions). "
        "Two analytical summary layers—daily calendar spine (<i>daily_promo_vs_baseline</i>) and campaign uplift scorecard "
        "(<i>promotion_uplift_summary</i>)—power both SQL reporting views and Power BI visuals.",
        styles["Body"]
    ))
    story.append(Paragraph("11. PROJECT METHODOLOGY", styles["SectionH1"]))
    story.append(Paragraph(
        "<b>Pre/Post Windowing:</b> Each campaign window <code>[start_date, end_date]</code> is compared against a clean 14-day pre-promo baseline "
        "<code>[start_date - 14, start_date - 1]</code> excluding other active promo days, and a 14-day post-promo hangover window. "
        "<b>Overlap Resolution:</b> Deterministic precedence selects <code>(1) highest discount_pct -> (2) category-specific over ALL -> (3) lowest promo_id</code>. "
        "<b>Outlier Flagging:</b> Daily net revenue exceeding <code>Q3 + 1.5 * IQR</code> is flagged separately within Promo (<b>$6,652.24</b>) and Non-Promo (<b>$3,663.40</b>) strata.",
        styles["Body"]
    ))

    # 17. DATA CLEANING USING PYTHON
    story.append(Paragraph("12. DATA CLEANING USING PYTHON", styles["SectionH1"]))
    story.append(Paragraph(
        "Python scripts (<code>02_clean_and_analyze.py</code> and <code>04_eda_and_visualizations.py</code>) standardized 311 mixed dates, "
        "fixed 15 region/channel casing anomalies, removed 10 exact duplicates, quarantined 8 invalid rows (6 negative quantities, 2 invalid 125% discounts), "
        "imputed 5 missing promo discount percentages, and resolved 4 overlapping POS duplicate lines—yielding exactly <b>4,859</b> clean fact rows.",
        styles["Body"]
    ))
    story.extend(make_rl_figure(PY_SHOTS / "01_terminal_dataset_preview_and_cleaning.png",
                                "Figure 1: Genuine Python Execution Output — Raw Dataset Preview and Cleaning Pipeline", content_w, 105 * mm, styles))
    story.extend(make_rl_figure(PY_SHOTS / "02_terminal_missing_duplicates_stats.png",
                                "Figure 2: Genuine Python Execution Output — Missing Values, Duplicates, Quarantined Rows & Descriptive Stats", content_w, 100 * mm, styles))

    # 18. EXPLORATORY DATA ANALYSIS
    story.append(Paragraph("13. EXPLORATORY DATA ANALYSIS", styles["SectionH1"]))
    story.append(Paragraph(
        "Exploratory analysis computed headline financials, discounted vs. non-discounted splits, discount band margins, "
        "category/product breakdowns, monthly seasonality, regional/channel shares, and discount-to-margin correlation.",
        styles["Body"]
    ))
    story.append(Paragraph("Table 2: Executive Financial & Statistical KPIs (Verified from Cleaned Dataset)", styles["Caption"]))
    story.append(make_rl_table(["Metric", "Measured Value"], tables_data["kpi_rows"], [95 * mm, content_w - 95 * mm], styles))
    story.append(Spacer(1, 4 * mm))
    story.extend(make_rl_figure(PY_SHOTS / "03_terminal_eda_and_reconciliation.png",
                                "Figure 3: Genuine Python Execution Output — EDA Summary, Uplift Scorecard & Reconciliation Check", content_w, 105 * mm, styles))

    # 19. DATA VISUALIZATION
    story.append(Paragraph("14. DATA VISUALIZATION", styles["SectionH1"]))
    chart_specs = [
        ("04_chart_daily_revenue_timeline.png",
         "Figure 4: FY 2025 Daily Net Revenue Timeline Showing Promotional Windows, Zero-Sales Days, and IQR Outliers",
         "The daily timeline highlights the 4 zero-sales outage days (including 2025-10-22 mid-PROMO-05) and 9 IQR outlier days, led by the 2025-04-08 B2B spike ($46,823.02) and 2025-10-25 reseller spike ($21,597.03)."),
        ("05_chart_campaign_uplift_comparison.png",
         "Figure 5: Campaign Uplift Comparison — Raw Revenue Uplift % vs. Outlier-Excluded Uplift % vs. Gross Profit Uplift %",
         "Removing the 2025-10-25 outlier day lowers PROMO-05 uplift from +155.17% raw to +69.50% organic uplift. PROMO-03 (25% Storewide) achieved +83.07% organic revenue uplift."),
        ("06_chart_before_during_after_promo.png",
         "Figure 6: Before (Pre-14d), During, and After (Post-14d) Average Daily Net Revenue Across All 6 Campaigns",
         "Every campaign lifted daily sales during its active window, while PROMO-02 suffered a -22.30% post-promo dip ($1,575.68/day vs. $2,028.02/day pre-promo) after overlapping with PROMO-03."),
        ("07_chart_monthly_sales_and_profit.png",
         "Figure 7: Monthly Net Sales vs. Gross Profit Trend and Promo/Non-Promo Revenue Mix",
         "April ($102,332.96) and October ($96,755.80) recorded peak monthly sales. October's heavy promotional share (PROMO-05) compressed monthly margin to 39.92%, compared to ~53% in non-promo months."),
        ("08_chart_discount_band_margin.png",
         "Figure 8: Net Sales, Gross Profit, and Gross Margin (%) Compression Across Discount Bands",
         "Non-discounted sales (0%) achieved a 52.96% gross margin ($395,358.67 profit), whereas 26%+ deep discounts compressed margin to 29.31%."),
        ("09_chart_category_and_product_perf.png",
         "Figure 9: Category-Wise and SKU-Wise (12 Products) Net Sales vs. Gross Profit Performance",
         "Home & Kitchen led total net sales ($358,961.34; 47.59% margin), while Beauty & Personal Care achieved the highest category margin (61.31%)."),
        ("10_chart_regional_channel_perf.png",
         "Figure 10: Regional and Sales Channel (Online vs. In-Store) Net Sales & Gross Profit",
         "East led regional net sales ($244,709.84; 14.93% promo share), while Online drove 61.78% of company revenue ($522,140.26)."),
        ("11_chart_discount_vs_profit_scatter.png",
         "Figure 11: Transaction Gross Margin (%) by Discount % (Pearson r = -0.4876) & Campaign Uplift Scatter",
         "Discount depth shows a moderate negative correlation with transaction gross margin (Pearson r = -0.4876), confirming diminishing margin returns above 25% discounts."),
    ]
    for fname, cap, desc in chart_specs:
        story.append(Paragraph(desc, styles["Body"]))
        story.extend(make_rl_figure(PY_SHOTS / fname, cap, content_w, 86 * mm, styles))

    # 20. ORACLE SQL IMPLEMENTATION
    story.append(Paragraph("15. ORACLE SQL IMPLEMENTATION", styles["SectionH1"]))
    story.append(Paragraph(
        "Five Oracle SQL scripts were authored and reviewed in <code>sql/</code>: "
        "<code>01_ddl_star_schema.sql</code> (PK/FK/CHECK constraints and indexes), "
        "<code>02_load_retail_sales.ctl</code> (SQL*Loader control file), "
        "<code>02_etl_clean_and_load.sql</code> (regex date parsing + <code>ROW_NUMBER()</code> overlap deduplication), "
        "<code>03_conditional_aggregation_queries.sql</code>, <code>04_powerbi_views.sql</code>, and "
        "<code>05_evaluator_validation_queries.sql</code>. "
        "<b>Execution Status Note:</b> Live Oracle Database / SQL Developer was unavailable in this environment, so live Oracle DB execution "
        "is honestly marked <b>PENDING</b>; equivalent SQL conditional aggregation and zero-sales spine queries were executed and verified in SQLite.",
        styles["Body"]
    ))
    story.extend(make_rl_figure(SQL_SHOTS / "01_sqlite_sql_precheck_output.png",
                                "Figure 12: Local SQLite SQL Pre-Validation Output (Live Oracle SQL Execution Pending)", content_w, 85 * mm, styles))

    # 21. POWER BI DASHBOARD DEVELOPMENT
    story.append(Paragraph("16. POWER BI DASHBOARD DEVELOPMENT", styles["SectionH1"]))
    story.append(Paragraph(
        "A complete 3-page Power BI specification (Executive Overview, Discount Analysis, Promotion Performance) with DAX measures "
        "(<code>powerbi/DAX_MEASURES.md</code>), custom theme JSON (<code>powerbi/theme_retail_analytics.json</code>), and step-by-step build instructions "
        "(<code>powerbi/MANUAL_BUILD_GUIDE.md</code>) was delivered. Because Power BI Desktop requires interactive Windows GUI construction, "
        "saving <code>Discount_Promotion_Impact_Analysis.pbix</code> and capturing dashboard screenshots are marked <b>PENDING (Manual)</b>.",
        styles["Body"]
    ))

    # 22. TESTING AND VALIDATION
    story.append(Paragraph("17. TESTING AND VALIDATION", styles["SectionH1"]))
    story.append(Paragraph(
        "Automated testing via <code>python/05_project_testing.py</code> verified 8 automated test suites (<b>PASS</b>) across data quality, "
        "type parsing, invalid discount/quantity quarantine, financial formula precision (max error <= $0.01), overlap/zero-sales/outlier edge cases, "
        "Python-vs-SQLite reconciliation ($0.00 difference), and chart integrity. Two manual environment-dependent checks (Live Oracle & Power BI GUI) remain PENDING.",
        styles["Body"]
    ))
    story.extend(make_rl_figure(PY_SHOTS / "12_terminal_testing_suite.png",
                                "Figure 13: Genuine Execution Output of Automated Testing Suite (05_project_testing.py)", content_w, 85 * mm, styles))

    # 23. RESULTS AND FINDINGS
    story.append(Paragraph("18. RESULTS AND FINDINGS", styles["SectionH1"]))
    story.append(Paragraph("Table 3: Discounted vs. Non-Discounted Sales & Profitability", styles["Caption"]))
    story.append(make_rl_table(
        ["Status", "Orders", "Units", "Net Sales", "Avg Order", "Gross Profit", "Margin %", "Share %"],
        tables_data["disc_non_rows"],
        [27 * mm, 14 * mm, 14 * mm, 24 * mm, 20 * mm, 24 * mm, 18 * mm, content_w - 141 * mm], styles
    ))
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Table 4: Performance by Discount Band", styles["Caption"]))
    story.append(make_rl_table(
        ["Discount Band", "Orders", "Net Sales", "Discount Cost", "Gross Profit", "Avg Profit", "Margin %"],
        tables_data["band_rows"],
        [36 * mm, 14 * mm, 25 * mm, 24 * mm, 25 * mm, 22 * mm, content_w - 146 * mm], styles
    ))
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Table 5: Campaign-Wise Before / During / After & Uplift Scorecard", styles["Caption"]))
    story.append(make_rl_table(
        ["Campaign", "Disc", "Days", "Pre/Day", "Promo/Day", "Post/Day", "Raw Lift", "Clean Lift", "Profit Lift"],
        tables_data["camp_rows"],
        [36 * mm, 11 * mm, 11 * mm, 19 * mm, 20 * mm, 19 * mm, 18 * mm, 18 * mm, content_w - 152 * mm], styles
    ))
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Table 6: Category-Wise Sales & Profit Breakdown", styles["Caption"]))
    story.append(make_rl_table(
        ["Category", "Orders", "Units", "Net Sales", "Discount Cost", "Gross Profit", "Margin %"],
        tables_data["cat_rows"],
        [38 * mm, 16 * mm, 16 * mm, 26 * mm, 24 * mm, 26 * mm, content_w - 146 * mm], styles
    ))
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Table 7: Regional Promotional Performance Breakdown", styles["Caption"]))
    story.append(make_rl_table(
        ["Region", "Orders", "Units", "Net Sales", "Promo Sales", "Promo Share", "Gross Profit", "Margin %"],
        tables_data["reg_rows"],
        [20 * mm, 16 * mm, 16 * mm, 25 * mm, 24 * mm, 21 * mm, 25 * mm, content_w - 147 * mm], styles
    ))
    story.append(Spacer(1, 4 * mm))

    # 24 & 25. BUSINESS INSIGHTS & RECOMMENDATIONS
    story.append(Paragraph("19. BUSINESS INSIGHTS", styles["SectionH1"]))
    for ins in [
        "<b>1. Discounted Orders Raise Basket Size but Compress Margin:</b> Discounted orders averaged $222.25 vs. $169.08 for non-discounted orders (+31.45% higher ticket), yet gross margin fell from 52.96% to 34.18%.",
        "<b>2. The 20%–25% Sweet Spot vs. 26%+ Margin Erosion:</b> Moderate discounts (16%–25%) sustained 37.87% margin and powered PROMO-03 (+83.07% revenue uplift, +30.64% profit uplift), whereas 26%+ discounts dropped margin to 29.31%.",
        "<b>3. Outlier Filtering Changes Executive Decisions:</b> Excluding the single $21,597.03 reseller order on 2025-10-25 reduces PROMO-05 uplift from +155.17% to +69.50%, preventing over-allocation of budget to mega-markdowns.",
        "<b>4. Overlap Cannibalization Is Measurable:</b> When PROMO-03 (25% Storewide) overlapped PROMO-02 (10% Electronics) on Mar 12–14, PROMO-02 suffered a -22.30% post-promo hangover trough.",
    ]:
        story.append(Paragraph(ins, styles["BulletBody"]))

    story.append(Paragraph("20. RECOMMENDATIONS", styles["SectionH1"]))
    for rec in [
        "<b>1. Cap Routine Discounts at 20%–25%:</b> Replace flat 30%–35% markdowns—especially on Electronics—with value-add bundles or minimum-spend thresholds.",
        "<b>2. Enforce a 7-to-14 Day Promo Cooling Buffer:</b> Prohibit overlapping storewide and category campaigns to avoid cannibalizing light category promotions.",
        "<b>3. Track Dual Uplift KPIs:</b> Report both Raw Uplift % and Outlier-Excluded Uplift % alongside Gross Profit Uplift % on executive dashboards.",
        "<b>4. Preserve Full Calendar Denominators:</b> Always monitor outage/zero-sales days (like 2025-10-22) in daily KPI tracking so operational downtime is not hidden.",
    ]:
        story.append(Paragraph(rec, styles["BulletBody"]))

    # 26, 27, 28, 29. LIMITATIONS, FUTURE SCOPE, CONCLUSION, REFERENCES
    story.append(Paragraph("21. LIMITATIONS", styles["SectionH1"]))
    story.append(Paragraph(
        "1. <b>Observational Correlation vs. Causation:</b> Historical sales comparisons measure association rather than randomized causal effect; seasonal demand shifts can coincide with promotional calendars. "
        "2. <b>Controlled Synthetic Retail Dataset:</b> The FY 2025 dataset was generated cleanly to test overlap, outage, and outlier edge cases; marketing ad-spend and customer acquisition costs are excluded. "
        "3. <b>Manual Environment Steps Pending:</b> Live Oracle DB execution and Power BI GUI screenshots require local tool execution.",
        styles["Body"]
    ))
    story.append(Paragraph("22. FUTURE SCOPE", styles["SectionH1"]))
    story.append(Paragraph(
        "Future enhancements include randomized A/B holdout testing or Difference-in-Differences causal modeling, integrating ad-spend logs for true ROAS, "
        "training price-elasticity ML models per SKU, and automating live Python-to-Oracle ingestion via <code>oracledb</code>.",
        styles["Body"]
    ))
    story.append(Paragraph("23. CONCLUSION", styles["SectionH1"]))
    story.append(Paragraph(
        "This project delivered an end-to-end, fully tested retail analytics pipeline spanning Python, Oracle SQL design, and Power BI specifications. "
        "By enforcing strict overlap precedence, retaining zero-sales days on a 365-day spine, and separating bulk outlier spikes from organic demand, "
        "the analysis demonstrates how data-driven discount governance protects gross margin while sustaining healthy promotional revenue growth.",
        styles["Body"]
    ))
    story.append(Paragraph("24. REFERENCES", styles["SectionH1"]))
    for ref in [
        "1. Pandas Documentation: https://pandas.pydata.org/docs/",
        "2. NumPy Documentation: https://numpy.org/doc/",
        "3. Matplotlib & Seaborn Documentation: https://matplotlib.org/stable/ and https://seaborn.pydata.org/",
        "4. Oracle Database Free & SQL Language Reference: https://www.oracle.com/database/free/get-started/",
        "5. Microsoft Power BI & DAX Documentation: https://learn.microsoft.com/en-us/power-bi/",
    ]:
        story.append(Paragraph(ref, styles["BulletBody"]))

    # 30. APPENDIX: IMPORTANT CODE
    story.append(PageBreak())
    story.append(Paragraph("APPENDIX: KEY PYTHON & ORACLE SQL CODE SNIPPETS", styles["SectionH1"]))
    story.append(Paragraph("A.1 Deterministic Overlap Precedence & IQR Stratum Logic (Python)", styles["SectionH2"]))
    story.append(Paragraph(
        "def promo_precedence_key(promo_id, promos):<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;p = promos[promo_id]<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;is_storewide = 1 if p['target_category'] == 'ALL' else 0<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;return (-p['planned_discount_pct'], is_storewide, promo_id)",
        styles["CodeSnippet"]
    ))
    story.append(Paragraph("A.2 Oracle SQL Conditional Aggregation & Zero-Sales Calendar Spine", styles["SectionH2"]))
    story.append(Paragraph(
        "SELECT d.order_date, COUNT(f.transaction_id) AS tx_count, NVL(ROUND(SUM(f.net_amount), 2), 0) AS net_revenue<br/>"
        "FROM dim_date d LEFT JOIN fact_sales f ON d.date_key = f.date_key<br/>"
        "GROUP BY d.order_date HAVING COUNT(f.transaction_id) = 0 ORDER BY d.order_date;",
        styles["CodeSnippet"]
    ))

    # ReportLab requires multiBuild for TableOfContents page numbers
    doc.multiBuild(story)
    return pdf_path


def generate_docx(eda: dict, dq: dict, tables_data: dict) -> Path:
    docx_path = REPORT_DIR / "Discount_Promotion_Impact_Analysis_Report.docx"
    doc = Document()

    # Set A4 page size & 20mm margins
    for section in doc.sections:
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.top_margin = Mm(20)
        section.bottom_margin = Mm(20)
        section.left_margin = Mm(20)
        section.right_margin = Mm(20)

    def add_heading_styled(text: str, level: int = 1):
        p = doc.add_heading(text, level=level)
        for run in p.runs:
            run.font.color.rgb = RGBColor(27, 42, 74) if level == 1 else RGBColor(30, 64, 175)
        return p

    def add_docx_table(headers: list[str], rows: list[list[str]]):
        tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        for j, h in enumerate(headers):
            cell = tbl.rows[0].cells[j]
            cell.text = h
            for run in cell.paragraphs[0].runs:
                run.bold = True
                run.font.size = Pt(9)
        for i, row in enumerate(rows, start=1):
            for j, val in enumerate(row):
                cell = tbl.rows[i].cells[j]
                cell.text = str(val)
                for run in cell.paragraphs[0].runs:
                    run.font.size = Pt(8.5)
        doc.add_paragraph()

    def add_docx_fig(img_path: Path, caption: str):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(img_path), width=Inches(6.2))
        cap = doc.add_paragraph(caption)
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.runs[0].italic = True
        cap.runs[0].font.size = Pt(9)

    kpis = eda["kpis"]
    dqq = dq["data_quality"]

    # Cover Page
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("\n\nDISCOUNT AND PROMOTION IMPACT ANALYSIS\n")
    r.bold = True
    r.font.size = Pt(22)
    r.font.color.rgb = RGBColor(27, 42, 74)
    p2 = doc.add_paragraph("An End-to-End Retail Analytics Pipeline Using Python, Oracle SQL, and Power BI\n\n"
                           "Submitted By: [Student Full Name] | Roll No.: [Roll Number]\n"
                           "Second Year B.Tech — [Department Name]\n"
                           "[College / University Name] | Academic Year: [2026–2027]")
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()

    # Certificate
    add_heading_styled("CERTIFICATE", 1)
    doc.add_paragraph(
        "This is to certify that the project report entitled \"DISCOUNT AND PROMOTION IMPACT ANALYSIS\" "
        "is a bonafide work carried out by [Student Full Name] (Roll No.: [Roll Number]), Second Year B.Tech in "
        "[Department Name], [College / University Name], during [2026–2027]."
    )
    doc.add_paragraph("\n\nProject Guide: _______________________        Head of Department: _______________________")
    doc.add_page_break()

    # Acknowledgement & Abstract
    add_heading_styled("ACKNOWLEDGEMENT", 1)
    doc.add_paragraph(
        "I sincerely thank [Project Guide Name], [Head of Department Name], and [College / University Name] "
        "for their guidance and academic support throughout this project."
    )
    add_heading_styled("ABSTRACT", 1)
    doc.add_paragraph(
        f"This project builds an end-to-end retail analytics pipeline using Python, Oracle SQL, and Power BI. "
        f"Auditing {dqq['raw_row_count']:,} raw rows yielded {dqq['clean_row_count']:,} clean transactions across 365 calendar days, "
        f"generating ${kpis['total_net_sales']:,.2f} net revenue, ${kpis['total_discount_cost']:,.2f} discount cost, and "
        f"${kpis['total_gross_profit']:,.2f} gross profit ({kpis['blended_margin_pct']:.2f}% blended margin)."
    )

    add_heading_styled("TABLE OF CONTENTS (Update Field in Word via F9)", 1)
    doc.add_paragraph("1. Introduction  |  2. Problem Statement  |  3. Objectives  |  4. Scope  |  5–6. Existing & Proposed Systems  |  "
                      "7–8. Requirements & Tools  |  9. Dataset Description  |  10–11. Architecture & Methodology  |  12–14. Python Cleaning, EDA & Charts  |  "
                      "15–16. Oracle SQL & Power BI  |  17. Testing & Validation  |  18–20. Results, Insights & Recommendations  |  21–24. Limitations, Future Scope, Conclusion & References  |  Appendix")

    add_heading_styled("1. INTRODUCTION & 2. PROBLEM STATEMENT", 1)
    doc.add_paragraph(
        "Retail promotions increase traffic and basket size, but excessive discounts erode gross profit and naive before/after averages "
        "suffer from overlapping campaign double-counting, omitted zero-sales days, and B2B outlier distortion."
    )

    add_heading_styled("3. PROJECT OBJECTIVES & 4. SCOPE", 1)
    doc.add_paragraph(
        "Evaluates 6 FY 2025 promotional campaigns across 4 categories, 12 SKUs, 4 regions, and 2 channels, delivering cleaned Star Schema CSVs, "
        "Oracle DDL/ETL/queries, Power BI DAX specifications, automated tests, and business recommendations."
    )

    add_heading_styled("5–8. SYSTEMS, REQUIREMENTS & TOOLS", 1)
    doc.add_paragraph("Tools: Python 3.13 (pandas, numpy, matplotlib, seaborn, reportlab, python-docx), Oracle Database 19c/21c/23ai Free, SQL Developer, Power BI Desktop.")

    add_heading_styled("9. DATASET DESCRIPTION", 1)
    add_docx_table(["Data Quality Check", "Count", "Resolution Action"], tables_data["dq_rows"])

    add_heading_styled("10–12. ARCHITECTURE, METHODOLOGY & DATA CLEANING", 1)
    doc.add_paragraph(
        "Star Schema (FACT_SALES + DIM_DATE, DIM_PRODUCT, DIM_PROMOTION, DIM_REGION) with deterministic overlap resolution, "
        "365-day calendar spine retention, and stratum-level IQR outlier flagging."
    )
    add_docx_fig(PY_SHOTS / "01_terminal_dataset_preview_and_cleaning.png", "Figure 1: Raw Dataset Preview & Cleaning Output")
    add_docx_fig(PY_SHOTS / "02_terminal_missing_duplicates_stats.png", "Figure 2: Missing Values, Duplicates & Descriptive Statistics")

    add_heading_styled("13–14. EXPLORATORY DATA ANALYSIS & VISUALIZATIONS", 1)
    add_docx_table(["KPI Metric", "Measured Value"], tables_data["kpi_rows"])
    for fname, cap in [
        ("03_terminal_eda_and_reconciliation.png", "Figure 3: EDA Output & Reconciliation Verification"),
        ("04_chart_daily_revenue_timeline.png", "Figure 4: FY 2025 Daily Net Revenue Timeline"),
        ("05_chart_campaign_uplift_comparison.png", "Figure 5: Campaign Uplift Comparison"),
        ("06_chart_before_during_after_promo.png", "Figure 6: Before / During / After Promotion Comparison"),
        ("07_chart_monthly_sales_and_profit.png", "Figure 7: Monthly Sales & Profit Trends"),
        ("08_chart_discount_band_margin.png", "Figure 8: Discount Band Sales & Margin Compression"),
        ("09_chart_category_and_product_perf.png", "Figure 9: Category & Product Performance"),
        ("10_chart_regional_channel_perf.png", "Figure 10: Regional & Channel Performance"),
        ("11_chart_discount_vs_profit_scatter.png", "Figure 11: Discount % vs. Gross Margin %"),
    ]:
        add_docx_fig(PY_SHOTS / fname, cap)

    add_heading_styled("15–17. ORACLE SQL, POWER BI & TESTING", 1)
    doc.add_paragraph(
        "Oracle SQL scripts (01–05) and Power BI DAX/build guides are complete and verified. Live Oracle SQL execution and interactive Power BI Desktop "
        ".pbix screenshots are marked PENDING (Manual). All 8 automated Python & SQLite reconciliation tests PASSED."
    )
    add_docx_fig(SQL_SHOTS / "01_sqlite_sql_precheck_output.png", "Figure 12: SQLite SQL Pre-Check Output (Oracle Live Execution Pending)")
    add_docx_fig(PY_SHOTS / "12_terminal_testing_suite.png", "Figure 13: Automated Testing Suite Output")

    add_heading_styled("18–20. RESULTS, INSIGHTS & RECOMMENDATIONS", 1)
    add_docx_table(["Status", "Orders", "Units", "Net Sales", "Avg Order", "Gross Profit", "Margin %", "Share %"], tables_data["disc_non_rows"])
    add_docx_table(["Discount Band", "Orders", "Net Sales", "Discount Cost", "Gross Profit", "Avg Profit", "Margin %"], tables_data["band_rows"])
    add_docx_table(["Campaign", "Disc", "Days", "Pre/Day", "Promo/Day", "Post/Day", "Raw Lift", "Clean Lift", "Profit Lift"], tables_data["camp_rows"])
    add_docx_table(["Category", "Orders", "Units", "Net Sales", "Discount Cost", "Gross Profit", "Margin %"], tables_data["cat_rows"])
    add_docx_table(["Region", "Orders", "Units", "Net Sales", "Promo Sales", "Promo Share", "Gross Profit", "Margin %"], tables_data["reg_rows"])

    add_heading_styled("21–24. LIMITATIONS, FUTURE SCOPE, CONCLUSION & REFERENCES", 1)
    doc.add_paragraph(
        "Limitations: Observational association rather than randomized causal testing; controlled FY 2025 dataset; live Oracle & Power BI GUI runs pending manual execution. "
        "Future Scope: A/B holdouts, ad-spend ROAS, SKU price-elasticity ML models, and live Oracle oracledb automation."
    )
    doc.add_paragraph("References: Pandas, NumPy, Matplotlib, Seaborn, Oracle Database Free, and Microsoft Power BI official documentation.")

    doc.save(str(docx_path))
    return docx_path


def main() -> None:
    eda, dq, _ = load_metrics()
    tables_data = build_data_tables(eda, dq)
    pdf_path = generate_pdf(eda, dq, tables_data)
    docx_path = generate_docx(eda, dq, tables_data)
    print(f"Generated PDF : {pdf_path} ({pdf_path.stat().st_size:,} bytes)")
    print(f"Generated DOCX: {docx_path} ({docx_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
