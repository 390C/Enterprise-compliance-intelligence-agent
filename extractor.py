# extractor.py
"""
SAFE DOCUMENT EXTRACTION ENGINE
---------------------------------
Core rule: Python extracts all numbers, amounts, dates, quantities.
           LLM only reads text meaning and matches clauses.
           Numbers never pass through an LLM prompt for extraction.

This prevents the ChatGPT failure mode where AI rounds, hallucinates,
or misreads currency values like ₹12,50,000 as 1250000 or 12500.
"""
import re
import os
import io
from decimal import Decimal, InvalidOperation
from dataclasses import dataclass, field
from typing import Optional


# ── Indian number format normalizer ──────────────────────────────────────────
# Handles: ₹12,50,000 / Rs.12,50,000 / INR 12,50,000 / 12.50 Lakhs / 12.5 Cr

CURRENCY_PATTERNS = [
    # ₹ symbol with Indian comma format: ₹12,50,000
    (r'[₹Rs\.INR]+\s*([0-9,]+(?:\.[0-9]+)?)', 'INR_COMMA'),
    # Lakhs: 12.5 Lakhs / 12,50,000
    (r'([0-9,]+(?:\.[0-9]+)?)\s*(?:Lakh|Lakhs|L\b)', 'LAKH'),
    # Crores: 1.25 Cr / Crore
    (r'([0-9,]+(?:\.[0-9]+)?)\s*(?:Crore|Crores|Cr\b)', 'CRORE'),
    # Plain number with commas (Indian or international)
    (r'\b([0-9]{1,3}(?:,[0-9]{2,3})+(?:\.[0-9]+)?)\b', 'INR_COMMA'),
]


def indian_number_to_float(raw: str) -> Optional[float]:
    """
    Convert Indian number format string to float.
    ₹12,50,000  → 1250000.0
    12.5 Lakhs  → 1250000.0
    1.25 Crores → 12500000.0
    """
    raw = raw.strip().replace(' ', '').replace('₹', '').replace('Rs.', '').replace('Rs', '').replace('INR', '')
    raw = raw.replace(',', '')  # Remove all commas (works for both Indian and international)
    try:
        return float(raw)
    except ValueError:
        return None


def parse_amount_with_unit(text: str, num_str: str, unit: str) -> Optional[float]:
    """Convert number + unit to raw float value in rupees."""
    val = indian_number_to_float(num_str)
    if val is None:
        return None
    if unit == 'LAKH':
        return val * 100_000
    elif unit == 'CRORE':
        return val * 10_000_000
    else:
        return val


def format_inr(amount: float) -> str:
    """Format float as Indian currency string."""
    if amount >= 10_000_000:
        return f"₹{amount/10_000_000:.2f} Cr"
    elif amount >= 100_000:
        return f"₹{amount/100_000:.2f} L"
    else:
        return f"₹{amount:,.0f}"


# ── Extracted field dataclass ─────────────────────────────────────────────────

@dataclass
class ExtractedField:
    """One extracted data point from a document."""
    label: str           # what it represents: "Total Amount", "Delivery Days"
    raw_text: str        # exact text from document (never modified)
    value: object        # parsed Python value (float, int, str, date)
    value_type: str      # "amount", "number", "date", "text", "percentage"
    page: Optional[int] = None
    row: Optional[int]  = None   # for table data
    confidence: str     = "high" # "high" | "medium" | "low"
    unit: str           = ""     # "INR", "days", "%", "units", etc.


@dataclass
class DocumentExtract:
    """All extracted data from one document."""
    filename: str
    vendor_name: str = ""
    doc_type: str    = ""   # "vendor_quote", "tender", "contract", "invoice"
    fields: list     = field(default_factory=list)   # list of ExtractedField
    tables: list     = field(default_factory=list)   # list of dicts (raw table data)
    raw_text: str    = ""
    page_count: int  = 0


# ── PDF text extractor ────────────────────────────────────────────────────────

def extract_from_pdf(file_bytes: bytes, filename: str) -> DocumentExtract:
    """Extract text and tables from a PDF file."""
    import fitz  # PyMuPDF

    doc = fitz.open(stream=file_bytes, filetype="pdf")
    result = DocumentExtract(filename=filename, page_count=len(doc))

    all_text = []
    for i, page in enumerate(doc):
        text = page.get_text("text")
        if len(text.strip()) < 50:
            # Scanned page — basic OCR
            try:
                import pytesseract
                from PIL import Image
                import numpy as np
                from config import TESSERACT_CMD
                pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
                mat = fitz.Matrix(2.0, 2.0)
                pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                text = pytesseract.image_to_string(img, lang="eng", config="--psm 6")
            except Exception:
                pass
        all_text.append(f"[Page {i+1}]\n{text}")

    result.raw_text = "\n".join(all_text)
    doc.close()
    return result


def extract_from_excel(file_bytes: bytes, filename: str) -> DocumentExtract:
    """
    Extract from Excel with full fallback chain:
    1. Try openpyxl (.xlsx)
    2. Try xlrd (.xls old format)
    3. Try pandas (handles both + CSV-as-xlsx)
    4. Try reading as CSV plaintext
    """
    result = DocumentExtract(filename=filename)

    # ── Attempt 1: openpyxl for .xlsx ────────────────────────────────────────
    try:
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
        all_text_parts = []
        all_tables     = []
        for sheet in wb.worksheets:
            sheet_data = []
            sheet_text = [f"[Sheet: {sheet.title}]"]
            for row in sheet.iter_rows():
                row_values = [str(cell.value) if cell.value is not None else "" for cell in row]
                if any(v.strip() for v in row_values):
                    sheet_text.append(" | ".join(row_values))
                    sheet_data.append(row_values)
            all_text_parts.append("\n".join(sheet_text))
            if sheet_data:
                all_tables.append({"sheet": sheet.title, "rows": sheet_data})
        result.raw_text = "\n\n".join(all_text_parts)
        result.tables   = all_tables
        wb.close()
        return result
    except Exception as e1:
        pass  # fall through to next attempt

    # ── Attempt 2: xlrd for old .xls format ──────────────────────────────────
    try:
        import xlrd
        wb = xlrd.open_workbook(file_contents=file_bytes)
        all_text_parts = []
        all_tables     = []
        for sheet in wb.sheets():
            sheet_data = []
            sheet_text = [f"[Sheet: {sheet.name}]"]
            for row_idx in range(sheet.nrows):
                row_values = [str(sheet.cell_value(row_idx, col)) for col in range(sheet.ncols)]
                if any(v.strip() for v in row_values):
                    sheet_text.append(" | ".join(row_values))
                    sheet_data.append(row_values)
            all_text_parts.append("\n".join(sheet_text))
            if sheet_data:
                all_tables.append({"sheet": sheet.name, "rows": sheet_data})
        result.raw_text = "\n\n".join(all_text_parts)
        result.tables   = all_tables
        return result
    except Exception as e2:
        pass

    # ── Attempt 3: pandas (handles most edge cases) ───────────────────────────
    try:
        import pandas as pd
        # Try xlsx engine first, then xls
        for engine in ['openpyxl', 'xlrd']:
            try:
                dfs = pd.read_excel(io.BytesIO(file_bytes), sheet_name=None, engine=engine)
                all_text_parts = []
                all_tables     = []
                for sheet_name, df in dfs.items():
                    df = df.fillna("")
                    rows = [df.columns.tolist()] + df.values.tolist()
                    rows = [[str(v) for v in row] for row in rows]
                    sheet_text = [f"[Sheet: {sheet_name}]"]
                    for row in rows:
                        if any(v.strip() for v in row):
                            sheet_text.append(" | ".join(row))
                    all_text_parts.append("\n".join(sheet_text))
                    all_tables.append({"sheet": sheet_name, "rows": rows})
                result.raw_text = "\n\n".join(all_text_parts)
                result.tables   = all_tables
                return result
            except Exception:
                continue
    except Exception as e3:
        pass

    # ── Attempt 4: treat as CSV plaintext (last resort) ───────────────────────
    try:
        import csv
        text = file_bytes.decode('utf-8', errors='replace')
        rows = list(csv.reader(text.splitlines()))
        result.raw_text = "\n".join(" | ".join(r) for r in rows if any(v.strip() for v in r))
        result.tables   = [{"sheet": "Sheet1", "rows": rows}]
        return result
    except Exception as e4:
        pass

    # ── Complete failure — return error message as text ───────────────────────
    result.raw_text = (
        f"[ERROR: Could not read {filename}]\n"
        f"The file may be corrupted, password-protected, or in an unsupported format.\n"
        f"Supported formats: .xlsx, .xls, .csv\n"
        f"If the file is password-protected, remove the password first.\n"
        f"If it is a .xls file, resave it as .xlsx in Excel first."
    )
    return result


def extract_from_csv(file_bytes: bytes, filename: str) -> DocumentExtract:
    """Extract from CSV with exact values."""
    import csv

    result = DocumentExtract(filename=filename)
    text_parts = []
    rows = []

    content = file_bytes.decode('utf-8', errors='replace')
    reader  = csv.reader(content.splitlines())
    for row in reader:
        rows.append(row)
        text_parts.append(" | ".join(row))

    result.raw_text = "\n".join(text_parts)
    result.tables   = [{"sheet": "Sheet1", "rows": rows}]
    return result


def extract_document(file_bytes: bytes, filename: str) -> DocumentExtract:
    """
    Route to the correct extractor based on file type.
    Also sniffs file magic bytes to detect files with wrong extensions.
    """
    ext = filename.lower().split('.')[-1]

    # Sniff file type from magic bytes (first 4 bytes)
    magic = file_bytes[:4]
    is_zip   = magic == b'PK\x03\x04'   # .xlsx/.xlsm are ZIP files
    is_cfb   = magic == b'\xd0\xcf\x11\xe0'  # .xls is CFB/OLE2

    if ext == 'pdf' or magic == b'%PDF':
        return extract_from_pdf(file_bytes, filename)
    elif ext in ('xlsx', 'xlsm') or (is_zip and ext not in ('csv',)):
        return extract_from_excel(file_bytes, filename)
    elif ext == 'xls' or is_cfb:
        return extract_from_excel(file_bytes, filename)
    elif ext == 'csv':
        return extract_from_csv(file_bytes, filename)
    else:
        # Unknown — try Excel first, then text
        try:
            return extract_from_excel(file_bytes, filename)
        except Exception:
            result = DocumentExtract(filename=filename)
            result.raw_text = file_bytes.decode('utf-8', errors='replace')
            return result


# ── Number scanner — Python only, zero LLM ───────────────────────────────────

def scan_amounts(text: str) -> list:
    """
    Scan text for all currency amounts using regex.
    Returns list of (raw_text, value_float, context_line).
    Numbers extracted by Python regex — never by LLM.
    """
    results = []
    lines = text.split('\n')

    for line in lines:
        for pattern, unit in CURRENCY_PATTERNS:
            for match in re.finditer(pattern, line, re.IGNORECASE):
                num_str = match.group(1)
                value   = parse_amount_with_unit(text, num_str, unit)
                if value and value > 0:
                    results.append({
                        "raw":     match.group(0).strip(),
                        "value":   value,
                        "context": line.strip(),
                        "unit":    "INR"
                    })
    return results


def scan_numbers(text: str, label_hint: str = "") -> list:
    """Scan for non-currency numbers (days, quantities, percentages)."""
    results = []
    # Percentage
    for m in re.finditer(r'(\d+(?:\.\d+)?)\s*%', text):
        results.append({"raw": m.group(0), "value": float(m.group(1)), "unit": "%"})
    # Days / weeks / months
    for m in re.finditer(r'(\d+)\s*(days?|weeks?|months?)', text, re.IGNORECASE):
        multiplier = {"week": 7, "weeks": 7, "month": 30, "months": 30}.get(m.group(2).lower(), 1)
        results.append({"raw": m.group(0), "value": int(m.group(1)) * multiplier, "unit": "days"})
    return results


# ── Comparison engine — Python compares, LLM interprets ──────────────────────

@dataclass
class ComparisonResult:
    """Result of comparing one field across vendors / against a rule."""
    field_name: str
    rule_text:  str      # the company rule being checked
    rule_limit: object   # extracted rule value (by Python)
    vendors:    dict     # {vendor_name: {"raw": "...", "value": ..., "status": "PASS/FAIL/WARN"}}
    winner:     str      = ""   # vendor with best value
    notes:      str      = ""


def compare_amounts(vendor_values: dict, rule_limit: float, rule_type: str = "max") -> dict:
    """
    Compare vendor amounts against rule limit using Python arithmetic.
    rule_type: "max" (must be <= limit), "min" (must be >= limit)
    Returns {vendor: status_dict}
    """
    results = {}
    best_vendor = None
    best_value  = None

    for vendor, info in vendor_values.items():
        val = info.get("value")
        if val is None:
            results[vendor] = {**info, "status": "UNREADABLE", "diff": None}
            continue

        if rule_type == "max":
            passed = val <= rule_limit
            diff   = rule_limit - val
        else:
            passed = val >= rule_limit
            diff   = val - rule_limit

        results[vendor] = {
            **info,
            "status": "PASS" if passed else "FAIL",
            "diff":   diff,
            "diff_fmt": format_inr(abs(diff)) if diff is not None else ""
        }

        # Track lowest amount winner for cost comparison
        if rule_type == "max":
            if best_value is None or val < best_value:
                best_value  = val
                best_vendor = vendor

    return results, best_vendor
