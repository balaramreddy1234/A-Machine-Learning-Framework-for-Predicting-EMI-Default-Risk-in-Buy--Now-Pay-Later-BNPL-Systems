import io
import json
import logging
import math
import os
import warnings
from datetime import datetime
from xml.sax.saxutils import escape as xml_escape

import matplotlib
matplotlib.use("Agg")  # Essential for headless/cloud environments
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Circle

import numpy as np
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
warnings.filterwarnings("ignore", message=r"findfont: Font family .* not found.")

# ============================================================================
# CORPORATE NAVY & WHITE BANKING PALETTE
# ============================================================================
NAVY = "#0F2744"
NAVY_MID = "#1E3A5F"
SLATE_BLUE = "#2C5282"
SURFACE = "#F4F7FB"
SURFACE_ALT = "#F8FAFC"
BORDER = "#D6E0EC"
BORDER_LIGHT = "#E2E8F0"
TEXT_DARK = "#0F172A"
TEXT_BODY = "#334155"
TEXT_MUTED = "#64748B"

LOW_HEX = "#059669"
LOW_TEXT = "#065F46"
LOW_BG = "#ECFDF5"
LOW_BORDER = "#A7F3D0"

MED_HEX = "#D97706"
MED_TEXT = "#92400E"
MED_BG = "#FFFBEB"
MED_BORDER = "#FCD34D"

HIGH_HEX = "#DC2626"
HIGH_TEXT = "#991B1B"
HIGH_BG = "#FEF2F2"
HIGH_BORDER = "#FCA5A5"

INFO_HEX = "#2563EB"
INFO_BG = "#EFF6FF"

PAGE_W, PAGE_H = A4
MARGIN_X = 34
TOP_MARGIN = 62
BOTTOM_MARGIN = 46
CONTENT_W = PAGE_W - (2 * MARGIN_X)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(BASE_DIR)
MODEL_METADATA_PATH = os.path.join(BACKEND_DIR, "models", "model_metadata.json")
FEATURE_COLUMNS_PATH = os.path.join(BACKEND_DIR, "models", "feature_columns.json")


def _load_json(path, fallback):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, type(fallback)) else fallback
    except Exception:
        return fallback


MODEL_METADATA = _load_json(MODEL_METADATA_PATH, {})
FEATURE_COLUMNS = _load_json(
    FEATURE_COLUMNS_PATH,
    ["income", "loan", "emi", "tenure", "ontime", "delays", "credit", "emi_income_ratio", "delay_ratio"],
)


# ============================================================================
# FONT SETUP — FULL UTF-8 SUPPORT (INCLUDING INDIAN RUPEE SYMBOL ₹)
# ============================================================================
def setup_fonts():
    possible_fonts = [
        ("DejaVu", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
        ("DejaVuAlt", "DejaVuSans.ttf", "DejaVu-Bold.ttf"),
        ("Nirmala", "Nirmala.ttf", "NirmalaB.ttf"),
        ("SegoeUI", "segoeui.ttf", "segoeuib.ttf"),
    ]
    search_dirs = [
        BASE_DIR,
        os.path.join(os.path.expanduser("~"), "AppData", "Local", "Microsoft", "Windows", "Fonts"),
        os.path.join(os.environ.get("SYSTEMROOT", "C:\\Windows"), "Fonts"),
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype",
        "/usr/share/fonts",
        "/Library/Fonts",
    ]

    def find_path(fname):
        for d in search_dirs:
            if d and os.path.isdir(d):
                candidate = os.path.join(d, fname)
                if os.path.exists(candidate):
                    return candidate
        return None

    for face, reg_name, bold_name in possible_fonts:
        reg_path = find_path(reg_name)
        bold_path = find_path(bold_name)
        if reg_path and bold_path:
            try:
                pdfmetrics.registerFont(TTFont(face, reg_path))
                pdfmetrics.registerFont(TTFont(f"{face}-Bold", bold_path))
                pdfmetrics.registerFontFamily(
                    face, normal=face, bold=f"{face}-Bold", italic=face, boldItalic=f"{face}-Bold"
                )
                matplotlib.rcParams["font.family"] = "DejaVu Sans"
                matplotlib.rcParams["font.sans-serif"] = ["DejaVu Sans"]
                return face, f"{face}-Bold"
            except Exception:
                continue

    matplotlib.rcParams["font.family"] = "DejaVu Sans"
    matplotlib.rcParams["font.sans-serif"] = ["DejaVu Sans"]
    return "Helvetica", "Helvetica-Bold"


MAIN_FONT, BOLD_FONT = setup_fonts()


# ============================================================================
# FORMATTING & RISK CLASSIFICATION HELPERS
# ============================================================================
def _safe_float(val, default=None):
    if val is None:
        return default
    try:
        cleaned = str(val).replace("₹", "").replace(",", "").replace("Rs.", "").replace("INR", "").strip()
        if cleaned == "" or cleaned.lower() == "nan":
            return default
        num = float(cleaned)
        return num if math.isfinite(num) else default
    except Exception:
        return default


def _safe_text(val, fallback="N/A"):
    if val is None:
        return fallback
    text = str(val).strip()
    if text == "" or text.lower() == "nan":
        return fallback
    return xml_escape(text)


def format_indian_number(value, decimals=0):
    """Formats number using Indian numbering system (e.g., 12,34,567)."""
    num = _safe_float(value, 0.0)
    sign = "-" if num < 0 else ""
    num = abs(num)
    if decimals > 0:
        int_part, dec_part = f"{num:.{decimals}f}".split(".")
    else:
        int_part, dec_part = f"{round(num):.0f}", ""

    if len(int_part) > 3:
        last3 = int_part[-3:]
        rest = int_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ",".join(groups) + "," + last3
    else:
        formatted = int_part

    return f"{sign}{formatted}.{dec_part}" if decimals > 0 else f"{sign}{formatted}"


def format_rupee(value):
    num = _safe_float(value, None)
    if num is None:
        return "N/A"
    decimals = 0 if abs(num - round(num)) < 0.005 else 2
    sym = "₹" if MAIN_FONT != "Helvetica" else "INR "
    return f"{sym}{format_indian_number(num, decimals=decimals)}"


def format_pct(value, decimals=1):
    num = _safe_float(value, None)
    if num is None:
        return "N/A"
    return f"{num:.{decimals}f}%"


def normalize_risk_label(risk_raw, prob=None):
    """Normalizes risk label so duplicate 'RISK RISK' never happens."""
    txt = str(risk_raw or "").strip().upper()
    if "HIGH" in txt:
        return "HIGH"
    if "MED" in txt:
        return "MEDIUM"
    if "LOW" in txt:
        return "LOW"
    if prob is not None:
        if prob >= 0.70:
            return "HIGH"
        if prob >= 0.30:
            return "MEDIUM"
    return "LOW"


def ml_tier_from_prob(prob):
    if prob >= 0.70:
        return "HIGH"
    if prob >= 0.30:
        return "MEDIUM"
    return "LOW"


def risk_palette(tier):
    if tier == "HIGH":
        return {
            "label": "HIGH RISK",
            "short": "HIGH",
            "decision": "DECLINE / HOLD",
            "decision_sub": "Escalate to Senior Underwriting",
            "color": HIGH_HEX,
            "text": HIGH_TEXT,
            "bg": HIGH_BG,
            "border": HIGH_BORDER,
        }
    if tier == "MEDIUM":
        return {
            "label": "MEDIUM RISK",
            "short": "MEDIUM",
            "decision": "MANUAL REVIEW",
            "decision_sub": "Conditional Approval / Monitor",
            "color": MED_HEX,
            "text": MED_TEXT,
            "bg": MED_BG,
            "border": MED_BORDER,
        }
    return {
        "label": "LOW RISK",
        "short": "LOW",
        "decision": "APPROVED",
        "decision_sub": "Eligible Under Standard Terms",
        "color": LOW_HEX,
        "text": LOW_TEXT,
        "bg": LOW_BG,
        "border": LOW_BORDER,
    }


def detect_policy_override(ml_tier, final_tier, emi_ratio, credit, ontime, delays):
    """Distinguishes rule-based policy overrides from pure ML predictions."""
    if ml_tier == final_tier:
        return None
    reasons = []
    if emi_ratio > 60.0 and credit is not None and credit < 600:
        reasons.append(f"EMI-to-income ratio ({emi_ratio:.1f}%) exceeds 60% with credit score ({int(credit)}) below 600")
    if ontime is not None and delays is not None and ontime == 0 and delays >= 6:
        reasons.append(f"Zero on-time payments with {int(delays)} delayed payments")
    if reasons:
        return "Rule-based override applied: " + "; ".join(reasons) + "."
    return f"Final classification ({final_tier} RISK) differs from pure ML probability band ({ml_tier} RISK) due to underwriting policy rules."


def _styles():
    base = getSampleStyleSheet()
    return {
        "sec": ParagraphStyle(
            "SecHead", parent=base["Heading2"], fontName=BOLD_FONT, fontSize=10.5,
            leading=13, textColor=colors.HexColor(NAVY), spaceBefore=0, spaceAfter=3,
        ),
        "body": ParagraphStyle(
            "BodyTxt", parent=base["BodyText"], fontName=MAIN_FONT, fontSize=8.3,
            leading=11.6, textColor=colors.HexColor(TEXT_BODY),
        ),
        "body_sm": ParagraphStyle(
            "BodySm", parent=base["BodyText"], fontName=MAIN_FONT, fontSize=7.4,
            leading=9.8, textColor=colors.HexColor(TEXT_MUTED),
        ),
        "bold": ParagraphStyle(
            "BoldTxt", parent=base["BodyText"], fontName=BOLD_FONT, fontSize=8.3,
            leading=11.4, textColor=colors.HexColor(TEXT_DARK),
        ),
        "th": ParagraphStyle(
            "TblHdr", fontName=BOLD_FONT, fontSize=7.6, leading=9.8,
            textColor=colors.white, alignment=TA_LEFT,
        ),
        "th_c": ParagraphStyle(
            "TblHdrC", fontName=BOLD_FONT, fontSize=7.6, leading=9.8,
            textColor=colors.white, alignment=TA_CENTER,
        ),
        "th_r": ParagraphStyle(
            "TblHdrR", fontName=BOLD_FONT, fontSize=7.6, leading=9.8,
            textColor=colors.white, alignment=TA_RIGHT,
        ),
        "td": ParagraphStyle(
            "TblCell", fontName=MAIN_FONT, fontSize=7.5, leading=9.8,
            textColor=colors.HexColor(TEXT_DARK), alignment=TA_LEFT,
        ),
        "td_c": ParagraphStyle(
            "TblCellC", fontName=MAIN_FONT, fontSize=7.5, leading=9.8,
            textColor=colors.HexColor(TEXT_DARK), alignment=TA_CENTER,
        ),
        "td_r": ParagraphStyle(
            "TblCellR", fontName=MAIN_FONT, fontSize=7.5, leading=9.8,
            textColor=colors.HexColor(TEXT_DARK), alignment=TA_RIGHT,
        ),
        "td_b": ParagraphStyle(
            "TblCellB", fontName=BOLD_FONT, fontSize=7.5, leading=9.8,
            textColor=colors.HexColor(TEXT_DARK), alignment=TA_LEFT,
        ),
        "td_bc": ParagraphStyle(
            "TblCellBC", fontName=BOLD_FONT, fontSize=7.5, leading=9.8,
            textColor=colors.HexColor(TEXT_DARK), alignment=TA_CENTER,
        ),
        "kpi_val": ParagraphStyle(
            "KpiVal", fontName=BOLD_FONT, fontSize=14.5, leading=17,
            textColor=colors.HexColor(NAVY), alignment=TA_LEFT,
        ),
        "kpi_lbl": ParagraphStyle(
            "KpiLbl", fontName=BOLD_FONT, fontSize=7.0, leading=9,
            textColor=colors.HexColor(TEXT_MUTED), alignment=TA_LEFT,
        ),
        "kpi_sub": ParagraphStyle(
            "KpiSub", fontName=MAIN_FONT, fontSize=6.8, leading=8.5,
            textColor=colors.HexColor(TEXT_MUTED), alignment=TA_LEFT,
        ),
        "card_label": ParagraphStyle(
            "CardLbl", fontName=BOLD_FONT, fontSize=7.2, leading=9,
            textColor=colors.HexColor(SLATE_BLUE),
        ),
        "badge_lg": ParagraphStyle(
            "BadgeLg", fontName=BOLD_FONT, fontSize=11.5, leading=14,
            alignment=TA_LEFT,
        ),
    }


def _section_heading(title, styles):
    bar = Table(
        [[Paragraph(xml_escape(title), styles["sec"])]],
        colWidths=[CONTENT_W],
    )
    bar.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LINEBELOW", (0, 0), (-1, 0), 1.0, colors.HexColor(NAVY)),
    ]))
    return bar


# ============================================================================
# PAGE HEADER, FOOTER & DYNAMIC PAGE NUMBERING
# ============================================================================
def build_page_header(c, doc, report_id, subtitle="Credit Risk Assessment Report"):
    c.saveState()
    # Navy top band
    c.setFillColor(colors.HexColor(NAVY))
    c.rect(0, PAGE_H - 48, PAGE_W, 48, fill=1, stroke=0)
    # Thin accent strip beneath band
    c.setFillColor(colors.HexColor("#0D9488"))
    c.rect(0, PAGE_H - 50, PAGE_W, 2, fill=1, stroke=0)

    # Geometric Shield Mark
    c.setFillColor(colors.HexColor("#0D9488"))
    c.roundRect(MARGIN_X, PAGE_H - 36, 22, 22, 4, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont(BOLD_FONT, 10)
    c.drawCentredString(MARGIN_X + 11, PAGE_H - 29, "B")

    # Brand Title & Subtitle
    c.setFont(BOLD_FONT, 11.2)
    c.setFillColor(colors.white)
    c.drawString(MARGIN_X + 30, PAGE_H - 24, "BNPL EMI Default Risk Assessment System")

    c.setFont(MAIN_FONT, 7.6)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawString(MARGIN_X + 30, PAGE_H - 36, subtitle)

    # Right Metadata
    date_text = datetime.now().strftime("%d %b %Y, %I:%M %p")
    c.setFont(BOLD_FONT, 7.5)
    c.setFillColor(colors.white)
    c.drawRightString(PAGE_W - MARGIN_X, PAGE_H - 23, f"Report ID: {report_id or 'N/A'}")
    c.setFont(MAIN_FONT, 7.2)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.drawRightString(PAGE_W - MARGIN_X, PAGE_H - 35, f"Generated: {date_text}")
    c.restoreState()


def build_footer(c, page_num, total_pages):
    c.saveState()
    c.setStrokeColor(colors.HexColor(BORDER))
    c.setLineWidth(0.6)
    c.line(MARGIN_X, 34, PAGE_W - MARGIN_X, 34)

    c.setFont(MAIN_FONT, 6.9)
    c.setFillColor(colors.HexColor(TEXT_MUTED))
    c.drawString(
        MARGIN_X,
        22,
        "CONFIDENTIAL  |  BNPL Strategic Risk Engine  |  For Credit Risk Evaluation & Internal Review",
    )
    c.setFont(BOLD_FONT, 7.1)
    c.setFillColor(colors.HexColor(NAVY_MID))
    c.drawRightString(PAGE_W - MARGIN_X, 22, f"Page {page_num} of {total_pages}")
    c.restoreState()


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            build_footer(self, self._pageNumber, num_pages)
            super().showPage()
        super().save()


# ============================================================================
# MATPLOTLIB CHARTS (PRINT-READY, 180 DPI, NO CLIPPING)
# ============================================================================
def _fig_to_image(fig, width_pt, height_pt):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180, bbox_inches="tight", facecolor="white", pad_inches=0.06)
    plt.close(fig)
    buf.seek(0)
    return Image(buf, width=width_pt, height=height_pt)


def _draw_individual_analytics_chart(prob, emi_ratio, tier_pal):
    """Side-by-side: (Left) Semi-circular Risk Probability Gauge; (Right) Debt Burden Comparison."""
    fig = plt.figure(figsize=(7.6, 1.84), facecolor="white")
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 1.15], wspace=0.28)

    # --- Left: Semi-Circular Risk Gauge ---
    ax1 = fig.add_subplot(gs[0])
    ax1.set_aspect("equal")
    ax1.axis("off")
    ax1.set_xlim(-1.25, 1.25)
    ax1.set_ylim(-0.38, 1.20)

    # Segmented arc matching risk thresholds (0-30 Green, 30-70 Amber, 70-100 Red)
    bands = [
        (126, 180, LOW_HEX),    # 0% to 30%
        (54, 126, MED_HEX),     # 30% to 70%
        (0, 54, HIGH_HEX),      # 70% to 100%
    ]
    for theta1, theta2, col in bands:
        wedge = Wedge((0, 0), 1.0, theta1, theta2, width=0.23, facecolor=col, edgecolor="white", linewidth=1.8)
        ax1.add_patch(wedge)

    pct = max(0.0, min(100.0, prob * 100.0))
    angle_deg = 180.0 - (pct / 100.0) * 180.0
    angle_rad = math.radians(angle_deg)

    # Needle pointer
    nx = 0.70 * math.cos(angle_rad)
    ny = 0.70 * math.sin(angle_rad)
    ax1.plot([0, nx], [0, ny], color=NAVY, linewidth=2.3, solid_capstyle="round", zorder=5)
    ax1.add_patch(Circle((0, 0), 0.06, facecolor=NAVY, edgecolor="white", linewidth=1.5, zorder=6))

    # Threshold labels
    ax1.text(-1.04, -0.05, "0%", fontsize=6.8, color=TEXT_MUTED, ha="center", va="top")
    ax1.text(-0.62, 0.91, "30%", fontsize=6.6, color=TEXT_MUTED, ha="center", va="bottom")
    ax1.text(0.62, 0.91, "70%", fontsize=6.6, color=TEXT_MUTED, ha="center", va="bottom")
    ax1.text(1.04, -0.05, "100%", fontsize=6.8, color=TEXT_MUTED, ha="center", va="top")

    # Center percentage readout (clean spacing below pivot)
    ax1.text(0, -0.18, f"{pct:.1f}%", fontsize=13.5, fontweight="bold", color=tier_pal["color"], ha="center", va="center")
    ax1.text(0, -0.33, "ML Default Probability", fontsize=6.9, color=TEXT_MUTED, ha="center", va="center")
    ax1.set_title("Risk Probability Gauge", fontsize=9.0, fontweight="bold", color=NAVY, pad=2)

    # --- Right: Debt Burden Comparison Chart ---
    ax2 = fig.add_subplot(gs[1])
    ax2.set_facecolor("white")

    labels = ["Applicant\nEMI/Income", "Safe Target\n(35%)", "Policy Limit\n(50%)", "High-Risk\nGuardrail (60%)"]
    values = [emi_ratio, 35.0, 50.0, 60.0]
    bar_colors = [
        HIGH_HEX if emi_ratio > 50 else (MED_HEX if emi_ratio > 35 else LOW_HEX),
        "#94A3B8",
        "#64748B",
        NAVY_MID,
    ]
    bars = ax2.bar(labels, values, color=bar_colors, width=0.50, edgecolor="none", zorder=3)
    ymax = max(76.0, emi_ratio * 1.25 + 8.0)
    ax2.set_ylim(0, ymax)
    ax2.yaxis.grid(True, linestyle="--", alpha=0.45, color="#CBD5E1", zorder=0)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_color("#CBD5E1")
    ax2.spines["bottom"].set_color("#CBD5E1")
    ax2.tick_params(axis="x", labelsize=6.7, colors=TEXT_BODY)
    ax2.tick_params(axis="y", labelsize=7.0, colors=TEXT_MUTED)
    ax2.set_ylabel("Ratio (%)", fontsize=7.2, color=TEXT_MUTED)
    ax2.set_title("EMI-to-Income Burden Benchmark", fontsize=9.0, fontweight="bold", color=NAVY, pad=6)

    for bar, v in zip(bars, values):
        ax2.text(
            bar.get_x() + bar.get_width() / 2.0,
            v + ymax * 0.025,
            f"{v:.1f}%",
            ha="center",
            va="bottom",
            fontsize=7.0,
            fontweight="bold",
            color=TEXT_DARK,
        )

    fig.subplots_adjust(left=0.03, right=0.98, top=0.86, bottom=0.20)
    return _fig_to_image(fig, CONTENT_W, CONTENT_W * (1.84 / 7.6))


def _draw_batch_charts(low, medium, high, members):
    """Side-by-side: (Left) Risk Distribution Donut; (Right) Customer Risk Probability Bar Chart."""
    fig = plt.figure(figsize=(7.6, 2.75), facecolor="white")
    gs = fig.add_gridspec(1, 2, width_ratios=[0.92, 1.38], wspace=0.34)

    # --- Left: Donut Chart ---
    ax1 = fig.add_subplot(gs[0])
    total = low + medium + high
    vals = []
    cols = []
    leg_labels = []
    for lbl, v, c in [("Low Risk", low, LOW_HEX), ("Medium Risk", medium, MED_HEX), ("High Risk", high, HIGH_HEX)]:
        if v > 0:
            vals.append(v)
            cols.append(c)
            pct = (v / total * 100.0) if total else 0.0
            leg_labels.append(f"{lbl}: {v} ({pct:.0f}%)")

    if total == 0:
        ax1.pie([1], colors=["#E2E8F0"], wedgeprops=dict(width=0.36, edgecolor="white"))
        ax1.text(0, 0, "0\nProfiles", ha="center", va="center", fontsize=10, fontweight="bold", color=TEXT_MUTED)
    else:
        wedges, _ = ax1.pie(
            vals,
            colors=cols,
            startangle=90,
            counterclock=False,
            wedgeprops=dict(width=0.38, edgecolor="white", linewidth=2),
        )
        ax1.text(0, 0.05, str(total), ha="center", va="center", fontsize=15, fontweight="bold", color=NAVY)
        ax1.text(0, -0.17, "Applicants", ha="center", va="center", fontsize=7.2, color=TEXT_MUTED)
        ax1.legend(
            wedges, leg_labels, loc="lower center", bbox_to_anchor=(0.5, -0.22),
            frameon=False, fontsize=7.0, ncol=1,
        )
    ax1.set_title("Risk Distribution", fontsize=9.2, fontweight="bold", color=NAVY, pad=4)

    # --- Right: Customer Risk Probability Bar Chart (sorted high -> low, top 12 if large) ---
    ax2 = fig.add_subplot(gs[1])
    ax2.set_facecolor("white")

    sorted_members = sorted(members, key=lambda x: float(x.get("probability", 0.0)), reverse=True)
    shown = sorted_members[:12]
    is_capped = len(sorted_members) > 12

    if not shown:
        ax2.text(0.5, 0.5, "No applicant data available", ha="center", va="center", fontsize=8, color=TEXT_MUTED)
        ax2.axis("off")
    else:
        raw_names = [str(m.get("name") or f"Member {i+1}").strip() for i, m in enumerate(shown)]
        # Keep readable labels on Y-axis without overflowing figure bounds
        disp_names = [n if len(n) <= 22 else n[:20] + "…" for n in raw_names][::-1]
        probs = [max(0.0, min(100.0, float(m.get("probability", 0.0)) * 100.0)) for m in shown][::-1]
        tiers = [normalize_risk_label(m.get("risk"), float(m.get("probability", 0.0))) for m in shown][::-1]
        bcolors = [HIGH_HEX if t == "HIGH" else (MED_HEX if t == "MEDIUM" else LOW_HEX) for t in tiers]

        y_pos = np.arange(len(disp_names))
        bars = ax2.barh(y_pos, probs, color=bcolors, height=0.62, zorder=3)
        ax2.axvline(30, color=LOW_HEX, linestyle="--", linewidth=0.9, alpha=0.65, zorder=2)
        ax2.axvline(70, color=HIGH_HEX, linestyle="--", linewidth=0.9, alpha=0.65, zorder=2)
        ax2.set_yticks(y_pos)
        ax2.set_yticklabels(disp_names, fontsize=6.8, color=TEXT_DARK)
        ax2.set_xlim(0, 108)
        ax2.set_xlabel("Default Probability (%)", fontsize=7.4, color=TEXT_MUTED)
        ax2.xaxis.grid(True, linestyle=":", alpha=0.5, color="#CBD5E1", zorder=0)
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)
        ax2.spines["left"].set_color("#CBD5E1")
        ax2.spines["bottom"].set_color("#CBD5E1")
        ax2.tick_params(axis="x", labelsize=7.0, colors=TEXT_MUTED)

        for bar, p in zip(bars, probs):
            ax2.text(p + 1.5, bar.get_y() + bar.get_height() / 2.0, f"{p:.1f}%", va="center", ha="left", fontsize=6.5, fontweight="bold", color=TEXT_DARK)

        title = "Customer Risk Probability (Top 12 Highest)" if is_capped else "Customer Risk Probability"
        ax2.set_title(title, fontsize=9.2, fontweight="bold", color=NAVY, pad=6)

    fig.subplots_adjust(left=0.02, right=0.98, top=0.88, bottom=0.20)
    return _fig_to_image(fig, CONTENT_W, CONTENT_W * (2.75 / 7.6))


# ============================================================================
# EVIDENCE-BASED RISK FACTORS & RECOMMENDATIONS (NO UNSUPPORTED CLAIMS)
# ============================================================================
def _build_factor_rows(income, loan, emi, tenure, ontime, delays, credit, emi_ratio, delay_ratio, capacity_ratio):
    rows = []

    # 1. EMI-to-Income Ratio
    if income is None or income <= 0 or emi is None:
        rows.append(("EMI-to-Income Ratio", "N/A", "Insufficient income/EMI input provided.", "INFO"))
    elif emi_ratio > 60:
        rows.append(("EMI-to-Income Ratio", f"{emi_ratio:.1f}%", "Very high installment burden; exceeds the 60% high-risk policy guardrail.", "HIGH"))
    elif emi_ratio > 50:
        rows.append(("EMI-to-Income Ratio", f"{emi_ratio:.1f}%", "Above the 50% affordability threshold, increasing cash-flow pressure.", "HIGH"))
    elif emi_ratio > 35:
        rows.append(("EMI-to-Income Ratio", f"{emi_ratio:.1f}%", "Moderate monthly commitment (above the 35% comfort target).", "MEDIUM"))
    else:
        rows.append(("EMI-to-Income Ratio", f"{emi_ratio:.1f}%", "Healthy repayment headroom below the 35% target threshold.", "LOW"))

    # 2. Credit Score (from input only)
    if credit is None or credit <= 0:
        rows.append(("Credit Score", "N/A", "No credit score value was provided in the input.", "INFO"))
    elif credit < 600:
        rows.append(("Credit Score", f"{int(round(credit))} / 900", "Below 600 benchmark; materially elevates predicted default risk.", "HIGH"))
    elif credit < 700:
        rows.append(("Credit Score", f"{int(round(credit))} / 900", "Moderate score range (600–699); monitor alongside repayment consistency.", "MEDIUM"))
    else:
        rows.append(("Credit Score", f"{int(round(credit))} / 900", "Strong input credit score (700+), supporting creditworthiness.", "LOW"))

    # 3. Repayment Track Record (from ontime/delays inputs only)
    if ontime is None and delays is None:
        rows.append(("Repayment Track Record", "N/A", "On-time and delayed payment counts were not provided.", "INFO"))
    else:
        ot = int(round(ontime or 0))
        dl = int(round(delays or 0))
        tot = ot + dl
        if tot == 0:
            rows.append(("Repayment Track Record", "0 recorded", "No prior EMI payment observations supplied.", "INFO"))
        elif dl >= 6 and ot == 0:
            rows.append(("Repayment Track Record", f"{ot} on-time / {dl} delayed", "100% delayed payment history triggers the policy escalation rule.", "HIGH"))
        elif delay_ratio >= 25 or dl >= 4:
            rows.append(("Repayment Track Record", f"{ot} on-time / {dl} delayed ({delay_ratio:.1f}%)", "Elevated share of delayed installments in supplied repayment history.", "HIGH"))
        elif delay_ratio > 10 or dl >= 2:
            rows.append(("Repayment Track Record", f"{ot} on-time / {dl} delayed ({delay_ratio:.1f}%)", "Occasional payment delays observed; warrants routine follow-up.", "MEDIUM"))
        else:
            rows.append(("Repayment Track Record", f"{ot} on-time / {dl} delayed ({delay_ratio:.1f}%)", "Consistent on-time payment behavior in the supplied history.", "LOW"))

    # 4. Loan vs Tenure Income Capacity
    if income is None or tenure is None or loan is None or income <= 0 or tenure <= 0:
        rows.append(("Loan-to-Capacity Ratio", "N/A", "Tenure or income unavailable to compute cumulative capacity.", "INFO"))
    elif capacity_ratio > 100:
        rows.append(("Loan-to-Capacity Ratio", f"{capacity_ratio:.1f}%", "Requested loan exceeds total income over the stated loan tenure.", "HIGH"))
    elif capacity_ratio > 70:
        rows.append(("Loan-to-Capacity Ratio", f"{capacity_ratio:.1f}%", "Loan utilizes a large share of total income across the tenure.", "MEDIUM"))
    else:
        rows.append(("Loan-to-Capacity Ratio", f"{capacity_ratio:.1f}%", "Loan amount stays within comfortable cumulative tenure capacity.", "LOW"))

    return rows


def _build_recommendations(final_tier, override_note, income, loan, emi, tenure, ontime, delays, credit, emi_ratio, capacity_ratio):
    recs = []
    if override_note:
        recs.append(override_note)

    if final_tier == "LOW":
        recs.append("Applicant satisfies model thresholds (<30% probability) and is eligible for standard BNPL approval and routine account monitoring.")
    elif final_tier == "MEDIUM":
        recs.append("Route for manual credit review before final approval; consider a lower initial BNPL limit or shorter exposure window.")
    else:
        recs.append("Place automated approval on hold and escalate for senior underwriting review prior to disbursing credit.")

    if income and income > 0 and emi is not None and emi_ratio > 50:
        target_emi = income * 0.35
        recs.append(f"Current EMI ({format_rupee(emi)}) is {emi_ratio:.1f}% of monthly income. Restructuring to around {format_rupee(target_emi)} (35%) via longer tenure or smaller principal would reduce monthly burden.")
    elif income and income > 0 and tenure and loan and capacity_ratio > 85:
        safe_max = income * tenure * 0.70
        recs.append(f"Requested loan ({format_rupee(loan)}) consumes {capacity_ratio:.1f}% of tenure income capacity. Maximum conservative exposure at 70% capacity is {format_rupee(safe_max)}.")

    if credit is not None and 0 < credit < 650:
        recs.append(f"Input credit score ({int(round(credit))}) is below 650. Sustained on-time payments and avoiding unnecessary new credit applications can strengthen future eligibility.")

    if delays is not None and delays >= 3:
        recs.append(f"Supplied history includes {int(round(delays))} delayed installment(s). Setting up automated debit reminders (e.g., ECS/NACH) can help stabilize repayment performance.")

    if final_tier == "LOW" and len(recs) < 3:
        recs.append("Maintain on-time repayments and keep EMI obligations below 35% of monthly income to preserve low-risk eligibility.")

    return recs[:4]


# ============================================================================
# 1. INDIVIDUAL RISK ASSESSMENT REPORT
# ============================================================================
def create_visual_report(data, prob, risk, report_path):
    """Backward-compatible wrapper called by backend/app.py."""
    report_dir = os.path.dirname(report_path)
    if report_dir and not os.path.exists(report_dir):
        os.makedirs(report_dir, exist_ok=True)

    enhanced_data = dict(data or {})
    enhanced_data["probability"] = prob
    enhanced_data["risk"] = risk
    report_id = f"BNPL-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    create_structured_report(enhanced_data, report_path, report_id=report_id)


def create_structured_report(data, report_path, report_id="RP-2026-001"):
    report_dir = os.path.dirname(report_path)
    if report_dir and not os.path.exists(report_dir):
        os.makedirs(report_dir, exist_ok=True)

    s = _styles()
    doc = SimpleDocTemplate(
        report_path,
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=TOP_MARGIN,
        bottomMargin=BOTTOM_MARGIN,
    )
    story = []

    # Parse Inputs Safely
    name_raw = data.get("name") or data.get("Name") or "Applicant"
    name = _safe_text(name_raw, "Applicant")
    income = _safe_float(data.get("income"), None)
    loan = _safe_float(data.get("loan"), None)
    emi = _safe_float(data.get("emi"), None)
    tenure = _safe_float(data.get("tenure"), None)
    ontime = _safe_float(data.get("ontime"), None)
    delays = _safe_float(data.get("delays"), None)
    credit = _safe_float(data.get("credit"), None)
    prob = max(0.0, min(1.0, _safe_float(data.get("probability"), 0.0)))

    emi_ratio = (emi / income * 100.0) if (income and income > 0 and emi is not None) else 0.0
    total_pmts = (ontime or 0.0) + (delays or 0.0)
    delay_ratio = ((delays or 0.0) / total_pmts * 100.0) if total_pmts > 0 else 0.0
    capacity = (income * tenure) if (income and tenure and income > 0 and tenure > 0) else 0.0
    capacity_ratio = (loan / capacity * 100.0) if (capacity > 0 and loan is not None) else 0.0

    ml_tier = ml_tier_from_prob(prob)
    final_tier = normalize_risk_label(data.get("risk"), prob)
    tier_pal = risk_palette(final_tier)
    ml_pal = risk_palette(ml_tier)
    override_note = detect_policy_override(ml_tier, final_tier, emi_ratio, credit, ontime, delays)

    # --- Title Strip ---
    title_block = Table(
        [[
            Paragraph(
                f"<font size='13' color='{NAVY}'><b>Individual Credit Risk Assessment</b></font><br/>"
                f"<font size='7.8' color='{TEXT_MUTED}'>Automated BNPL default probability evaluation &amp; underwriting summary</font>",
                s["body"],
            ),
            Paragraph(
                f"<font color='{tier_pal['text']}'><b>{tier_pal['label']}</b></font>",
                ParagraphStyle("TopBadge", fontName=BOLD_FONT, fontSize=10, leading=12, alignment=TA_CENTER),
            ),
        ]],
        colWidths=[CONTENT_W - 118, 118],
    )
    title_block.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 8),
        ("BACKGROUND", (1, 0), (1, 0), colors.HexColor(tier_pal["bg"])),
        ("BOX", (1, 0), (1, 0), 1.0, colors.HexColor(tier_pal["border"])),
        ("TOPPADDING", (1, 0), (1, 0), 7),
        ("BOTTOMPADDING", (1, 0), (1, 0), 7),
        ("TOPPADDING", (0, 0), (0, 0), 0),
        ("BOTTOMPADDING", (0, 0), (0, 0), 0),
    ]))
    story.append(title_block)
    story.append(Spacer(1, 7))

    # --- 1. Executive Summary ---
    story.append(_section_heading("1. Executive Summary", s))
    story.append(Spacer(1, 4))

    credit_disp = f"{int(round(credit))} / 900" if (credit is not None and credit > 0) else "N/A"
    ts_disp = _safe_text(data.get("timestamp"), datetime.now().strftime("%d %b %Y, %I:%M %p"))

    app_card = Table([
        [Paragraph("APPLICANT PROFILE", s["card_label"])],
        [Paragraph(f"<b>Applicant Name:</b> {name}", s["body"])],
        [Paragraph(f"<b>Credit Score:</b> {credit_disp}", s["body"])],
        [Paragraph(f"<b>Assessment Time:</b> {ts_disp}", s["body"])],
    ], colWidths=[CONTENT_W * 0.49])
    app_card.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(SURFACE)),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor(BORDER)),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, 0), 5),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 1.5),
        ("TOPPADDING", (0, 1), (-1, -1), 1.8),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 1.8),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 5),
    ]))

    dec_lines = [
        [Paragraph("UNDERWRITING DECISION", s["card_label"])],
        [Paragraph(f"<font color='{tier_pal['text']}'><b>{tier_pal['decision']}</b></font>", s["badge_lg"])],
        [Paragraph(f"<b>Final Risk Tier:</b> {tier_pal['label']}  |  <b>ML Probability:</b> {prob * 100:.1f}%", s["body"])],
        [Paragraph(
            f"<b>Source:</b> {'ML + Policy Override (ML: ' + ml_pal['short'] + ')' if override_note else 'Random Forest Model Prediction'}",
            s["body_sm"],
        )],
    ]
    dec_card = Table(dec_lines, colWidths=[CONTENT_W * 0.49])
    dec_card.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(tier_pal["bg"])),
        ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor(tier_pal["border"])),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, 0), 5),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 1.5),
        ("TOPPADDING", (0, 1), (-1, -1), 1.8),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 1.8),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 5),
    ]))

    summary_split = Table([[app_card, "", dec_card]], colWidths=[CONTENT_W * 0.49, CONTENT_W * 0.02, CONTENT_W * 0.49])
    summary_split.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(summary_split)

    if override_note:
        story.append(Spacer(1, 4))
        ov_tbl = Table(
            [[Paragraph(f"<font color='{HIGH_TEXT}'><b>Policy Override Notice:</b></font> {xml_escape(override_note)}", s["body_sm"])]],
            colWidths=[CONTENT_W],
        )
        ov_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(HIGH_BG)),
            ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor(HIGH_BORDER)),
            ("LINEBEFORE", (0, 0), (0, -1), 3.0, colors.HexColor(HIGH_HEX)),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ]))
        story.append(ov_tbl)

    story.append(Spacer(1, 6))

    # --- 2. Financial Snapshot (2-column compact metric grid) ---
    story.append(_section_heading("2. Financial Snapshot", s))
    story.append(Spacer(1, 3))

    tenure_disp = f"{int(round(tenure))} months" if (tenure is not None and tenure > 0) else "N/A"
    pmt_disp = f"{int(round(ontime or 0))} on-time / {int(round(delays or 0))} delayed" if (ontime is not None or delays is not None) else "N/A"
    cap_disp = format_rupee(capacity) if capacity > 0 else "N/A"

    cw = [CONTENT_W * 0.25, CONTENT_W * 0.25, CONTENT_W * 0.25, CONTENT_W * 0.25]
    snap_rows = [
        [
            Paragraph("Financial Metric", s["th"]), Paragraph("Value", s["th_r"]),
            Paragraph("Repayment &amp; Ratio", s["th"]), Paragraph("Value", s["th_r"]),
        ],
        [
            Paragraph("Monthly Income", s["td"]), Paragraph(f"<b>{format_rupee(income)}</b>", s["td_r"]),
            Paragraph("EMI-to-Income Ratio", s["td"]), Paragraph(f"<b>{format_pct(emi_ratio if income and income > 0 else None)}</b>", s["td_r"]),
        ],
        [
            Paragraph("Requested Loan Amount", s["td"]), Paragraph(f"<b>{format_rupee(loan)}</b>", s["td_r"]),
            Paragraph("Payment History", s["td"]), Paragraph(f"<b>{pmt_disp}</b>", s["td_r"]),
        ],
        [
            Paragraph("Monthly EMI", s["td"]), Paragraph(f"<b>{format_rupee(emi)}</b>", s["td_r"]),
            Paragraph("Delay Ratio", s["td"]), Paragraph(f"<b>{format_pct(delay_ratio if total_pmts > 0 else None)}</b>", s["td_r"]),
        ],
        [
            Paragraph("Loan Tenure", s["td"]), Paragraph(f"<b>{tenure_disp}</b>", s["td_r"]),
            Paragraph("Tenure Income Capacity", s["td"]), Paragraph(f"<b>{cap_disp}</b>", s["td_r"]),
        ],
    ]
    snap_tbl = Table(snap_rows, colWidths=cw)
    snap_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor(BORDER)),
        ("LINEBEFORE", (2, 0), (2, -1), 1.0, colors.HexColor(BORDER)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(SURFACE)]),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 3.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(snap_tbl)
    story.append(Spacer(1, 6))

    # --- 3. Risk Analytics Charts ---
    story.append(_section_heading("3. Risk Probability & Debt Burden Analytics", s))
    story.append(Spacer(1, 3))
    chart_img = _draw_individual_analytics_chart(prob, emi_ratio, tier_pal)
    story.append(chart_img)
    story.append(Spacer(1, 6))

    # --- 4. Key Risk Factors ---
    story.append(_section_heading("4. Key Risk Factors (Derived from Applicant Inputs)", s))
    story.append(Spacer(1, 3))

    factor_rows = _build_factor_rows(income, loan, emi, tenure, ontime, delays, credit, emi_ratio, delay_ratio, capacity_ratio)
    f_table_data = [[
        Paragraph("Factor", s["th"]),
        Paragraph("Observed Value", s["th_c"]),
        Paragraph("Signal", s["th_c"]),
        Paragraph("Assessment Note", s["th"]),
    ]]
    f_styles = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY_MID)),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor(BORDER)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(SURFACE_ALT)]),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    for idx, (label, val_txt, note, sig) in enumerate(factor_rows, start=1):
        sig_col = HIGH_TEXT if sig == "HIGH" else (MED_TEXT if sig == "MEDIUM" else (LOW_TEXT if sig == "LOW" else TEXT_MUTED))
        sig_bg = HIGH_BG if sig == "HIGH" else (MED_BG if sig == "MEDIUM" else (LOW_BG if sig == "LOW" else SURFACE))
        f_table_data.append([
            Paragraph(f"<b>{xml_escape(label)}</b>", s["td"]),
            Paragraph(xml_escape(val_txt), s["td_c"]),
            Paragraph(f"<font color='{sig_col}'><b>{sig}</b></font>", s["td_bc"]),
            Paragraph(xml_escape(note), s["td"]),
        ])
        f_styles.append(("BACKGROUND", (2, idx), (2, idx), colors.HexColor(sig_bg)))

    f_tbl = Table(f_table_data, colWidths=[CONTENT_W * 0.23, CONTENT_W * 0.22, CONTENT_W * 0.11, CONTENT_W * 0.44])
    f_tbl.setStyle(TableStyle(f_styles))
    story.append(f_tbl)
    story.append(Spacer(1, 6))

    # --- 5. Data-Driven Recommendations ---
    story.append(_section_heading("5. Recommendations & Next Steps", s))
    story.append(Spacer(1, 3))

    recs = _build_recommendations(final_tier, override_note, income, loan, emi, tenure, ontime, delays, credit, emi_ratio, capacity_ratio)
    rec_rows = [[Paragraph(f"<b>Actionable Guidance — {tier_pal['decision']}</b>  <font color='{TEXT_MUTED}'>({tier_pal['decision_sub']})</font>", s["bold"])]]
    for rec in recs:
        rec_rows.append([Paragraph(f"•  {xml_escape(rec)}", s["body"])])
    rec_tbl = Table(rec_rows, colWidths=[CONTENT_W])
    rec_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(tier_pal["bg"])),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor(tier_pal["border"])),
        ("LINEBEFORE", (0, 0), (0, -1), 3.2, colors.HexColor(tier_pal["color"])),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, 0), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 1.5),
        ("TOPPADDING", (0, 1), (-1, -1), 1.4),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 1.4),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 4.5),
    ]))
    story.append(rec_tbl)
    story.append(Spacer(1, 6))

    # --- 6. Model Information & Governance ---
    story.append(_section_heading("6. Model Information & Evaluation Status", s))
    story.append(Spacer(1, 3))

    model_type = str(MODEL_METADATA.get("model_type") or "RandomForestClassifier")
    metric_items = []
    for key, label in [("accuracy", "Accuracy"), ("precision", "Precision"), ("recall", "Recall"), ("f1", "F1 Score"), ("auc", "ROC-AUC")]:
        v = MODEL_METADATA.get(key)
        if isinstance(v, (int, float)):
            metric_items.append(f"{label}: {v:.3f}")
    metrics_text = (
        "  |  ".join(metric_items)
        if metric_items
        else "Not recorded in model_metadata.json — evaluation metrics are omitted to avoid unverified figures."
    )

    feat_list = ", ".join(FEATURE_COLUMNS)
    model_rows = [
        [Paragraph("<b>Model Architecture</b>", s["td"]), Paragraph(xml_escape(model_type), s["td"]),
         Paragraph("<b>Thresholds</b>", s["td"]), Paragraph("LOW &lt;30%  |  MED 30–69.9%  |  HIGH ≥70%", s["td"])],
        [Paragraph("<b>Input Features (9)</b>", s["td"]), Paragraph(xml_escape(feat_list), s["td"]), "", ""],
        [Paragraph("<b>Recorded Metrics</b>", s["td"]), Paragraph(xml_escape(metrics_text), s["td"]), "", ""],
    ]
    model_tbl = Table(model_rows, colWidths=[CONTENT_W * 0.21, CONTENT_W * 0.34, CONTENT_W * 0.14, CONTENT_W * 0.31])
    model_tbl.setStyle(TableStyle([
        ("SPAN", (1, 1), (3, 1)),
        ("SPAN", (1, 2), (3, 2)),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor(SURFACE)),
        ("BACKGROUND", (2, 0), (2, 0), colors.HexColor(SURFACE)),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor(BORDER)),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 3.0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.0),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(model_tbl)

    doc.build(
        story,
        onFirstPage=lambda c, d: build_page_header(c, d, report_id, "Individual Credit Risk Assessment"),
        onLaterPages=lambda c, d: build_page_header(c, d, report_id, "Individual Credit Risk Assessment"),
        canvasmaker=NumberedCanvas,
    )


# ============================================================================
# 2. BATCH PORTFOLIO RISK ASSESSMENT REPORT
# ============================================================================
def create_batch_report_pdf(compiled_data_list, report_path, dataset_name="Batch Upload", report_id="BATCH-001"):
    report_dir = os.path.dirname(report_path)
    if report_dir and not os.path.exists(report_dir):
        os.makedirs(report_dir, exist_ok=True)

    s = _styles()
    doc = SimpleDocTemplate(
        report_path,
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=TOP_MARGIN,
        bottomMargin=BOTTOM_MARGIN,
    )
    story = []

    members = compiled_data_list or []
    total = len(members)
    normalized = []
    for idx, m in enumerate(members):
        inc = _safe_float(m.get("income"), 0.0) or 0.0
        loan = _safe_float(m.get("loan"), 0.0) or 0.0
        emi = _safe_float(m.get("emi"), 0.0) or 0.0
        credit = _safe_float(m.get("credit"), None)
        prob = max(0.0, min(1.0, _safe_float(m.get("probability"), 0.0) or 0.0))
        tier = normalize_risk_label(m.get("risk"), prob)
        emi_ratio = (emi / inc * 100.0) if inc > 0 else 0.0
        normalized.append({
            "name": str(m.get("name") or f"Member {idx + 1}").strip(),
            "income": inc,
            "loan": loan,
            "emi": emi,
            "tenure": _safe_float(m.get("tenure"), None),
            "ontime": _safe_float(m.get("ontime"), None),
            "delays": _safe_float(m.get("delays"), None),
            "credit": credit,
            "probability": prob,
            "tier": tier,
            "emi_ratio": emi_ratio,
        })

    low = sum(1 for x in normalized if x["tier"] == "LOW")
    med = sum(1 for x in normalized if x["tier"] == "MEDIUM")
    high = sum(1 for x in normalized if x["tier"] == "HIGH")
    avg_prob = (sum(x["probability"] for x in normalized) / total * 100.0) if total else 0.0
    total_loan = sum(x["loan"] for x in normalized)
    total_emi = sum(x["emi"] for x in normalized)
    avg_emi_ratio = (sum(x["emi_ratio"] for x in normalized) / total) if total else 0.0

    highest = max(normalized, key=lambda x: x["probability"]) if normalized else None
    lowest = min(normalized, key=lambda x: x["probability"]) if normalized else None

    # --- Title Strip ---
    story.append(Paragraph(
        f"<font size='13.5' color='{NAVY}'><b>Batch Portfolio Risk Assessment</b></font><br/>"
        f"<font size='7.8' color='{TEXT_MUTED}'>Dataset: <b>{_safe_text(dataset_name, 'Batch Upload')}</b>  |  "
        f"Total Applicants Evaluated: <b>{total}</b>  |  Total Loan Exposure: <b>{format_rupee(total_loan)}</b></font>",
        s["body"],
    ))
    story.append(Spacer(1, 10))

    # --- 1. Executive Portfolio Summary KPI Cards ---
    story.append(_section_heading("1. Executive Portfolio Summary", s))
    story.append(Spacer(1, 5))

    def kpi_card(title, value, sub, bg_hex, border_hex, val_hex):
        tbl = Table([
            [Paragraph(title.upper(), s["kpi_lbl"])],
            [Paragraph(f"<font color='{val_hex}'><b>{value}</b></font>", s["kpi_val"])],
            [Paragraph(sub, s["kpi_sub"])],
        ], colWidths=[(CONTENT_W - 24) / 5.0])
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg_hex)),
            ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor(border_hex)),
            ("LINEABOVE", (0, 0), (-1, 0), 2.5, colors.HexColor(val_hex)),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, 0), 6),
            ("TOPPADDING", (0, 1), (-1, 1), 2),
            ("TOPPADDING", (0, 2), (-1, 2), 1),
            ("BOTTOMPADDING", (0, 2), (-1, 2), 6),
        ]))
        return tbl

    pct = lambda n: f"{(n / total * 100):.1f}% of batch" if total else "0.0%"
    kpi_row = Table([[
        kpi_card("Total Applicants", format_indian_number(total), f"EMI Total: {format_rupee(total_emi)}", SURFACE, BORDER, NAVY), "",
        kpi_card("Low Risk", format_indian_number(low), pct(low), LOW_BG, LOW_BORDER, LOW_TEXT), "",
        kpi_card("Medium Risk", format_indian_number(med), pct(med), MED_BG, MED_BORDER, MED_TEXT), "",
        kpi_card("High Risk", format_indian_number(high), pct(high), HIGH_BG, HIGH_BORDER, HIGH_TEXT), "",
        kpi_card("Avg Risk Prob.", f"{avg_prob:.1f}%", f"Avg EMI/Inc: {avg_emi_ratio:.1f}%", INFO_BG, "#BFDBFE", INFO_HEX),
    ]], colWidths=[
        (CONTENT_W - 24) / 5.0, 6,
        (CONTENT_W - 24) / 5.0, 6,
        (CONTENT_W - 24) / 5.0, 6,
        (CONTENT_W - 24) / 5.0, 6,
        (CONTENT_W - 24) / 5.0,
    ])
    kpi_row.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(kpi_row)
    story.append(Spacer(1, 10))

    # --- 2. Risk Distribution & Customer Probability Charts ---
    story.append(_section_heading("2. Portfolio Risk Analytics", s))
    story.append(Spacer(1, 4))
    batch_charts = _draw_batch_charts(low, med, high, normalized)
    story.append(batch_charts)
    story.append(Spacer(1, 9))

    # --- 3. Highest & Lowest Risk Highlights ---
    if highest and lowest:
        hi_pal = risk_palette(highest["tier"])
        lo_pal = risk_palette(lowest["tier"])
        hi_card = Table([
            [Paragraph("HIGHEST-RISK APPLICANT", s["card_label"])],
            [Paragraph(f"<b>{xml_escape(highest['name'])}</b>  <font color='{hi_pal['text']}'>({highest['probability']*100:.1f}% · {hi_pal['short']})</font>", s["body"])],
            [Paragraph(f"Loan: {format_rupee(highest['loan'])}  |  EMI/Income: {highest['emi_ratio']:.1f}%  |  Credit: {int(round(highest['credit'])) if highest['credit'] else 'N/A'}", s["body_sm"])],
        ], colWidths=[CONTENT_W * 0.49])
        hi_card.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(HIGH_BG)),
            ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor(HIGH_BORDER)),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, 0), 6),
            ("TOPPADDING", (0, 1), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, -1), (-1, -1), 6),
        ]))
        lo_card = Table([
            [Paragraph("LOWEST-RISK APPLICANT", s["card_label"])],
            [Paragraph(f"<b>{xml_escape(lowest['name'])}</b>  <font color='{lo_pal['text']}'>({lowest['probability']*100:.1f}% · {lo_pal['short']})</font>", s["body"])],
            [Paragraph(f"Loan: {format_rupee(lowest['loan'])}  |  EMI/Income: {lowest['emi_ratio']:.1f}%  |  Credit: {int(round(lowest['credit'])) if lowest['credit'] else 'N/A'}", s["body_sm"])],
        ], colWidths=[CONTENT_W * 0.49])
        lo_card.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(LOW_BG)),
            ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor(LOW_BORDER)),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, 0), 6),
            ("TOPPADDING", (0, 1), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, -1), (-1, -1), 6),
        ]))
        hl_table = Table([[hi_card, "", lo_card]], colWidths=[CONTENT_W * 0.49, CONTENT_W * 0.02, CONTENT_W * 0.49])
        hl_table.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(hl_table)
        story.append(Spacer(1, 9))

    # --- 4. Portfolio-Level Insights & Recommendations ---
    story.append(_section_heading("3. Portfolio Risk Insights & Actionable Recommendations", s))
    story.append(Spacer(1, 4))

    insights = []
    if high > 0:
        high_exposure = sum(x["loan"] for x in normalized if x["tier"] == "HIGH")
        insights.append(f"<b>High-Risk Concentration:</b> {high} of {total} applicants ({high/total*100:.1f}%) are flagged HIGH RISK, representing {format_rupee(high_exposure)} in loan exposure. Hold automated approval and conduct manual underwriting review.")
    else:
        insights.append("<b>High-Risk Exposure:</b> Zero applicants are flagged HIGH RISK in this portfolio batch.")

    if med > 0:
        med_exposure = sum(x["loan"] for x in normalized if x["tier"] == "MEDIUM")
        insights.append(f"<b>Medium-Risk Watchlist:</b> {med} applicant(s) ({med/total*100:.1f}%) fall in the 30%–69.9% probability band ({format_rupee(med_exposure)} exposure). Consider conditional limits, tenure adjustments, or verification before approval.")

    if low > 0:
        insights.append(f"<b>Standard Approvals:</b> {low} applicant(s) ({low/total*100:.1f}%) qualify as LOW RISK (<30% probability) and are eligible under standard BNPL onboarding policy.")

    if avg_emi_ratio > 45:
        insights.append(f"<b>Portfolio Affordability Alert:</b> Average EMI-to-income ratio is elevated at {avg_emi_ratio:.1f}%. Consider stricter affordability caps on new applicants with ratios above 50%.")
    else:
        insights.append(f"<b>Portfolio Affordability:</b> Average EMI-to-income ratio across the batch is {avg_emi_ratio:.1f}%, with an average predicted default probability of {avg_prob:.1f}%.")

    ins_tbl = Table([[Paragraph(f"•  {line}", s["body"])] for line in insights], colWidths=[CONTENT_W])
    ins_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(SURFACE)),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor(BORDER)),
        ("LINEBEFORE", (0, 0), (0, -1), 3.0, colors.HexColor(NAVY)),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(ins_tbl)
    story.append(Spacer(1, 10))

    # --- 5. Detailed Customer Assessment Table ---
    # Start customer table cleanly on Page 2 when batch is large (>10 rows) to keep Page 1 pristine
    if len(normalized) > 10:
        story.append(PageBreak())

    table_heading = _section_heading("4. Customer Assessment Table (Sorted by Default Probability)", s)
    t_cols = [
        CONTENT_W * 0.045,  # #
        CONTENT_W * 0.195,  # Name (wrapped, never truncated!)
        CONTENT_W * 0.12,   # Income
        CONTENT_W * 0.12,   # Loan
        CONTENT_W * 0.105,  # EMI
        CONTENT_W * 0.085,  # EMI/Inc
        CONTENT_W * 0.075,  # Credit
        CONTENT_W * 0.08,   # Prob
        CONTENT_W * 0.085,  # Risk
        CONTENT_W * 0.09,   # Decision
    ]
    tbl_data = [[
        Paragraph("#", s["th_c"]),
        Paragraph("Applicant Name", s["th"]),
        Paragraph("Income", s["th_r"]),
        Paragraph("Loan", s["th_r"]),
        Paragraph("EMI", s["th_r"]),
        Paragraph("EMI/Inc", s["th_r"]),
        Paragraph("Credit", s["th_c"]),
        Paragraph("Prob.", s["th_r"]),
        Paragraph("Risk", s["th_c"]),
        Paragraph("Decision", s["th_c"]),
    ]]
    tbl_style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(BORDER)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(SURFACE_ALT)]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]

    sorted_rows = sorted(normalized, key=lambda x: x["probability"], reverse=True)
    for idx, m in enumerate(sorted_rows, start=1):
        pal = risk_palette(m["tier"])
        dec_short = "APPROVE" if m["tier"] == "LOW" else ("REVIEW" if m["tier"] == "MEDIUM" else "DECLINE")
        cred_str = str(int(round(m["credit"]))) if (m["credit"] is not None and m["credit"] > 0) else "N/A"
        tbl_data.append([
            Paragraph(str(idx), s["td_c"]),
            Paragraph(f"<b>{xml_escape(m['name'])}</b>", s["td"]),
            Paragraph(format_rupee(m["income"]), s["td_r"]),
            Paragraph(format_rupee(m["loan"]), s["td_r"]),
            Paragraph(format_rupee(m["emi"]), s["td_r"]),
            Paragraph(f"{m['emi_ratio']:.1f}%", s["td_r"]),
            Paragraph(cred_str, s["td_c"]),
            Paragraph(f"<b>{m['probability']*100:.1f}%</b>", s["td_r"]),
            Paragraph(f"<font color='{pal['text']}'><b>{pal['short']}</b></font>", s["td_bc"]),
            Paragraph(f"<font color='{pal['text']}'><b>{dec_short}</b></font>", s["td_bc"]),
        ])
        tbl_style.append(("BACKGROUND", (8, idx), (9, idx), colors.HexColor(pal["bg"])))

    cust_tbl = Table(tbl_data, colWidths=t_cols, repeatRows=1)
    cust_tbl.setStyle(TableStyle(tbl_style))

    if len(sorted_rows) <= 10:
        story.append(KeepTogether([table_heading, Spacer(1, 4), cust_tbl]))
    else:
        story.append(table_heading)
        story.append(Spacer(1, 5))
        story.append(cust_tbl)

    story.append(Spacer(1, 10))
    story.append(Paragraph(
        f"<i>Model Basis: {xml_escape(str(MODEL_METADATA.get('model_type') or 'RandomForestClassifier'))}  |  "
        f"Thresholds: LOW (&lt;30%), MEDIUM (30%–69.9%), HIGH (≥70%).  "
        f"Unrecorded evaluation metrics are intentionally omitted.</i>",
        s["body_sm"],
    ))

    doc.build(
        story,
        onFirstPage=lambda c, d: build_page_header(c, d, report_id, "Batch Portfolio Risk Assessment"),
        onLaterPages=lambda c, d: build_page_header(c, d, report_id, "Batch Portfolio Risk Assessment"),
        canvasmaker=NumberedCanvas,
    )
