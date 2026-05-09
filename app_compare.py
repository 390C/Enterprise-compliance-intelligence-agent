# app_compare.py — Document Comparison Module
# Renders the "Document Compare" tab in the main app
# Import and call render_compare_tab() from app.py

import os
import re
import io
import html as _html
import streamlit as st
from extractor import extract_document, scan_amounts, format_inr, indian_number_to_float
from comparator import run_comparison
from config import ARTICLES_DIR, RAW_DIR, KNOWLEDGE_MODE


# ── Load wiki articles ────────────────────────────────────────────────────────

def load_wiki_for_compare() -> dict:
    """Load all available knowledge articles for rule lookup."""
    source = RAW_DIR if KNOWLEDGE_MODE == "raw" else ARTICLES_DIR
    result = {}
    if not os.path.exists(source):
        return result
    for fname in os.listdir(source):
        if fname.endswith(".md"):
            path = os.path.join(source, fname)
            with open(path, "r", encoding="utf-8") as f:
                result[fname] = f.read()
    return result


# ── CSS for compare tab ───────────────────────────────────────────────────────

COMPARE_CSS = """
<style>
.cmp-card {
    background: #11141d;
    border: 1px solid #1e2535;
    border-radius: 10px;
    padding: 16px 18px;
    margin-bottom: 12px;
}
.cmp-card-title {
    font-family: 'DM Mono', monospace;
    font-size: 11px;
    color: #6080b0;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 10px;
}
.cmp-vendor-header {
    font-size: 15px;
    font-weight: 700;
    color: #ffffff;
    margin-bottom: 6px;
}
.cmp-field {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    padding: 6px 0;
    border-bottom: 1px solid #1a2030;
    font-size: 14px;
}
.cmp-field:last-child { border-bottom: none; }
.cmp-field-label { color: #8090b0; font-family: 'DM Mono', monospace; font-size: 12px; }
.cmp-field-value { color: #ffffff; font-weight: 600; }
.cmp-field-raw { color: #4060a0; font-size: 11px; font-family: 'DM Mono', monospace; }

.verdict-pass {
    background: #0a2010;
    border: 1px solid #16a34a;
    border-radius: 6px;
    padding: 8px 12px;
    margin: 4px 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 13px;
}
.verdict-fail {
    background: #200a0a;
    border: 1px solid #dc2626;
    border-radius: 6px;
    padding: 8px 12px;
    margin: 4px 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 13px;
}
.verdict-warn {
    background: #1a1400;
    border: 1px solid #ca8a04;
    border-radius: 6px;
    padding: 8px 12px;
    margin: 4px 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 13px;
}
.verdict-label { color: #ffffff; }
.badge-pass { color: #22c55e; font-weight: 700; font-family: 'DM Mono', monospace; font-size: 12px; }
.badge-fail { color: #ef4444; font-weight: 700; font-family: 'DM Mono', monospace; font-size: 12px; }
.badge-warn { color: #eab308; font-weight: 700; font-family: 'DM Mono', monospace; font-size: 12px; }

.amount-big {
    font-family: 'DM Serif Display', serif;
    font-size: 24px;
    font-weight: 400;
    color: #eab308;
}
.amount-raw {
    font-family: 'DM Mono', monospace;
    font-size: 11px;
    color: #4060a0;
    margin-top: 2px;
}
.winner-banner {
    background: linear-gradient(135deg, #0a2a10, #0f3a18);
    border: 1px solid #16a34a;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 16px;
    font-size: 15px;
    color: #22c55e;
    font-weight: 700;
}
.accuracy-note {
    background: #0d1220;
    border: 1px solid #1e3060;
    border-left: 3px solid #3b82f6;
    border-radius: 6px;
    padding: 10px 14px;
    font-size: 12px;
    color: #6080b0;
    font-family: 'DM Mono', monospace;
    margin-bottom: 16px;
}
</style>
"""


# ── Amount table renderer ─────────────────────────────────────────────────────

def render_amounts_table(vendor_data_list: list):
    """Render all extracted amounts in a safe comparison table."""
    st.markdown("#### 💰 All Amounts Found (Python-extracted, exact)")
    st.markdown('<div class="accuracy-note">🔒 Numbers extracted by Python regex — not by AI. Exact values from your document.</div>', unsafe_allow_html=True)

    # Build comparison data
    for vdata in vendor_data_list:
        vname = vdata.get("vendor_name") or vdata.get("filename", "Unknown")
        amounts = vdata.get("all_amounts_found", [])

        if not amounts:
            st.warning(f"{vname}: No amounts found")
            continue

        st.markdown(f'<div class="cmp-card"><div class="cmp-vendor-header">📄 {_html.escape(vname)}</div>', unsafe_allow_html=True)

        for amt in amounts[:15]:
            raw   = _html.escape(amt.get("raw", ""))
            val   = amt.get("value", 0)
            ctx   = _html.escape(amt.get("context", "")[:80])
            st.markdown(
                f'<div class="cmp-field">'
                f'<span class="cmp-field-label">{ctx}</span>'
                f'<div style="text-align:right">'
                f'<div class="cmp-field-value">{format_inr(val)}</div>'
                f'<div class="cmp-field-raw">raw: {raw}</div>'
                f'</div></div>',
                unsafe_allow_html=True
            )
        st.markdown('</div>', unsafe_allow_html=True)


def render_key_fields(vendor_data_list: list):
    """Side-by-side key field comparison across vendors."""
    if len(vendor_data_list) < 2:
        return

    st.markdown("#### ⚖️ Side-by-Side Comparison")

    fields = ["total_amount", "delivery", "warranty", "payment_terms"]
    field_labels = {
        "total_amount":  "Total Amount",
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
                        val_str = format_inr(info.get("value", 0))
                        raw_str = _html.escape(info.get("raw_label", info.get("raw", "")))
                        st.markdown(
                            f'<div class="cmp-field">'
                            f'<span class="cmp-field-label">{label}</span>'
                            f'<div style="text-align:right">'
                            f'<div class="amount-big">{val_str}</div>'
                            f'<div class="amount-raw">{raw_str[:50]}</div>'
                            f'</div></div>',
                            unsafe_allow_html=True
                        )
                    else:
                        val_str = f"{info.get('value', '?')} {info.get('unit', '')}".strip()
                        raw_str = _html.escape(info.get("raw_label", info.get("raw", ""))[:40])
                        st.markdown(
                            f'<div class="cmp-field">'
                            f'<span class="cmp-field-label">{label}</span>'
                            f'<div style="text-align:right">'
                            f'<span class="cmp-field-value">{val_str}</span>'
                            f'<div class="amount-raw">{raw_str}</div>'
                            f'</div></div>',
                            unsafe_allow_html=True
                        )
                else:
                    st.markdown(
                        f'<div class="cmp-field">'
                        f'<span class="cmp-field-label">{label}</span>'
                        f'<span style="color:#4060a0;font-size:12px">Not found</span>'
                        f'</div>',
                        unsafe_allow_html=True
                    )

            st.markdown('</div>', unsafe_allow_html=True)


def render_rule_compliance(python_results: list, rules: list, vendor_data_list: list):
    """Render rule-by-rule compliance table."""
    if not rules:
        st.info("No numeric rules found in knowledge base for this comparison type. Add procurement policy documents to the wiki.")
        return

    st.markdown("#### 📋 Rule Compliance Check")
    st.markdown('<div class="accuracy-note">🔒 PASS/FAIL determined by Python arithmetic — not by AI judgment.</div>', unsafe_allow_html=True)

    for rule in rules:
        rule_id = rule.get("rule_id", "")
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
                diff_text = f"✓ within limit by {diff}" if diff else ""
                st.markdown(
                    f'<div class="verdict-pass">'
                    f'<span class="verdict-label">{_html.escape(vendor)}: {val}</span>'
                    f'<span class="badge-pass">✓ PASS  {diff_text}</span>'
                    f'</div>',
                    unsafe_allow_html=True
                )
            elif status == "FAIL":
                diff_text = f"exceeds by {diff}" if diff else ""
                st.markdown(
                    f'<div class="verdict-fail">'
                    f'<span class="verdict-label">{_html.escape(vendor)}: {val}</span>'
                    f'<span class="badge-fail">✗ FAIL  {diff_text}</span>'
                    f'</div>',
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f'<div class="verdict-warn">'
                    f'<span class="verdict-label">{_html.escape(vendor)}: {val}</span>'
                    f'<span class="badge-warn">⚠ {status}</span>'
                    f'</div>',
                    unsafe_allow_html=True
                )


# ── Main tab renderer ─────────────────────────────────────────────────────────

def render_compare_tab():
    """Main entry point — call this from inside the Compare tab."""
    st.markdown(COMPARE_CSS, unsafe_allow_html=True)

    st.markdown("""
    <div class="accuracy-note" style="border-left-color: #eab308; margin-bottom: 20px;">
        🔒 <strong>Number Safety</strong>: All amounts, quantities and dates are extracted by Python code — never by AI.
        AI only reads text meaning. This prevents the AI rounding/hallucination problem.
    </div>
    """, unsafe_allow_html=True)

    # ── Settings row ──────────────────────────────────────────────────────────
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
            options=["finance", "procurement", "admin", "it", "hr", "all"],
            format_func=lambda x: x.upper()
        )

    # ── File upload ───────────────────────────────────────────────────────────
    st.markdown("#### 📂 Upload Documents")

    if comparison_type == "vendor_quote":
        st.caption("Upload 2–5 vendor quotes to compare (PDF, Excel, CSV)")
    elif comparison_type == "tender":
        st.caption("Upload the tender document to verify against company rules")
    else:
        st.caption("Upload the document to review")

    uploaded_files = st.file_uploader(
        "Drop files here",
        accept_multiple_files=True,
        type=["pdf", "xlsx", "xls", "csv"],
        label_visibility="collapsed"
    )

    if not uploaded_files:
        st.markdown("""
        <div style="border: 2px dashed #1e2535; border-radius: 10px; padding: 40px; text-align: center; color: #3a4560; margin-top: 12px;">
            <div style="font-size: 32px; margin-bottom: 12px;">📄</div>
            <div style="font-size: 15px;">Drop vendor quotes, tender documents, or invoices here</div>
            <div style="font-size: 12px; margin-top: 6px; color: #2a3550;">Supports PDF, Excel (.xlsx), CSV</div>
        </div>
        """, unsafe_allow_html=True)
        return

    # ── Process uploaded files ────────────────────────────────────────────────
    run_btn = st.button("🔍 Run Comparison", type="primary")

    if run_btn:
        if len(uploaded_files) < 1:
            st.error("Upload at least one document.")
            return

        with st.spinner("Extracting documents (Python mode — numbers are safe)..."):
            vendor_docs = []
            failed_files = []
            for f in uploaded_files:
                try:
                    doc = extract_document(f.read(), f.name)
                    vendor_docs.append(doc)
                except Exception as e:
                    failed_files.append(f.name)
                    st.warning(f"⚠️ Could not read **{f.name}**: {e}\n\n"
                               f"If it is `.xls`, resave as `.xlsx` in Excel first. "
                               f"If password-protected, remove the password first.")

            if failed_files and not vendor_docs:
                st.error("All uploaded files failed to load. Please check the files and try again.")
                return

        with st.spinner("Loading company rules from knowledge base..."):
            wiki_articles = load_wiki_for_compare()

        with st.spinner("Running comparison (AI reads meaning, Python checks numbers)..."):
            results = run_comparison(
                vendor_docs,
                wiki_articles,
                comparison_type,
                department
            )

        # ── Display results ───────────────────────────────────────────────────
        st.markdown("---")
        st.markdown("## 📊 Comparison Results")

        vendor_data_list = results["vendor_data"]

        # Winner banner
        if comparison_type == "vendor_quote" and len(vendor_data_list) > 1:
            amounts = [
                (v.get("vendor_name") or v["filename"], v["total_amount"]["value"])
                for v in vendor_data_list if "total_amount" in v
            ]
            if amounts:
                winner = min(amounts, key=lambda x: x[1])
                st.markdown(
                    f'<div class="winner-banner">🏆 Lowest Quote: {_html.escape(winner[0])} at {format_inr(winner[1])}</div>',
                    unsafe_allow_html=True
                )

        # Tabs for result sections
        r1, r2, r3, r4 = st.tabs(["⚖️ Side-by-Side", "💰 All Amounts", "📋 Rule Check", "📝 AI Summary"])

        with r1:
            render_key_fields(vendor_data_list)

        with r2:
            render_amounts_table(vendor_data_list)

        with r3:
            render_rule_compliance(results["python_results"], results["rules"], vendor_data_list)

        with r4:
            if results["narrative"]:
                # Display narrative but mark it clearly as AI-generated
                st.markdown("""
                <div class="accuracy-note" style="border-left-color: #7c3aed;">
                    ⚠️ This summary is AI-generated. All PASS/FAIL verdicts and amounts in the other tabs are computed by Python and are authoritative.
                    Use this tab for understanding context — not for final decisions.
                </div>
                """, unsafe_allow_html=True)
                st.markdown(results["narrative"])
            else:
                st.info("No company rules found in knowledge base for automated comparison. Add procurement policy documents to the wiki.")
                st.markdown("**Manual comparison data is available in the other tabs.**")

        # Download report
        report_lines = ["BHEL Document Comparison Report", "=" * 50, ""]
        for vdata in vendor_data_list:
            vname = vdata.get("vendor_name") or vdata.get("filename")
            report_lines.append(f"Vendor: {vname}")
            if "total_amount" in vdata:
                report_lines.append(f"  Total Amount (Python-extracted): {format_inr(vdata['total_amount']['value'])}")
                report_lines.append(f"  Raw text: {vdata['total_amount'].get('raw_label', '')}")
            if "delivery" in vdata:
                report_lines.append(f"  Delivery: {vdata['delivery'].get('value')} days")
            report_lines.append("")

        report_lines.append("Rule Compliance:")
        for res in results["python_results"]:
            report_lines.append(f"  {res.get('vendor')}: {res.get('status')} — {res.get('value_fmt')}")

        st.download_button(
            "⬇ Download Report (.txt)",
            data="\n".join(report_lines),
            file_name="comparison_report.txt",
            mime="text/plain"
        )
