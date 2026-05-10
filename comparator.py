# comparator.py — Comparison Orchestrator
# Phase 1 (Python only): Extract numbers, amounts, dates via regex
# Phase 2 (LLM): Semantic matching and narrative — never touches raw numbers

import re
import json
import time
from openai import OpenAI
from config import LM_STUDIO_BASE_URL, LM_STUDIO_API_KEY, QUERY_MODEL, TEMPERATURE
from extractor import (
    DocumentExtract, scan_amounts, scan_numbers,
    format_inr, compare_amounts, indian_number_to_float
)

client = OpenAI(base_url=LM_STUDIO_BASE_URL, api_key=LM_STUDIO_API_KEY)


# ── USD formatter ─────────────────────────────────────────────────────────────

def format_usd(value) -> str:
    """Format numeric value as USD."""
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


def call_llm(system: str, user: str, max_tokens: int = 800) -> str:
    for attempt in range(4):
        try:
            resp = client.chat.completions.create(
                model=QUERY_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user",   "content": user},
                ],
                temperature=TEMPERATURE,
                max_tokens=max_tokens,
            )
            raw = resp.choices[0].message.content.strip()
            # Strip thinking tokens
            raw = re.sub(r'<think>[\s\S]*?</think>', '', raw, flags=re.IGNORECASE)
            raw = re.sub(r'<think>[\s\S]*$', '', raw, flags=re.IGNORECASE)
            return raw.strip()
        except Exception as e:
            if "429" in str(e) or "rate" in str(e).lower():
                wait = 10 * (attempt + 1)
                time.sleep(wait)
            else:
                raise
    return ""


# ── Phase 1A: Extract structured fields from vendor document ──────────────────

FIELD_EXTRACTOR_PROMPT = """You are a document field identifier for enterprise procurement.
Given text from a vendor quote, tender, or procurement document, identify which TEXT LABELS correspond to:
- Total amount / grand total / quoted price / total value / contract value
- Unit price / rate per unit / cost per item
- Delivery period / delivery days / lead time / delivery schedule
- Warranty period / guarantee period
- Payment terms / payment conditions / payment schedule
- Vendor name / supplier name / company name / bidder name
- Item / product / service description
- Quantity
- Tax / VAT / GST amount
- Currency (USD, EUR, GBP, etc.)

Return ONLY a JSON object mapping field names to the EXACT TEXT SNIPPETS from the document.
Do NOT compute or modify numbers — return the raw text only.
Example: {"total_amount": "Total Contract Value: USD 1,250,000", "delivery": "Delivery Period: 90 days", "currency": "USD"}

If a field is not found, omit it from the JSON."""


def extract_field_labels(doc: DocumentExtract) -> dict:
    text_sample = doc.raw_text[:3000]
    resp = call_llm(
        FIELD_EXTRACTOR_PROMPT,
        f"Document: {doc.filename}\n\nContent:\n{text_sample}",
        max_tokens=400
    )
    try:
        resp = re.sub(r'```[a-z]*\n?', '', resp).strip().rstrip('`')
        m = re.search(r'\{.*\}', resp, re.DOTALL)
        if m:
            return json.loads(m.group())
    except Exception:
        pass
    return {}


def extract_amounts_flexible(text: str) -> list:
    """
    Extract amounts from text supporting multiple currency formats:
    USD: $1,250,000 or 1,250,000 USD or USD 1,250,000
    EUR: €500,000 or 500,000 EUR
    Generic large numbers that are likely monetary values
    """
    results = []

    # USD patterns
    usd_patterns = [
        r'USD\s*([\d,]+(?:\.\d{1,2})?)',
        r'\$\s*([\d,]+(?:\.\d{1,2})?)',
        r'([\d,]+(?:\.\d{1,2})?)\s*USD',
        r'US\$\s*([\d,]+(?:\.\d{1,2})?)',
    ]
    for pattern in usd_patterns:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            try:
                val = float(m.group(1).replace(',', ''))
                if val > 0:
                    results.append({
                        "value":   val,
                        "raw":     m.group(0),
                        "context": text[max(0, m.start()-30):m.end()+30].strip(),
                        "currency": "USD"
                    })
            except ValueError:
                pass

    # Try the existing INR extractor as fallback (catches plain numbers too)
    try:
        inr_results = scan_amounts(text)
        for r in inr_results:
            # Only add if not already found as USD
            if not any(abs(existing["value"] - r["value"]) < 1 for existing in results):
                results.append(r)
    except Exception:
        pass

    # Sort by value descending
    results.sort(key=lambda x: x["value"], reverse=True)
    return results


def extract_vendor_data(doc: DocumentExtract) -> dict:
    """Full extraction pipeline — Python extracts all numbers."""
    field_labels = extract_field_labels(doc)
    extracted    = {"filename": doc.filename, "raw_fields": field_labels}

    # Amount fields
    for field in ["total_amount", "unit_price", "tax_amount", "base_price"]:
        if field in field_labels:
            amounts = extract_amounts_flexible(field_labels[field])
            if amounts:
                extracted[field] = amounts[0]
                extracted[field]["raw_label"] = field_labels[field]

    # Day fields
    for field in ["delivery", "warranty", "payment_terms"]:
        if field in field_labels:
            nums = scan_numbers(field_labels[field])
            if nums:
                extracted[field] = nums[0]
                extracted[field]["raw_label"] = field_labels[field]

    # Text fields
    for field in ["vendor_name", "item_description", "currency"]:
        if field in field_labels:
            extracted[field] = field_labels[field].strip()

    # Scan full document for all amounts
    all_amounts = extract_amounts_flexible(doc.raw_text)
    extracted["all_amounts_found"] = all_amounts[:20]

    # ── Python-only fallbacks when LLM field extraction missed fields ─────────

    if "total_amount" not in extracted and all_amounts:
        # Use the largest monetary amount found as total
        extracted["total_amount"] = all_amounts[0]

    if "delivery" not in extracted:
        # Broad scan for delivery/lead-time mentions in raw text
        for pattern in [
            r'(?:delivery|lead[\s\-]?time|delivery\s*period|delivery\s*schedule|shipment\s*period)[^.\n]{0,80}?(\d+)\s*(days?|weeks?|months?)',
            r'(\d+)\s*(days?|weeks?|months?)[^.\n]{0,60}(?:delivery|lead[\s\-]?time|shipment)',
            r'deliver(?:ed|y)?\s+(?:within|in)\s+(\d+)\s*(days?|weeks?|months?)',
            r'lead\s*time\s*[:\-]?\s*(\d+)\s*(days?|weeks?|months?)',
        ]:
            m = re.search(pattern, doc.raw_text, re.IGNORECASE)
            if m:
                unit = m.group(2).lower()
                multiplier = {"week": 7, "weeks": 7, "month": 30, "months": 30}.get(unit, 1)
                val_days = int(m.group(1)) * multiplier
                # Sanity-check: real delivery periods are 1–730 days
                if 1 <= val_days <= 730:
                    extracted["delivery"] = {
                        "value": val_days,
                        "unit": "days",
                        "raw": m.group(0).strip(),
                    }
                    break

    if "warranty" not in extracted:
        for pattern in [
            r'(?:warranty|guarantee|defect\s*liability|dlp|dld)[^.\n]{0,80}?(\d+)\s*(days?|weeks?|months?|years?)',
            r'(\d+)\s*(days?|weeks?|months?|years?)[^.\n]{0,60}(?:warranty|guarantee)',
            r'warranty\s*[:\-]?\s*(\d+)\s*(months?|years?|days?)',
            r'guarantee\s*(?:period)?\s*[:\-]?\s*(\d+)\s*(months?|years?|days?)',
        ]:
            m = re.search(pattern, doc.raw_text, re.IGNORECASE)
            if m:
                unit = m.group(2).lower()
                multiplier = {"week": 7, "weeks": 7, "month": 30, "months": 30, "year": 365, "years": 365}.get(unit, 1)
                val_days = int(m.group(1)) * multiplier
                # Sanity-check: real warranty periods are 30–3650 days (1 month – 10 years)
                if 30 <= val_days <= 3650:
                    extracted["warranty"] = {
                        "value": val_days,
                        "unit": "days",
                        "raw": m.group(0).strip(),
                    }
                    break

    if "payment_terms" not in extracted:
        for pattern in [
            r'payment\s*terms?\s*[:\-]?\s*(?:net\s+)?(\d+)\s*(days?)',
            r'(?:payable|payment)\s+within\s+(\d+)\s*(days?)',
            r'\bnet\s*[\-\s]?(\d+)\b',
            r'(\d+)\s*days?\s+(?:from\s+)?(?:invoice|receipt|delivery)',
            r'payment[^.\n]{0,50}?(\d+)\s*days?',
        ]:
            m = re.search(pattern, doc.raw_text, re.IGNORECASE)
            if m:
                val = int(m.group(1))
                # Sanity-check: real payment terms are 7–180 days
                if 7 <= val <= 180:
                    extracted["payment_terms"] = {
                        "value": val,
                        "unit": "days",
                        "raw": m.group(0).strip(),
                    }
                    break

    if "vendor_name" not in extracted:
        # Derive a readable name from the filename as last resort
        name = doc.filename
        for ext in ('.pdf', '.xlsx', '.xls', '.csv'):
            name = name.replace(ext, '')
        extracted["vendor_name"] = name.replace('_', ' ').replace('-', ' ').strip()

    return extracted


# ── Phase 1B: Parse rules from wiki ──────────────────────────────────────────

def load_rules_for_comparison(wiki_articles: dict, comparison_type: str) -> str:
    keywords = {
        "vendor_quote":  ["procurement", "purchase", "vendor", "finance", "approval", "pricing",
                          "evaluation", "payment", "delivery", "contract", "compliance", "threshold",
                          "eligibility", "qualification", "terms"],
        "tender":        ["tender", "procurement", "bid", "evaluation", "eligibility", "delivery",
                          "payment", "compliance", "pricing", "vendor"],
        "contract":      ["contract", "legal", "terms", "compliance", "agreement", "delivery",
                          "payment", "warranty", "penalty"],
        "invoice":       ["finance", "payment", "invoice", "accounts", "procurement", "pricing",
                          "terms"],
    }
    relevant_keywords = keywords.get(comparison_type, ["procurement", "finance"])
    relevant_text     = []

    for fname, content in wiki_articles.items():
        fname_lower = fname.lower()
        if any(kw in fname_lower or kw in content.lower() for kw in relevant_keywords):
            body = re.sub(r'^---[\s\S]*?---\s*', '', content, count=1).strip()
            relevant_text.append(f"[{fname}]\n{body[:2000]}")

    # If no keyword match, use all articles
    if not relevant_text:
        for fname, content in wiki_articles.items():
            body = re.sub(r'^---[\s\S]*?---\s*', '', content, count=1).strip()
            relevant_text.append(f"[{fname}]\n{body[:1000]}")

    return "\n\n---\n\n".join(relevant_text) if relevant_text else ""


RULE_PARSER_PROMPT = """You are a rule parser for enterprise procurement policy documents.
Given policy text, extract SPECIFIC NUMERIC THRESHOLDS and compliance rules.

Look for rules about:
- Approval thresholds (e.g. "purchases above $50,000 require DPC approval")
- Delivery requirements (e.g. "maximum delivery period is 90 days")
- Warranty requirements (e.g. "minimum warranty of 12 months required")
- Payment terms (e.g. "payment within 30 days of invoice")
- Vendor qualification (e.g. "minimum turnover of $1M required")
- Price limits or budget ceilings

Return ONLY a JSON array. Each rule:
{
  "rule_id": "R001",
  "description": "Plain English description",
  "threshold_text": "exact text snippet from policy containing the threshold",
  "field": "total_amount|delivery|warranty|payment_terms|unit_price",
  "direction": "max|min|exact"
}

IMPORTANT:
- Use field name "delivery" (not "delivery_days"), "warranty" (not "warranty_days"), "payment_terms" (not "payment_days").
- Only include rules that have SPECIFIC NUMERIC values.
- Omit vague rules like "must be competitive" with no number.
- If no numeric thresholds are found at all, return empty array: []"""


def _python_extract_rules(wiki_text: str) -> list:
    """
    Pure-Python regex rule extractor.
    Scans wiki text for known numeric threshold patterns.
    No LLM required — runs first so rules always appear even when LLM is slow.
    """
    rules   = []
    seen    = set()
    rid     = [0]   # mutable counter inside closures

    def _add(field, direction, val_raw, unit_str, desc, threshold_text):
        key = f"{field}:{val_raw}:{direction}"
        if key in seen:
            return
        seen.add(key)

        try:
            val = float(str(val_raw).replace(',', ''))
        except ValueError:
            return

        unit_lo = unit_str.lower()
        if 'month' in unit_lo:
            days_val = val * 30
        elif 'year' in unit_lo:
            days_val = val * 365
        elif 'week' in unit_lo:
            days_val = val * 7
        else:
            days_val = val

        threshold_value = days_val if field in ("delivery", "warranty", "payment_terms") else val
        threshold_fmt   = (f"{int(val)} {unit_str}".strip()
                           if unit_str else format_usd(val))

        rules.append({
            "rule_id":        f"R{rid[0]:03d}",
            "description":    desc,
            "threshold_text": threshold_text,
            "field":          field,
            "direction":      direction,
            "threshold_value": threshold_value,
            "threshold_fmt":  threshold_fmt,
        })
        rid[0] += 1

    # ── Pattern bank ─────────────────────────────────────────────────────────
    # Payment terms: direction="min" because LONGER payment period = BETTER for the buyer.
    # A vendor offering Net 45 is giving the buyer more time to pay = preferred over Net 15.
    # Rule: vendor must offer AT LEAST the standard N days.
    checks = [
        # Payment terms: "30 days from the invoice date" → min 30 days required
        (r'payment\s+terms?[^.\n]{0,60}?(\d+)\s*(days?)',
         "payment_terms", "min",
         lambda m: f"Min. payment terms: {m.group(1)} {m.group(2)} (longer is better for buyer)"),

        # Net N payment
        (r'\bnet\s+(\d+)\b',
         "payment_terms", "min",
         lambda m: f"Min. Net {m.group(1)} payment terms"),

        # Payable within N days
        (r'payable\s+within\s+(\d+)\s*(days?)',
         "payment_terms", "min",
         lambda m: f"Min. payment period: {m.group(1)} {m.group(2)}"),

        # Delivery within / maximum delivery N days
        (r'(?:maximum|max|within)\s+delivery[^.\n]{0,60}?(\d+)\s*(days?)',
         "delivery", "max",
         lambda m: f"Maximum delivery period: {m.group(1)} {m.group(2)}"),

        (r'deliver[^.\n]{0,60}?within\s+(\d+)\s*(days?|weeks?)',
         "delivery", "max",
         lambda m: f"Delivery within {m.group(1)} {m.group(2)}"),

        (r'delivery\s+(?:period|timeline|schedule)[^.\n]{0,60}?(\d+)\s*(days?|weeks?)',
         "delivery", "max",
         lambda m: f"Delivery period: {m.group(1)} {m.group(2)}"),

        # Warranty minimum N months/years
        (r'(?:minimum|min)\s+warranty[^.\n]{0,60}?(\d+)\s*(months?|years?|days?)',
         "warranty", "min",
         lambda m: f"Minimum warranty: {m.group(1)} {m.group(2)}"),

        (r'warranty[^.\n]{0,60}?(\d+)\s*(months?|years?)',
         "warranty", "min",
         lambda m: f"Warranty period: {m.group(1)} {m.group(2)}"),

        # Approval threshold: above $X / exceeding $X
        (r'(?:above|over|exceeding)\s+\$\s*([\d,]+)[^.\n]{0,60}?(?:require|need|approval|DPC)',
         "total_amount", "max",
         lambda m: f"Approval required above {format_usd(float(m.group(1).replace(',','')))}"),

        (r'purchases?\s+(?:above|over|exceeding)\s+\$?\s*([\d,]+)',
         "total_amount", "max",
         lambda m: f"Purchase approval threshold: {format_usd(float(m.group(1).replace(',','')))}"),

        # Budget ceiling / price limit
        (r'(?:budget|price\s+limit|ceiling)[^.\n]{0,60}?\$\s*([\d,]+)',
         "total_amount", "max",
         lambda m: f"Budget ceiling: {format_usd(float(m.group(1).replace(',','')))}"),
    ]

    for pattern, field, direction, desc_fn in checks:
        for m in re.finditer(pattern, wiki_text, re.IGNORECASE):
            g1    = m.group(1)
            g2    = m.group(2) if m.lastindex and m.lastindex >= 2 else ""
            desc  = desc_fn(m)
            _add(field, direction, g1, g2, desc, m.group(0).strip())

    return rules


def parse_rules_from_wiki(wiki_text: str) -> list:
    if not wiki_text:
        return []

    # ── Step 1: Python extraction (always runs, no LLM) ──────────────────────
    python_rules = _python_extract_rules(wiki_text)

    # ── Step 2: LLM extraction (supplements Python results) ──────────────────
    llm_rules = []
    try:
        resp = call_llm(RULE_PARSER_PROMPT, f"Policy text:\n{wiki_text[:5000]}", max_tokens=700)
        resp = re.sub(r'```[a-z]*\n?', '', resp).strip().rstrip('`')
        m = re.search(r'\[.*\]', resp, re.DOTALL)
        if m:
            parsed = json.loads(m.group())
            for rule in parsed:
                if "threshold_text" not in rule:
                    continue
                amounts = extract_amounts_flexible(rule["threshold_text"])
                nums    = scan_numbers(rule["threshold_text"])
                if amounts:
                    rule["threshold_value"] = amounts[0]["value"]
                    rule["threshold_fmt"]   = format_usd(amounts[0]["value"])
                elif nums:
                    rule["threshold_value"] = nums[0]["value"]
                    rule["threshold_fmt"]   = f"{nums[0]['value']} {nums[0].get('unit','')}"
                # Normalise field names from LLM
                _FIELD_ALIASES_LOCAL = {
                    "delivery_days": "delivery",
                    "warranty_days": "warranty",
                    "payment_days":  "payment_terms",
                    "payment":       "payment_terms",
                }
                rule["field"] = _FIELD_ALIASES_LOCAL.get(rule.get("field", ""), rule.get("field", "total_amount"))
                if "threshold_value" in rule:
                    llm_rules.append(rule)
    except Exception:
        pass

    # ── Step 3: Merge — Python rules first, then novel LLM rules ─────────────
    seen_keys = {(r["field"], r["threshold_value"]) for r in python_rules}
    for rule in llm_rules:
        key = (rule.get("field"), rule.get("threshold_value"))
        if key not in seen_keys:
            python_rules.append(rule)
            seen_keys.add(key)

    # Re-number rule IDs sequentially
    for i, rule in enumerate(python_rules):
        rule["rule_id"] = f"R{i:03d}"

    return python_rules


# ── Phase 2: Verdict generation ───────────────────────────────────────────────

VERDICT_PROMPT = """You are a senior procurement compliance officer writing an executive comparison report.
You are given vendor data and Python-computed compliance results.

Your job:
1. Write a clear executive summary comparing all vendors
2. Explain WHY each vendor passed or failed each rule
3. Give a clear recommendation with reasoning
4. Flag any risks, missing information, or red flags
5. Note any non-standard terms that need legal review

RULES:
- Do NOT re-compute numbers — use the values already provided
- Do NOT change PASS/FAIL verdicts — already determined by Python
- Format amounts as USD (e.g. $1.25M, $450K)
- Be specific: name the vendor, name the rule, name the value
- Keep it professional and concise (300-500 words)"""


def _fmt_days(val) -> str:
    """Convert a day count to a readable string (e.g. 90 days, 12 months)."""
    try:
        d = int(val)
    except (TypeError, ValueError):
        return "—"
    if d >= 365 and d % 365 == 0:
        return f"{d // 365} year{'s' if d // 365 != 1 else ''}"
    if d >= 30 and d % 30 == 0:
        return f"{d // 30} month{'s' if d // 30 != 1 else ''}"
    return f"{d} days"


def score_vendors(vendor_data: list, python_results: list) -> list:
    """
    Procurement scoring: ranks vendors on price, delivery, warranty, payment terms.
    Returns list of dicts sorted by score desc (best first).

    Scoring logic (higher = better):
      Price:         lower is better  (weight 40%)
      Delivery days: fewer is better  (weight 30%)
      Warranty days: more is better   (weight 15%)
      Payment days:  more is better   (weight 15%)
    """
    if not vendor_data:
        return []

    def _safe(v, field):
        return float(v[field]["value"]) if field in v else None

    # Build raw values per vendor
    entries = []
    for v in vendor_data:
        name    = v.get("vendor_name") or v.get("filename", "Unknown")
        price   = _safe(v, "total_amount")
        deliv   = _safe(v, "delivery")
        warr    = _safe(v, "warranty")
        pay     = _safe(v, "payment_terms")

        # Compliance: pass all rules that have results for this vendor
        vendor_results = [r for r in python_results if r.get("vendor") == name]
        all_pass = all(r.get("status") == "PASS" for r in vendor_results) if vendor_results else True
        fail_count = sum(1 for r in vendor_results if r.get("status") == "FAIL")

        entries.append({
            "name": name, "price": price, "delivery": deliv,
            "warranty": warr, "payment": pay,
            "compliant": all_pass, "fail_count": fail_count,
        })

    def _normalize_min(vals):
        """lower raw → higher score"""
        valid = [v for v in vals if v is not None]
        if not valid or max(valid) == min(valid):
            return {i: 50 for i, v in enumerate(vals)}
        lo, hi = min(valid), max(valid)
        return {i: round(100 * (1 - (v - lo) / (hi - lo))) if v is not None else 0
                for i, v in enumerate(vals)}

    def _normalize_max(vals):
        """higher raw → higher score"""
        valid = [v for v in vals if v is not None]
        if not valid or max(valid) == min(valid):
            return {i: 50 for i, v in enumerate(vals)}
        lo, hi = min(valid), max(valid)
        return {i: round(100 * (v - lo) / (hi - lo)) if v is not None else 0
                for i, v in enumerate(vals)}

    prices   = _normalize_min([e["price"]    for e in entries])
    delivs   = _normalize_min([e["delivery"] for e in entries])
    warrs    = _normalize_max([e["warranty"] for e in entries])
    pays     = _normalize_max([e["payment"]  for e in entries])

    scored = []
    for i, e in enumerate(entries):
        score = (
            0.40 * prices[i] +
            0.30 * delivs[i] +
            0.15 * warrs[i]  +
            0.15 * pays[i]
        )
        scored.append({**e, "score": round(score, 1),
                       "score_price": prices[i], "score_delivery": delivs[i],
                       "score_warranty": warrs[i], "score_payment": pays[i]})

    # Sort: compliant vendors first, then by score
    scored.sort(key=lambda x: (not x["compliant"], -x["score"]))
    return scored


def _python_narrative(vendor_data: list, rules: list, python_results: list) -> str:
    """
    Pure-Python fallback narrative — produced when LLM returns nothing.
    Always shows meaningful data so the AI Summary tab is never blank.
    """
    lines = ["**Comparison Summary**\n"]

    # ── Vendor snapshot ───────────────────────────────────────────────────────
    lines.append("**Vendor Overview:**\n")
    for v in vendor_data:
        name     = v.get("vendor_name") or v.get("filename", "Unknown")
        total    = format_usd(v["total_amount"]["value"]) if "total_amount" in v else "—"
        delivery = _fmt_days(v["delivery"]["value"])      if "delivery"      in v else "—"
        warranty = _fmt_days(v["warranty"]["value"])      if "warranty"      in v else "—"
        payment  = _fmt_days(v["payment_terms"]["value"]) if "payment_terms" in v else "—"
        lines.append(
            f"- **{name}**: Quoted: **{total}** | "
            f"Delivery: {delivery} | Warranty: {warranty} | Payment: {payment}"
        )

    # ── Lowest-quote winner ───────────────────────────────────────────────────
    amounts = [
        (v.get("vendor_name") or v.get("filename", ""), v["total_amount"]["value"])
        for v in vendor_data if "total_amount" in v
    ]
    if len(amounts) > 1:
        winner = min(amounts, key=lambda x: x[1])
        lines.append(
            f"\n**Recommended Vendor (Lowest Quote):** {winner[0]} — {format_usd(winner[1])}"
        )

    # ── Compliance results ────────────────────────────────────────────────────
    if python_results:
        lines.append("\n**Compliance Check Results:**\n")
        for rule in rules:
            rid  = rule.get("rule_id", "")
            desc = rule.get("description", "Rule")
            lim  = rule.get("threshold_fmt", "")
            lines.append(f"*{desc}* — limit: {lim}")
            for res in python_results:
                if res.get("rule_id") != rid:
                    continue
                status = res.get("status", "?")
                icon   = "✓" if status == "PASS" else "✗" if status == "FAIL" else "⚠"
                lines.append(
                    f"  {icon} {res.get('vendor','')}: {res.get('value_fmt','—')} — **{status}**"
                    + (f" ({res.get('diff_fmt','')})" if res.get("diff_fmt") else "")
                )
    else:
        lines.append(
            "\n*No numeric compliance rules could be extracted from the wiki for this comparison type. "
            "Ensure wiki/articles/ contains documents with explicit thresholds "
            "(e.g. 'Payment within 30 days', 'Delivery within 90 days').*"
        )

    return "\n".join(lines)


def generate_comparison_report(vendor_data: list, rules: list, python_results: list) -> str:
    summary = {
        "vendors": [
            {
                "name":          v.get("vendor_name", v["filename"]),
                "total_quoted":  format_usd(v["total_amount"]["value"]) if "total_amount" in v else "Not found",
                "delivery_days": v.get("delivery", {}).get("value", "Not specified"),
                "warranty_days": v.get("warranty", {}).get("value", "Not specified"),
                "payment_terms": v.get("payment_terms", {}).get("raw_label", "Not specified"),
            }
            for v in vendor_data
        ],
        "rules_checked": [
            {
                "rule":    r.get("description"),
                "limit":   r.get("threshold_fmt", "Not parsed"),
                "results": [
                    {
                        "vendor": res.get("vendor"),
                        "value":  res.get("value_fmt"),
                        "status": res.get("status"),
                        "diff":   res.get("diff_fmt", "")
                    }
                    for res in python_results if res.get("rule_id") == r.get("rule_id")
                ]
            }
            for r in rules
        ]
    }
    llm_narrative = call_llm(
        VERDICT_PROMPT,
        f"Comparison data:\n{json.dumps(summary, indent=2)}",
        max_tokens=1400,
    )
    llm_narrative = llm_narrative.strip() if llm_narrative else ""

    # If truncated mid-sentence (ends without punctuation), cut to last complete sentence
    if llm_narrative and llm_narrative[-1] not in ".!?":
        last = max(
            llm_narrative.rfind(". "),
            llm_narrative.rfind(".\n"),
        )
        if last > len(llm_narrative) // 2:
            llm_narrative = llm_narrative[:last + 1]

    # If the LLM returns nothing, fall back to Python-generated summary
    return llm_narrative if llm_narrative else _python_narrative(vendor_data, rules, python_results)


# ── Main orchestrator ─────────────────────────────────────────────────────────

def run_comparison(
    vendor_docs:     list,
    wiki_articles:   dict,
    comparison_type: str,
    department:      str = "all",
) -> dict:

    # Phase 1: Python extraction
    all_vendor_data = [extract_vendor_data(doc) for doc in vendor_docs]

    # Phase 1B: Parse rules
    wiki_text = load_rules_for_comparison(wiki_articles, comparison_type)
    rules     = parse_rules_from_wiki(wiki_text)

    # ── Field-name normaliser (handle legacy LLM output with wrong names) ───────
    _FIELD_ALIASES = {
        "delivery_days": "delivery",
        "warranty_days": "warranty",
        "payment_days":  "payment_terms",
        "payment":       "payment_terms",
    }
    for rule in rules:
        if rule.get("field") in _FIELD_ALIASES:
            rule["field"] = _FIELD_ALIASES[rule["field"]]

    # Fields measured in days — use day formatter, not USD
    _DAY_FIELDS = {"delivery", "warranty", "payment_terms"}

    def _fmt_field_value(field: str, val) -> str:
        if val is None:
            return "N/A"
        if field in _DAY_FIELDS:
            return _fmt_days(val)
        return format_usd(val)

    # Phase 1C: Pure-Python arithmetic comparison (NO compare_amounts — avoids INR formatter)
    python_results = []
    for rule in rules:
        if "threshold_value" not in rule:
            continue

        field     = rule.get("field", "total_amount")
        threshold = float(rule["threshold_value"])
        direction = rule.get("direction", "max")

        for vdata in all_vendor_data:
            vname = vdata.get("vendor_name", vdata["filename"])
            if field not in vdata:
                continue

            val = vdata[field].get("value")
            if val is None:
                python_results.append({
                    "rule_id":   rule["rule_id"],
                    "vendor":    vname,
                    "value_fmt": "N/A",
                    "status":    "UNREADABLE",
                    "diff_fmt":  "",
                })
                continue

            val = float(val)

            # Compare — pure Python, no currency formatter
            if direction == "max":
                passed   = val <= threshold
                abs_diff = abs(threshold - val)
            else:  # "min"
                passed   = val >= threshold
                abs_diff = abs(val - threshold)

            status = "PASS" if passed else "FAIL"

            # Format diff using the correct unit for this field — NEVER INR
            if abs_diff > 0:
                diff_fmt = _fmt_days(abs_diff) if field in _DAY_FIELDS else format_usd(abs_diff)
            else:
                diff_fmt = ""

            python_results.append({
                "rule_id":   rule["rule_id"],
                "vendor":    vname,
                "value_fmt": _fmt_field_value(field, val),
                "status":    status,
                "diff_fmt":  diff_fmt,
            })

    # Phase 2: LLM narrative (only if we have rules or data)
    narrative = ""
    if all_vendor_data:
        narrative = generate_comparison_report(all_vendor_data, rules, python_results)

    vendor_scores = score_vendors(all_vendor_data, python_results)

    return {
        "vendor_data":    all_vendor_data,
        "rules":          rules,
        "python_results": python_results,
        "narrative":      narrative,
        "vendor_scores":  vendor_scores,
        "wiki_text_used": wiki_text[:500] + "..." if len(wiki_text) > 500 else wiki_text,
    }