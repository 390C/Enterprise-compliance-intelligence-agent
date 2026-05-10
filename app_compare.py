# app_compare.py — Document Comparison Module
# Renders the "Document Compare" tab in the main app

import os
import re
import io
import json
import html as _html
from datetime import datetime
import streamlit as st
from extractor import extract_document, scan_amounts, format_inr, indian_number_to_float
from comparator import run_comparison
from config import ARTICLES_DIR, RAW_DIR, KNOWLEDGE_MODE


# ── USD formatter (override INR for international procurement) ────────────────

def format_usd(value) -> str:
    """Format a numeric value as USD for display."""
    if value is None or value == 0:
        return "N/A"
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)
    if v >= 1_000_000_000:
        return f"${v/1_000_000_000:.2f}B"
    if v >= 1_000_000:
        return f"${v/1_000_000:.2f}M"
    if v >= 1_000:
        return f"${v/1_000:.1f}K"
    return f"${v:,.2f}"


# ── Load wiki articles ────────────────────────────────────────────────────────

def load_wiki_for_compare() -> dict:
    """
    Always load from ARTICLES_DIR (the compiled wiki) for rule extraction.
    Rule extraction needs structured policy articles, not raw OCR text —
    even when KNOWLEDGE_MODE == "raw" for Q&A chat.
    Falls back to RAW_DIR only if ARTICLES_DIR is missing or empty.
    """
    result = {}
    # Primary: compiled wiki articles (have structured policy text + numeric thresholds)
    if os.path.exists(ARTICLES_DIR):
        for fname in os.listdir(ARTICLES_DIR):
            if fname.endswith(".md"):
                path = os.path.join(ARTICLES_DIR, fname)
                with open(path, "r", encoding="utf-8") as f:
                    result[fname] = f.read()

    # Fallback: raw directory if wiki/articles is empty
    if not result and os.path.exists(RAW_DIR):
        for fname in os.listdir(RAW_DIR):
            if fname.endswith(".md"):
                path = os.path.join(RAW_DIR, fname)
                with open(path, "r", encoding="utf-8") as f:
                    result[fname] = f.read()
    return result


# ── PDF Report Generator ──────────────────────────────────────────────────────

def _pdf_fmt_days(val) -> str:
    """Local day formatter for PDF — no imports from comparator needed."""
    try:
        d = int(val)
    except (TypeError, ValueError):
        return "—"
    if d >= 365 and d % 365 == 0:
        yrs = d // 365
        return f"{yrs} year{'s' if yrs != 1 else ''}"
    if d >= 30 and d % 30 == 0:
        mths = d // 30
        return f"{mths} month{'s' if mths != 1 else ''}"
    return f"{d} days"


def _safe_text(text: str) -> str:
    """Escape text for ReportLab Paragraph (no HTML entities, no em-dashes that crash Helvetica)."""
    if not text:
        return ""
    # Replace unicode chars that default Helvetica can't render
    replacements = {
        "—": "-", "–": "-",   # em-dash, en-dash
        "‘": "'", "’": "'",   # smart quotes
        "“": '"', "”": '"',
        "•": "-", "·": "-",   # bullets
        " ": " ",                  # non-breaking space
    }
    for ch, rep in replacements.items():
        text = text.replace(ch, rep)
    # Escape XML special chars that break Paragraph
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return text


def generate_pdf_report(results: dict, vendor_data_list: list,
                        comparison_type: str, narrative: str) -> bytes:
    """Generate a PDF comparison report using reportlab. Landscape A4, no Paragraph cells."""
    try:
        from reportlab.lib import colors as rl_colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.enums import TA_CENTER
    except ImportError:
        return None

    # ── Page: landscape A4 ────────────────────────────────────────────────────
    PAGE      = landscape(A4)        # (841.9, 595.3) points
    MARGIN    = 18 * mm
    CW        = PAGE[0] - 2 * MARGIN # content width ≈ 261 mm

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=PAGE,
                            leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=MARGIN,  bottomMargin=MARGIN)

    styles    = getSampleStyleSheet()
    NAVY      = rl_colors.HexColor('#1a2a6c')
    ALT_ROW   = rl_colors.HexColor('#eef2ff')
    GREEN     = rl_colors.HexColor('#16a34a')
    RED       = rl_colors.HexColor('#dc2626')
    GREY_LINE = rl_colors.HexColor('#cccccc')

    S_TITLE = ParagraphStyle('pdftitle', fontSize=15, textColor=NAVY,
                             spaceAfter=2, fontName='Helvetica-Bold')
    S_SUB   = ParagraphStyle('pdfsub',   fontSize=8,  textColor=rl_colors.HexColor('#666'),
                             spaceAfter=6)
    S_H2    = ParagraphStyle('pdfh2',    fontSize=11, textColor=NAVY,
                             spaceBefore=10, spaceAfter=4, fontName='Helvetica-Bold')
    S_BODY  = ParagraphStyle('pdfbody',  fontSize=8,  leading=12, spaceAfter=4)
    S_NOTE  = ParagraphStyle('pdfnote',  fontSize=7,  textColor=rl_colors.HexColor('#555'),
                             fontName='Helvetica-Oblique', spaceAfter=4)

    def _plain_table(rows, col_widths):
        """Build a Table where ALL cells are plain strings. No Paragraph objects."""
        safe = []
        for row in rows:
            safe.append([str(cell) if cell is not None else "" for cell in row])
        tbl = Table(safe, colWidths=col_widths, repeatRows=1)
        return tbl

    def _hdr_style(ncols):
        return [
            ('BACKGROUND',    (0, 0), (-1, 0),  NAVY),
            ('TEXTCOLOR',     (0, 0), (-1, 0),  rl_colors.white),
            ('FONTNAME',      (0, 0), (-1, 0),  'Helvetica-Bold'),
            ('FONTNAME',      (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE',      (0, 0), (-1, -1), 8),
            ('GRID',          (0, 0), (-1, -1), 0.3, GREY_LINE),
            ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING',    (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LEFTPADDING',   (0, 0), (-1, -1), 5),
            ('RIGHTPADDING',  (0, 0), (-1, -1), 5),
        ]

    story = []
    vendor_scores = results.get("vendor_scores", [])

    # ── Header ────────────────────────────────────────────────────────────────
    story.append(Paragraph("Enterprise Compliance Intelligence Agent", S_TITLE))
    story.append(Paragraph(
        f"Document Comparison Report | {comparison_type.replace('_',' ').title()} | "
        f"{datetime.now().strftime('%B %d, %Y %H:%M')}", S_SUB))
    story.append(Spacer(1, 4))

    # ── Executive Summary ─────────────────────────────────────────────────────
    story.append(Paragraph("Executive Summary", S_H2))
    py_res = results.get("python_results", [])

    if vendor_scores and comparison_type == "vendor_quote":
        best = vendor_scores[0]
        tag  = "Recommended (Best Score)" if best["compliant"] else "Best Available (check compliance)"
        story.append(Paragraph(
            f"<b>Procurement Recommendation:</b> {_safe_text(best['name'])} - {tag}", S_BODY))
        story.append(Paragraph(
            f"Overall Score: {best['score']}/100  |  "
            f"Price: {best['score_price']}/100  |  "
            f"Delivery: {best['score_delivery']}/100  |  "
            f"Warranty: {best['score_warranty']}/100  |  "
            f"Payment Terms: {best['score_payment']}/100", S_BODY))

    amounts = [(v.get("vendor_name") or v["filename"], v["total_amount"]["value"])
               for v in vendor_data_list if "total_amount" in v]
    if amounts:
        cheapest = min(amounts, key=lambda x: x[1])
        priciest = max(amounts, key=lambda x: x[1])
        story.append(Paragraph(
            f"Lowest quote: <b>{_safe_text(cheapest[0])}</b> at {format_usd(cheapest[1])}", S_BODY))
        if len(amounts) > 1:
            story.append(Paragraph(
                f"Potential savings vs highest quote ({_safe_text(priciest[0])} at {format_usd(priciest[1])}): "
                f"<b>{format_usd(priciest[1] - cheapest[1])}</b>", S_BODY))

    if py_res:
        passed = sum(1 for r in py_res if r.get("status") == "PASS")
        story.append(Paragraph(
            f"Compliance score: <b>{passed}/{len(py_res)}</b> rule checks passed", S_BODY))
    story.append(Spacer(1, 6))

    # ── Procurement Scorecard Table ───────────────────────────────────────────
    if vendor_scores:
        story.append(Paragraph("Procurement Scorecard", S_H2))
        sc_hdr  = ["Rank", "Vendor", "Total Score", "Price", "Delivery", "Warranty", "Payment", "Compliance"]
        sc_rows = [sc_hdr]
        for i, vs in enumerate(vendor_scores, 1):
            medal = {1:"#1", 2:"#2", 3:"#3"}.get(i, f"#{i}")
            comp  = "PASS" if vs["compliant"] else f"FAIL ({vs['fail_count']})"
            sc_rows.append([
                medal,
                _safe_text(vs["name"])[:30],
                f"{vs['score']}/100",
                f"{vs['score_price']}/100",
                f"{vs['score_delivery']}/100",
                f"{vs['score_warranty']}/100",
                f"{vs['score_payment']}/100",
                comp,
            ])
        sc_cws = [12*mm, 55*mm, 25*mm, 22*mm, 22*mm, 22*mm, 22*mm, 22*mm]
        sc_tbl = _plain_table(sc_rows, sc_cws)
        sc_cmds = _hdr_style(len(sc_hdr))
        sc_cmds.append(('ALIGN', (2, 0), (-1, -1), 'CENTER'))
        for i in range(1, len(sc_rows)):
            if i % 2 == 0:
                sc_cmds.append(('BACKGROUND', (0, i), (-1, i), ALT_ROW))
        # Green for PASS, red for FAIL in compliance column
        for i, vs in enumerate(vendor_scores, 1):
            col = GREEN if vs["compliant"] else RED
            sc_cmds.append(('TEXTCOLOR', (-1, i), (-1, i), col))
            sc_cmds.append(('FONTNAME',  (-1, i), (-1, i), 'Helvetica-Bold'))
            # Gold for rank 1
            if i == 1:
                sc_cmds.append(('TEXTCOLOR', (0, i), (0, i), rl_colors.HexColor('#d97706')))
                sc_cmds.append(('FONTNAME',  (0, i), (0, i), 'Helvetica-Bold'))
        sc_tbl.setStyle(TableStyle(sc_cmds))
        story.append(sc_tbl)
        story.append(Spacer(1, 8))

    # ── Vendor Comparison Table ───────────────────────────────────────────────
    if vendor_data_list:
        story.append(Paragraph("Vendor Comparison", S_H2))
        n  = len(vendor_data_list)
        lw = 42 * mm                    # label column
        vw = (CW - lw) / n             # equal vendor columns

        fields = [
            ("total_amount",  "Total Amount"),
            ("delivery",      "Delivery Period"),
            ("warranty",      "Warranty Period"),
            ("payment_terms", "Payment Terms"),
        ]
        hdr  = ["Field"] + [(v.get("vendor_name") or v["filename"])[:26] for v in vendor_data_list]
        rows = [hdr]
        for fk, flabel in fields:
            row = [flabel]
            for vd in vendor_data_list:
                if fk in vd:
                    info = vd[fk]
                    if fk == "total_amount":
                        row.append(format_usd(info.get("value", 0)))
                    else:
                        row.append(_pdf_fmt_days(info.get("value")))
                else:
                    row.append("-")
            rows.append(row)

        tbl = _plain_table(rows, [lw] + [vw] * n)
        scmds = _hdr_style(n + 1)
        scmds.append(('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'))  # label col bold
        scmds.append(('ALIGN',    (1, 0), (-1, -1), 'CENTER'))
        # Alternating row colours (manual — never ROWBACKGROUNDS)
        for i in range(1, len(rows)):
            if i % 2 == 0:
                scmds.append(('BACKGROUND', (0, i), (-1, i), ALT_ROW))
        tbl.setStyle(TableStyle(scmds))
        story.append(tbl)
        story.append(Spacer(1, 8))

    # ── Rule Compliance Table ─────────────────────────────────────────────────
    if results.get("rules") and py_res:
        story.append(Paragraph("Rule Compliance Check", S_H2))
        story.append(Paragraph(
            "PASS/FAIL determined by Python arithmetic - not AI.", S_NOTE))

        comp_rows   = [["Rule", "Vendor", "Value", "Limit", "Result"]]
        row_statuses = []

        for rule in results["rules"]:
            rid  = rule.get("rule_id", "")
            desc = rule.get("description", "")[:60]
            lim  = rule.get("threshold_fmt", "N/A")
            for res in py_res:
                if res.get("rule_id") != rid:
                    continue
                status = res.get("status", "?")
                row_statuses.append(status)
                vf = res.get("value_fmt", "N/A")
                df = res.get("diff_fmt", "")
                result_cell = f"{status}  +{df}" if status == "FAIL" and df else status
                comp_rows.append([desc, res.get("vendor", "")[:28], vf, lim, result_cell])

        if len(comp_rows) > 1:
            cws = [70*mm, 55*mm, 30*mm, 30*mm, 28*mm]
            tbl2 = _plain_table(comp_rows, cws)
            scmds2 = _hdr_style(5)
            scmds2.append(('ALIGN', (2, 0), (-1, -1), 'CENTER'))
            for i in range(1, len(comp_rows)):
                if i % 2 == 0:
                    scmds2.append(('BACKGROUND', (0, i), (-1, i), ALT_ROW))
            for i, st in enumerate(row_statuses, 1):
                col  = GREEN if st == "PASS" else RED
                scmds2.append(('TEXTCOLOR', (-1, i), (-1, i), col))
                scmds2.append(('FONTNAME',  (-1, i), (-1, i), 'Helvetica-Bold'))
            tbl2.setStyle(TableStyle(scmds2))
            story.append(tbl2)
            story.append(Spacer(1, 8))

    # ── AI Narrative ──────────────────────────────────────────────────────────
    if narrative and narrative.strip():
        story.append(Paragraph("AI Analysis Summary", S_H2))
        story.append(Paragraph(
            "AI-generated. Use the compliance table above for authoritative decisions.", S_NOTE))
        clean = _safe_text(narrative.strip())
        # Re-apply bold/italic markup AFTER safe_text (which only escaped &<>)
        clean = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', clean)
        clean = re.sub(r'\*(.+?)\*',     r'<i>\1</i>', clean)
        for para in clean.split('\n\n'):
            para = para.strip()
            if para:
                try:
                    story.append(Paragraph(para, S_BODY))
                except Exception:
                    # If paragraph still fails, add as plain text without markup
                    plain = re.sub(r'<[^>]+>', '', para)
                    story.append(Paragraph(_safe_text(plain), S_BODY))

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "Enterprise Compliance Intelligence Agent - Multi-Agent Document Intelligence System",
        ParagraphStyle('rptfoot', fontSize=6, textColor=rl_colors.HexColor('#aaa'),
                       alignment=TA_CENTER)))

    doc.build(story)
    return buf.getvalue()


# ── CSS ───────────────────────────────────────────────────────────────────────

COMPARE_CSS = """
<style>
.cmp-card { background: #11141d; border: 1px solid #1e2535; border-radius: 10px; padding: 16px 18px; margin-bottom: 12px; }
.cmp-card-title { font-family: 'DM Mono', monospace; font-size: 11px; color: #6080b0; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 10px; }
.cmp-vendor-header { font-size: 15px; font-weight: 700; color: #ffffff; margin-bottom: 6px; }
.cmp-field { display: flex; justify-content: space-between; align-items: baseline; padding: 6px 0; border-bottom: 1px solid #1a2030; font-size: 14px; }
.cmp-field:last-child { border-bottom: none; }
.cmp-field-label { color: #8090b0; font-family: 'DM Mono', monospace; font-size: 12px; }
.cmp-field-value { color: #ffffff; font-weight: 600; }
.cmp-field-raw { color: #4060a0; font-size: 11px; font-family: 'DM Mono', monospace; }
.verdict-pass { background: #0a2010; border: 1px solid #16a34a; border-radius: 6px; padding: 8px 12px; margin: 4px 0; display: flex; justify-content: space-between; align-items: center; font-size: 13px; }
.verdict-fail { background: #200a0a; border: 1px solid #dc2626; border-radius: 6px; padding: 8px 12px; margin: 4px 0; display: flex; justify-content: space-between; align-items: center; font-size: 13px; }
.verdict-warn { background: #1a1400; border: 1px solid #ca8a04; border-radius: 6px; padding: 8px 12px; margin: 4px 0; display: flex; justify-content: space-between; align-items: center; font-size: 13px; }
.verdict-label { color: #ffffff; }
.badge-pass { color: #22c55e; font-weight: 700; font-family: 'DM Mono', monospace; font-size: 12px; }
.badge-fail { color: #ef4444; font-weight: 700; font-family: 'DM Mono', monospace; font-size: 12px; }
.badge-warn { color: #eab308; font-weight: 700; font-family: 'DM Mono', monospace; font-size: 12px; }
.amount-big { font-family: 'DM Serif Display', serif; font-size: 24px; font-weight: 400; color: #eab308; }
.amount-raw { font-family: 'DM Mono', monospace; font-size: 11px; color: #4060a0; margin-top: 2px; }
.winner-banner { background: linear-gradient(135deg, #0a2a10, #0f3a18); border: 1px solid #16a34a; border-radius: 8px; padding: 12px 16px; margin-bottom: 16px; font-size: 15px; color: #22c55e; font-weight: 700; }
.exec-summary { background: #0d1220; border: 1px solid #3b82f6; border-radius: 10px; padding: 20px 24px; margin-bottom: 20px; }
.exec-title { font-family: 'DM Serif Display', serif; font-size: 18px; color: #7aaaf8; margin-bottom: 14px; }
.exec-item { display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #1a2535; font-size: 14px; }
.exec-item:last-child { border-bottom: none; }
.exec-label { color: #8090b0; font-family: 'DM Mono', monospace; font-size: 12px; }
.exec-value { color: #ffffff; font-weight: 600; }
</style>
"""


# ── Renderers ─────────────────────────────────────────────────────────────────

def render_executive_summary(results: dict, vendor_data_list: list, comparison_type: str):
    """Render executive summary using vendor_scores (multi-factor procurement scoring)."""
    vendor_scores = results.get("vendor_scores", [])
    amounts = [
        (v.get("vendor_name") or v["filename"], v["total_amount"]["value"])
        for v in vendor_data_list if "total_amount" in v
    ]

    total_rules  = len(results.get("python_results", []))
    passed_rules = sum(1 for r in results.get("python_results", []) if r.get("status") == "PASS")
    failed_rules = total_rules - passed_rules

    st.markdown('<div class="exec-summary">', unsafe_allow_html=True)
    st.markdown('<div class="exec-title">📊 Executive Summary</div>', unsafe_allow_html=True)

    if vendor_scores and comparison_type == "vendor_quote":
        best  = vendor_scores[0]
        tag   = "✅ Recommended (Best Score)" if best["compliant"] else "⚠️ Best Available"
        # Price info
        best_price_vendor = min(amounts, key=lambda x: x[1]) if amounts else None
        worst_price       = max(amounts, key=lambda x: x[1]) if amounts else None
        saving = (worst_price[1] - best_price_vendor[1]) if (best_price_vendor and worst_price) else 0

        st.markdown(
            f'<div class="exec-item">'
            f'<span class="exec-label">{tag}</span>'
            f'<span class="exec-value" style="color:#22c55e">🏆 {_html.escape(best["name"])} '
            f'&nbsp;(Score: {best["score"]}/100)</span>'
            f'</div>',
            unsafe_allow_html=True
        )
        st.markdown(
            f'<div class="exec-item">'
            f'<span class="exec-label">Scoring Breakdown</span>'
            f'<span class="exec-value" style="font-size:12px">'
            f'Price {best["score_price"]}/100 &nbsp;|&nbsp; '
            f'Delivery {best["score_delivery"]}/100 &nbsp;|&nbsp; '
            f'Warranty {best["score_warranty"]}/100 &nbsp;|&nbsp; '
            f'Payment Terms {best["score_payment"]}/100'
            f'</span></div>',
            unsafe_allow_html=True
        )
        if best_price_vendor:
            st.markdown(
                f'<div class="exec-item">'
                f'<span class="exec-label">Lowest Quoted Price</span>'
                f'<span class="exec-value">{_html.escape(best_price_vendor[0])} — {format_usd(best_price_vendor[1])}</span>'
                f'</div>',
                unsafe_allow_html=True
            )
        if saving > 0:
            st.markdown(
                f'<div class="exec-item">'
                f'<span class="exec-label">Savings vs Highest Quote</span>'
                f'<span class="exec-value" style="color:#22c55e">{format_usd(saving)}</span>'
                f'</div>',
                unsafe_allow_html=True
            )
    elif amounts and comparison_type == "vendor_quote":
        winner = min(amounts, key=lambda x: x[1])
        st.markdown(
            f'<div class="exec-item">'
            f'<span class="exec-label">Lowest Quote</span>'
            f'<span class="exec-value" style="color:#22c55e">🏆 {_html.escape(winner[0])} — {format_usd(winner[1])}</span>'
            f'</div>',
            unsafe_allow_html=True
        )

    if total_rules > 0:
        score_color = "#22c55e" if failed_rules == 0 else "#ef4444" if failed_rules > 2 else "#eab308"
        st.markdown(
            f'<div class="exec-item">'
            f'<span class="exec-label">Compliance Score</span>'
            f'<span class="exec-value" style="color:{score_color}">'
            f'{passed_rules}/{total_rules} rules passed</span>'
            f'</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            f'<div class="exec-item">'
            f'<span class="exec-label">Compliance Check</span>'
            f'<span class="exec-value" style="color:#eab308">No numeric rules found in wiki</span>'
            f'</div>',
            unsafe_allow_html=True
        )

    st.markdown(
        f'<div class="exec-item">'
        f'<span class="exec-label">Documents Compared</span>'
        f'<span class="exec-value">{len(vendor_data_list)}</span>'
        f'</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        f'<div class="exec-item">'
        f'<span class="exec-label">Report Generated</span>'
        f'<span class="exec-value">{datetime.now().strftime("%B %d, %Y %H:%M")}</span>'
        f'</div>',
        unsafe_allow_html=True
    )
    st.markdown('</div>', unsafe_allow_html=True)


_MONETARY_KEYWORDS = {
    'price', 'cost', 'amount', 'total', 'value', 'quote', 'usd', 'eur', 'gbp',
    'payment', 'fee', 'charge', 'rate', 'sum', 'bid', 'contract', 'unit', 'grand',
    'invoice', 'subtotal', 'tax', 'vat', 'gst', 'discount', 'net', 'gross',
    'remittance', 'payable', 'receivable', 'budget', 'estimate', 'tariff',
}
_NON_MONETARY_PHRASES = [
    'thank you', 'please find', 'dear ', 'sincerely', 'regards',
    'attached herewith', 'as discussed', 'kindly', 'we are pleased',
    'opportunity to', 'look forward',
]


def _is_monetary_amount(amt: dict) -> bool:
    """Return True only for amounts that look like real monetary values."""
    val = amt.get("value", 0)
    ctx = amt.get("context", "").lower()
    raw = amt.get("raw", "").lower()

    # Skip tiny numbers that are almost never standalone prices
    if val < 10:
        return False

    # Skip amounts whose context line contains clear non-monetary phrases
    if any(phrase in ctx for phrase in _NON_MONETARY_PHRASES):
        return False

    # Keep if raw string has explicit currency symbol
    if any(c in raw for c in ('$', '€', '£', '₹', 'usd', 'eur', 'gbp')):
        return True

    # Keep if context contains a monetary keyword
    if any(kw in ctx for kw in _MONETARY_KEYWORDS):
        return True

    # Keep large values — anything ≥ 1000 is likely a price/amount
    if val >= 1000:
        return True

    return False


def render_amounts_table(vendor_data_list: list):
    st.markdown("#### 💰 All Amounts Found (Python-extracted, exact)")

    for vdata in vendor_data_list:
        vname   = vdata.get("vendor_name") or vdata.get("filename", "Unknown")
        raw_amounts = vdata.get("all_amounts_found", [])
        amounts = [a for a in raw_amounts if _is_monetary_amount(a)]
        if not amounts:
            st.warning(f"{vname}: No monetary amounts found")
            continue

        st.markdown(f'<div class="cmp-card"><div class="cmp-vendor-header">📄 {_html.escape(vname)}</div>', unsafe_allow_html=True)
        for amt in amounts[:15]:
            raw = _html.escape(amt.get("raw", ""))
            val = amt.get("value", 0)
            ctx = _html.escape(amt.get("context", "")[:80])
            st.markdown(
                f'<div class="cmp-field">'
                f'<span class="cmp-field-label">{ctx}</span>'
                f'<div style="text-align:right">'
                f'<div class="cmp-field-value">{format_usd(val)}</div>'
                f'<div class="cmp-field-raw">raw: {raw}</div>'
                f'</div></div>',
                unsafe_allow_html=True
            )
        st.markdown('</div>', unsafe_allow_html=True)


def render_key_fields(vendor_data_list: list):
    if len(vendor_data_list) < 2:
        return
    st.markdown("#### ⚖️ Side-by-Side Comparison")
    fields = ["total_amount", "delivery", "warranty", "payment_terms"]
    field_labels = {
        "total_amount":  "Total Amount (USD)",
        "delivery":      "Delivery Period",
        "warranty":      "Warranty",
        "payment_terms": "Payment Terms",
    }
    cols = st.columns(len(vendor_data_list))
    for i, vdata in enumerate(vendor_data_list):
        vname = vdata.get("vendor_name") or vdata.get("filename", f"Vendor {i+1}")
        with cols[i]:
            st.markdown(f'<div class="cmp-card"><div class="cmp-vendor-header">{_html.escape(vname)}</div>', unsafe_allow_html=True)
            for field in fields:
                label = field_labels.get(field, field)
                if field in vdata:
                    info = vdata[field]
                    if field == "total_amount":
                        val_str = format_usd(info.get("value", 0))
                        raw_str = _html.escape(info.get("raw_label", info.get("raw", ""))[:50])
                        st.markdown(
                            f'<div class="cmp-field">'
                            f'<span class="cmp-field-label">{label}</span>'
                            f'<div style="text-align:right">'
                            f'<div class="amount-big">{val_str}</div>'
                            f'<div class="amount-raw">{raw_str}</div>'
                            f'</div></div>', unsafe_allow_html=True
                        )
                    else:
                        # Use human-readable day format for day fields
                        raw_val = info.get("value")
                        val_str = _pdf_fmt_days(raw_val) if raw_val is not None else "—"
                        raw_str = _html.escape(info.get("raw_label", info.get("raw", ""))[:40])
                        st.markdown(
                            f'<div class="cmp-field">'
                            f'<span class="cmp-field-label">{label}</span>'
                            f'<div style="text-align:right">'
                            f'<span class="cmp-field-value">{val_str}</span>'
                            f'<div class="amount-raw">{raw_str}</div>'
                            f'</div></div>', unsafe_allow_html=True
                        )
                else:
                    st.markdown(
                        f'<div class="cmp-field">'
                        f'<span class="cmp-field-label">{label}</span>'
                        f'<span style="color:#4060a0;font-size:12px">—</span>'
                        f'</div>', unsafe_allow_html=True
                    )
            st.markdown('</div>', unsafe_allow_html=True)


def render_rule_compliance(python_results: list, rules: list, vendor_data_list: list):
    if not rules:
        st.info(
            "No numeric compliance rules were extracted from the knowledge base.\n\n"
            "**Why this happens:** The procurement wiki may contain policy text without "
            "specific numeric thresholds (e.g. 'approval required above $X'), or the rule "
            "format didn't match the parser.\n\n"
            "**Fix:** Add documents with explicit approval thresholds to your wiki "
            "(e.g. 'Purchases above $50,000 require DPC approval')."
        )
        return

    st.markdown("#### 📋 Rule Compliance Check")
    st.caption("PASS/FAIL determined by Python arithmetic — not by AI.")

    for rule in rules:
        rule_id      = rule.get("rule_id", "")
        rule_results = [r for r in python_results if r.get("rule_id") == rule_id]
        if not rule_results:
            continue
        st.markdown(f"**{rule.get('description', 'Rule')}** — Limit: `{rule.get('threshold_fmt', 'N/A')}`")
        for res in rule_results:
            status = res.get("status", "UNKNOWN")
            vendor = res.get("vendor", "")
            val    = res.get("value_fmt", "N/A")
            diff   = res.get("diff_fmt", "")
            if status == "PASS":
                diff_text = f"✓ within limit {diff}" if diff else ""
                st.markdown(
                    f'<div class="verdict-pass">'
                    f'<span class="verdict-label">{_html.escape(vendor)}: {val}</span>'
                    f'<span class="badge-pass">✓ PASS  {diff_text}</span>'
                    f'</div>', unsafe_allow_html=True
                )
            elif status == "FAIL":
                diff_text = f"exceeds by {diff}" if diff else ""
                st.markdown(
                    f'<div class="verdict-fail">'
                    f'<span class="verdict-label">{_html.escape(vendor)}: {val}</span>'
                    f'<span class="badge-fail">✗ FAIL  {diff_text}</span>'
                    f'</div>', unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f'<div class="verdict-warn">'
                    f'<span class="verdict-label">{_html.escape(vendor)}: {val}</span>'
                    f'<span class="badge-warn">⚠ {status}</span>'
                    f'</div>', unsafe_allow_html=True
                )


# ── Main tab renderer ─────────────────────────────────────────────────────────

def render_compare_tab():
    st.markdown(COMPARE_CSS, unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1])
    with col1:
        comparison_type = st.selectbox(
            "Comparison type",
            options=["vendor_quote", "tender", "contract", "invoice"],
            format_func=lambda x: {
                "vendor_quote": "🏷 Vendor Quote Comparison",
                "tender":       "📑 Tender Document Verification",
                "contract":     "📝 Contract Review",
                "invoice":      "🧾 Invoice Verification",
            }.get(x, x)
        )
    with col2:
        department = st.selectbox(
            "Department (for rules lookup)",
            options=["procurement", "finance", "admin", "legal", "all"],
            format_func=lambda x: x.upper()
        )

    st.markdown("#### 📂 Upload Documents")

    captions = {
        "vendor_quote": "Upload 2–5 vendor quotes to compare (PDF, Excel, CSV)",
        "tender":       "Upload the tender document to verify against policy",
        "contract":     "Upload the contract to review for compliance",
        "invoice":      "Upload invoices to verify against purchase orders",
    }
    st.caption(captions.get(comparison_type, "Upload documents to compare"))

    uploaded_files = st.file_uploader(
        "Drop files here",
        accept_multiple_files=True,
        type=["pdf", "xlsx", "xls", "csv", "docx", "doc"],
        label_visibility="collapsed"
    )

    if not uploaded_files:
        st.markdown("""
        <div style="border: 2px dashed #1e2535; border-radius: 10px; padding: 40px; text-align: center; color: #3a4560; margin-top: 12px;">
            <div style="font-size: 32px; margin-bottom: 12px;">📄</div>
            <div style="font-size: 15px;">Drop vendor quotes, tender documents, or contracts here</div>
            <div style="font-size: 12px; margin-top: 6px; color: #2a3550;">Supports PDF, Excel (.xlsx), CSV</div>
        </div>
        """, unsafe_allow_html=True)
        return

    run_btn = st.button("🔍 Run Comparison", type="primary")

    if run_btn:
        with st.spinner("Extracting documents..."):
            vendor_docs  = []
            failed_files = []
            for f in uploaded_files:
                try:
                    file_bytes = f.read()
                    fname_lo   = f.name.lower()
                    # Handle DOCX/DOC by converting to plain text first
                    if fname_lo.endswith(".docx") or fname_lo.endswith(".doc"):
                        try:
                            import docx as _docx
                            import io as _io
                            _wb = _docx.Document(_io.BytesIO(file_bytes))
                            raw_text = "\n".join(p.text for p in _wb.paragraphs if p.text.strip())
                            from extractor import DocumentExtract
                            doc = DocumentExtract(filename=f.name, raw_text=raw_text)
                        except Exception:
                            # Fallback: treat as binary and pass to extractor
                            doc = extract_document(file_bytes, f.name)
                    else:
                        doc = extract_document(file_bytes, f.name)
                    vendor_docs.append(doc)
                except Exception as e:
                    failed_files.append(f.name)
                    st.warning(f"⚠️ Could not read **{f.name}**: {e}")

            if not vendor_docs:
                st.error("All files failed to load. Please check your files.")
                return

        with st.spinner("Loading procurement rules from knowledge base..."):
            wiki_articles = load_wiki_for_compare()

        with st.spinner("Running comparison pipeline..."):
            results = run_comparison(vendor_docs, wiki_articles, comparison_type, department)

        # ── Store in session for PDF download ─────────────────────────────────
        st.session_state["last_comparison_results"] = results
        st.session_state["last_vendor_data"]        = results["vendor_data"]
        st.session_state["last_comparison_type"]    = comparison_type
        st.session_state["last_narrative"]          = results.get("narrative", "")

        # ── Display ───────────────────────────────────────────────────────────
        st.markdown("---")
        st.markdown("## 📊 Comparison Results")

        vendor_data_list = results["vendor_data"]

        # Winner banner
        amounts = [
            (v.get("vendor_name") or v["filename"], v["total_amount"]["value"])
            for v in vendor_data_list if "total_amount" in v
        ]
        # ── Procurement Recommendation Banner ─────────────────────────────────
        vendor_scores = results.get("vendor_scores", [])
        if vendor_scores and comparison_type == "vendor_quote":
            best = vendor_scores[0]   # highest score (compliant first, then by score)
            tag  = "✅ Recommended" if best["compliant"] else "⚠️ Best Available (check compliance)"
            st.markdown(
                f'<div class="winner-banner">'
                f'{tag}: <b>{_html.escape(best["name"])}</b> — '
                f'Score: {best["score"]}/100 '
                f'(Price: {best["score_price"]}/100 · Delivery: {best["score_delivery"]}/100 · '
                f'Warranty: {best["score_warranty"]}/100 · Payment: {best["score_payment"]}/100)'
                f'</div>',
                unsafe_allow_html=True
            )

        # Executive Summary always first
        render_executive_summary(results, vendor_data_list, comparison_type)

        # ── Vendor Scorecard ───────────────────────────────────────────────────
        if vendor_scores and len(vendor_scores) > 1:
            st.markdown("#### 🏅 Procurement Scorecard")
            st.caption("Scoring: Price 40% + Delivery 30% + Warranty 15% + Payment Terms 15%  |  Longer payment terms = better for buyer  |  Shorter delivery = better")
            score_cols = st.columns(len(vendor_scores))
            for idx, vs in enumerate(vendor_scores):
                rank = idx + 1
                medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(rank, f"#{rank}")
                comp_badge = "✅ Compliant" if vs["compliant"] else f"⚠️ {vs['fail_count']} fail(s)"
                with score_cols[idx]:
                    st.markdown(
                        f'<div class="cmp-card">'
                        f'<div class="cmp-vendor-header">{medal} {_html.escape(vs["name"])}</div>'
                        f'<div class="cmp-field"><span class="cmp-field-label">Total Score</span>'
                        f'<span class="cmp-field-value" style="font-size:20px;color:#eab308">{vs["score"]}/100</span></div>'
                        f'<div class="cmp-field"><span class="cmp-field-label">Price Score</span>'
                        f'<span class="cmp-field-value">{vs["score_price"]}/100</span></div>'
                        f'<div class="cmp-field"><span class="cmp-field-label">Delivery Score</span>'
                        f'<span class="cmp-field-value">{vs["score_delivery"]}/100</span></div>'
                        f'<div class="cmp-field"><span class="cmp-field-label">Warranty Score</span>'
                        f'<span class="cmp-field-value">{vs["score_warranty"]}/100</span></div>'
                        f'<div class="cmp-field"><span class="cmp-field-label">Payment Score</span>'
                        f'<span class="cmp-field-value">{vs["score_payment"]}/100</span></div>'
                        f'<div class="cmp-field"><span class="cmp-field-label">Compliance</span>'
                        f'<span class="cmp-field-value">{comp_badge}</span></div>'
                        f'</div>',
                        unsafe_allow_html=True
                    )

        # Result tabs
        r1, r2, r3 = st.tabs(["⚖️ Side-by-Side", "📋 Rule Check", "📝 AI Summary"])

        with r1:
            render_key_fields(vendor_data_list)

        with r2:
            render_rule_compliance(results["python_results"], results["rules"], vendor_data_list)

        with r3:
            narrative = results.get("narrative") or ""
            st.caption("AI-generated analysis. Use Rule Check tab for authoritative compliance decisions.")
            if narrative:
                st.markdown(narrative)
            else:
                st.info("AI analysis could not be generated. Check that LM Studio is running and a model is loaded.")

        # ── Generate & store PDF + text in session state ───────────────────────
        import traceback as _tb
        try:
            _pdf = generate_pdf_report(
                results, vendor_data_list,
                comparison_type, results.get("narrative", "")
            )
            if _pdf:
                st.session_state["last_pdf_bytes"]  = _pdf
                st.session_state["last_pdf_fname"]  = f"comparison_report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
                st.session_state["last_pdf_error"]  = None
            else:
                st.session_state["last_pdf_bytes"]  = None
                st.session_state["last_pdf_error"]  = "reportlab not installed. Run: pip install reportlab"
        except Exception as _pdf_err:
            st.session_state["last_pdf_bytes"] = None
            st.session_state["last_pdf_error"] = f"{_pdf_err}\n{_tb.format_exc()}"

        # Build text report and store
        _lines = [
            "ENTERPRISE COMPLIANCE INTELLIGENCE AGENT",
            f"Document Comparison Report - {comparison_type.replace('_',' ').title()}",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "=" * 60, "",
        ]
        if vendor_scores:
            _lines += ["PROCUREMENT SCORECARD", "-" * 40]
            for i, vs in enumerate(vendor_scores, 1):
                tag = "RECOMMENDED" if i == 1 and vs["compliant"] else ("BEST AVAILABLE" if i == 1 else "")
                _lines.append(f"#{i} {vs['name']}  Score={vs['score']}/100  {tag}")
                _lines.append(f"   Price={vs['score_price']} Delivery={vs['score_delivery']} Warranty={vs['score_warranty']} Payment={vs['score_payment']}")
                comp_str = "PASS" if vs["compliant"] else f"FAIL ({vs['fail_count']} rule(s) failed)"
                _lines.append(f"   Compliance: {comp_str}")
            _lines.append("")
        if results.get("python_results"):
            _lines += ["RULE COMPLIANCE", "-" * 40]
            for _res in results["python_results"]:
                df = f"  (diff: {_res.get('diff_fmt','')})" if _res.get("diff_fmt") else ""
                _lines.append(f"  {_res.get('vendor')}: {_res.get('status')} - {_res.get('value_fmt')}{df}")
            _lines.append("")
        if results.get("narrative"):
            _lines += ["AI ANALYSIS", "-" * 40, results["narrative"]]
        st.session_state["last_txt_report"] = "\n".join(_lines)
        st.session_state["last_txt_fname"]  = f"comparison_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt"

    # ── Download Buttons — OUTSIDE if run_btn: so they survive rerenders ──────
    # These render from session state every time, including when download is clicked.
    if st.session_state.get("last_pdf_bytes") or st.session_state.get("last_txt_report"):
        st.markdown("---")
        st.markdown("#### ⬇️ Download Report")
        dl_col1, dl_col2 = st.columns(2)

        with dl_col1:
            pdf_b   = st.session_state.get("last_pdf_bytes")
            pdf_err = st.session_state.get("last_pdf_error")
            if pdf_b:
                st.download_button(
                    "📄 Download PDF Report",
                    data=bytes(pdf_b),          # ensure plain bytes object
                    file_name=st.session_state.get("last_pdf_fname", "report.pdf"),
                    mime="application/pdf",
                    use_container_width=True,
                    key="pdf_dl",
                )
            elif pdf_err:
                st.error(f"PDF failed: {pdf_err}")
            else:
                st.info("Run the comparison first to generate the PDF.")

        with dl_col2:
            txt = st.session_state.get("last_txt_report", "")
            if txt:
                st.download_button(
                    "📝 Download Text Report",
                    data=txt,
                    file_name=st.session_state.get("last_txt_fname", "report.txt"),
                    mime="text/plain",
                    use_container_width=True,
                    key="txt_dl",
                )
