# comparator.py
"""
COMPARISON ORCHESTRATOR
-----------------------
Orchestrates document comparison in two strict phases:

Phase 1 (Python only):
  - Extract all text from uploaded documents
  - Scan all numbers, amounts, dates using regex
  - Load relevant company rules from wiki
  - Extract rule limits/thresholds using regex

Phase 2 (LLM):
  - LLM matches document clauses to rule categories (semantic understanding)
  - LLM writes a plain-English verdict summary
  - LLM NEVER extracts or computes numbers — Python already did that

This separation ensures the ₹12,50,000 failure cannot happen.
"""
import re
import json
from openai import OpenAI
from config import LM_STUDIO_BASE_URL, LM_STUDIO_API_KEY, QUERY_MODEL, TEMPERATURE
from extractor import (
    DocumentExtract, scan_amounts, scan_numbers,
    format_inr, compare_amounts, indian_number_to_float
)

client = OpenAI(base_url=LM_STUDIO_BASE_URL, api_key=LM_STUDIO_API_KEY)


def call_llm(system: str, user: str, max_tokens: int = 800) -> str:
    resp = client.chat.completions.create(
        model=QUERY_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
        temperature=TEMPERATURE,
        max_tokens=max_tokens,
    )
    return resp.choices[0].message.content.strip()


# ── Phase 1A: Extract structured fields from a vendor document ────────────────

FIELD_EXTRACTOR_PROMPT = """You are a document field identifier.
Given text from a vendor quote or tender document, identify which TEXT LABELS correspond to:
- Total amount / grand total / quoted price
- Unit price / rate per unit
- Delivery period / delivery days / lead time
- Warranty period
- Payment terms
- Vendor / supplier name
- Item/product description
- Quantity
- Tax / GST amount

Return ONLY a JSON object mapping field names to the EXACT TEXT SNIPPETS from the document.
Do not extract or compute numbers. Return the raw text only.
Example: {"total_amount": "Grand Total: ₹12,50,000/-", "delivery": "Delivery: 45 days"}

If a field is not found, omit it from the JSON."""


def extract_field_labels(doc: DocumentExtract) -> dict:
    """
    Use LLM to identify which text snippets contain which fields.
    LLM returns RAW TEXT SNIPPETS — Python then extracts numbers from those snippets.
    This prevents LLM from touching the number itself.
    """
    # Feed only first 3000 chars to keep it fast
    text_sample = doc.raw_text[:3000]

    resp = call_llm(
        FIELD_EXTRACTOR_PROMPT,
        f"Document: {doc.filename}\n\nContent:\n{text_sample}",
        max_tokens=400
    )

    try:
        # Strip markdown fences if present
        resp = re.sub(r'```[a-z]*\n?', '', resp).strip().rstrip('`')
        m = re.search(r'\{.*\}', resp, re.DOTALL)
        if m:
            return json.loads(m.group())
    except Exception:
        pass
    return {}


def extract_vendor_data(doc: DocumentExtract) -> dict:
    """
    Full extraction pipeline for one vendor document.
    Returns structured data with Python-extracted numbers.
    """
    # Step 1: LLM identifies field labels (text only, no numbers)
    field_labels = extract_field_labels(doc)

    # Step 2: Python scans those text snippets for numbers
    extracted = {"filename": doc.filename, "raw_fields": field_labels}

    # Amount fields — Python extracts
    for field in ["total_amount", "unit_price", "tax_amount", "base_price"]:
        if field in field_labels:
            amounts = scan_amounts(field_labels[field])
            if amounts:
                extracted[field] = amounts[0]   # highest-value match = likely the main amount
                extracted[field]["raw_label"] = field_labels[field]

    # Day fields — Python extracts
    for field in ["delivery", "warranty", "payment_terms"]:
        if field in field_labels:
            nums = scan_numbers(field_labels[field])
            if nums:
                extracted[field] = nums[0]
                extracted[field]["raw_label"] = field_labels[field]

    # Text fields — direct copy, no processing
    for field in ["vendor_name", "item_description"]:
        if field in field_labels:
            extracted[field] = field_labels[field].strip()

    # Also scan full document for all amounts (safety net)
    all_amounts = scan_amounts(doc.raw_text)
    extracted["all_amounts_found"] = all_amounts[:20]  # cap at 20

    return extracted


# ── Phase 1B: Load and parse company rules from wiki ─────────────────────────

def load_rules_for_comparison(wiki_articles: dict, comparison_type: str) -> str:
    """Load relevant wiki articles for the comparison type."""
    keywords = {
        "vendor_quote":  ["procurement", "purchase", "vendor", "finance", "approval"],
        "tender":        ["tender", "procurement", "admin", "gfr", "bid"],
        "contract":      ["contract", "legal", "terms", "compliance"],
        "invoice":       ["finance", "payment", "invoice", "accounts"],
    }

    relevant_keywords = keywords.get(comparison_type, ["procurement", "finance"])
    relevant_text = []

    for fname, content in wiki_articles.items():
        fname_lower = fname.lower()
        if any(kw in fname_lower for kw in relevant_keywords):
            # Strip YAML frontmatter
            body = re.sub(r'^---[\s\S]*?---\s*', '', content, count=1).strip()
            relevant_text.append(f"[{fname}]\n{body[:1500]}")

    return "\n\n---\n\n".join(relevant_text) if relevant_text else ""


RULE_PARSER_PROMPT = """You are a rule parser for company procurement policy.
Given company policy text, extract SPECIFIC NUMERIC THRESHOLDS and rules.
Return ONLY a JSON array of rules. Each rule has:
{
  "rule_id": "R001",
  "description": "Plain English description of the rule",
  "threshold_text": "exact text from policy with the number/limit",
  "field": "total_amount|delivery_days|warranty_days|payment_days|unit_price",
  "direction": "max|min|exact"
}

Only include rules that have specific numeric thresholds. Omit vague rules."""


def parse_rules_from_wiki(wiki_text: str) -> list:
    """
    LLM identifies which policy sentences contain rules.
    Returns raw text of those sentences.
    Python then extracts numbers from those sentences.
    """
    if not wiki_text:
        return []

    resp = call_llm(
        RULE_PARSER_PROMPT,
        f"Policy text:\n{wiki_text[:4000]}",
        max_tokens=600
    )

    try:
        resp = re.sub(r'```[a-z]*\n?', '', resp).strip().rstrip('`')
        m = re.search(r'\[.*\]', resp, re.DOTALL)
        if m:
            rules = json.loads(m.group())
            # Python extracts the actual number from threshold_text
            for rule in rules:
                if "threshold_text" in rule:
                    amounts = scan_amounts(rule["threshold_text"])
                    nums    = scan_numbers(rule["threshold_text"])
                    if amounts:
                        rule["threshold_value"] = amounts[0]["value"]
                        rule["threshold_fmt"]   = format_inr(amounts[0]["value"])
                    elif nums:
                        rule["threshold_value"] = nums[0]["value"]
                        rule["threshold_fmt"]   = f"{nums[0]['value']} {nums[0].get('unit','')}"
            return rules
    except Exception:
        pass
    return []


# ── Phase 2: Compare and generate verdict ────────────────────────────────────

VERDICT_PROMPT = """You are a procurement compliance officer writing a comparison report.
You are given:
1. Extracted vendor data (numbers already computed by Python — these are accurate)
2. Company rules (thresholds already extracted by Python — these are accurate)  
3. Python-computed compliance results (PASS/FAIL already determined)

Your job:
- Write a clear plain-English summary of the comparison
- Explain WHY each vendor passed or failed each rule
- Recommend the best vendor with reasoning
- Flag any risks or missing information

RULES:
- Do NOT re-compute any numbers — they are already computed
- Do NOT change PASS/FAIL verdicts — they are already determined by Python
- Keep amounts in the format shown (₹12.50 L, ₹1.25 Cr etc.)
- Be specific: name the vendor, name the rule, name the amount"""


def generate_comparison_report(
    vendor_data: list,
    rules: list,
    python_results: list,
) -> str:
    """
    LLM writes a plain-English report.
    All PASS/FAIL and number comparisons were already done by Python.
    """
    # Build a clean summary for LLM — no raw numbers to re-process
    summary = {
        "vendors": [
            {
                "name":           v.get("vendor_name", v["filename"]),
                "total_quoted":   format_inr(v["total_amount"]["value"]) if "total_amount" in v else "Not found",
                "delivery_days":  v.get("delivery", {}).get("value", "Not specified"),
                "warranty_days":  v.get("warranty", {}).get("value", "Not specified"),
                "payment_terms":  v.get("payment_terms", {}).get("raw_label", "Not specified"),
            }
            for v in vendor_data
        ],
        "rules_checked": [
            {
                "rule":    r.get("description"),
                "limit":   r.get("threshold_fmt", "Not parsed"),
                "results": [
                    {
                        "vendor":  res.get("vendor"),
                        "value":   res.get("value_fmt"),
                        "status":  res.get("status"),
                        "diff":    res.get("diff_fmt", "")
                    }
                    for res in python_results if res.get("rule_id") == r.get("rule_id")
                ]
            }
            for r in rules
        ]
    }

    return call_llm(
        VERDICT_PROMPT,
        f"Comparison data:\n{json.dumps(summary, indent=2)}",
        max_tokens=800
    )


# ── Main orchestrator ─────────────────────────────────────────────────────────

def run_comparison(
    vendor_docs: list,        # list of DocumentExtract
    wiki_articles: dict,      # {filename: content} from wiki
    comparison_type: str,     # "vendor_quote", "tender", etc.
    department: str = "all",  # department namespace
) -> dict:
    """
    Full comparison pipeline.
    Returns structured results dict for display.
    """

    # ── Phase 1: Python extraction (no LLM for numbers) ──────────────────────
    all_vendor_data = []
    for doc in vendor_docs:
        data = extract_vendor_data(doc)
        all_vendor_data.append(data)

    # ── Phase 1B: Parse company rules from wiki ───────────────────────────────
    wiki_text = load_rules_for_comparison(wiki_articles, comparison_type)
    rules     = parse_rules_from_wiki(wiki_text)

    # ── Phase 1C: Python arithmetic comparison ────────────────────────────────
    python_results = []
    for rule in rules:
        if "threshold_value" not in rule:
            continue

        vendor_values = {}
        for vdata in all_vendor_data:
            vname = vdata.get("vendor_name", vdata["filename"])
            field = rule.get("field", "total_amount")
            if field in vdata:
                val = vdata[field].get("value")
                vendor_values[vname] = {
                    "value":    val,
                    "raw":      vdata[field].get("raw", ""),
                    "value_fmt": format_inr(val) if val else "N/A"
                }

        if vendor_values:
            results, winner = compare_amounts(
                vendor_values,
                rule["threshold_value"],
                rule.get("direction", "max")
            )
            for vendor, res in results.items():
                python_results.append({
                    "rule_id":   rule["rule_id"],
                    "vendor":    vendor,
                    "value_fmt": res.get("value_fmt", "N/A"),
                    "status":    res.get("status", "UNKNOWN"),
                    "diff_fmt":  res.get("diff_fmt", ""),
                })

    # ── Phase 2: LLM writes verdict (no numbers to extract) ──────────────────
    narrative = ""
    if rules:
        narrative = generate_comparison_report(all_vendor_data, rules, python_results)

    # ── Build display data ────────────────────────────────────────────────────
    return {
        "vendor_data":      all_vendor_data,
        "rules":            rules,
        "python_results":   python_results,
        "narrative":        narrative,
        "wiki_text_used":   wiki_text[:500] + "..." if len(wiki_text) > 500 else wiki_text,
    }
