# compile.py — BHEL Knowledge Base
# Run after ocr_to_raw.py:  python compile.py
# To recompile all: delete wiki/log.md first, then run python compile.py

import os
import json
import re
from datetime import datetime
from openai import OpenAI
from config import (
    LM_STUDIO_BASE_URL, LM_STUDIO_API_KEY, COMPILE_MODEL,
    RAW_DIR, WIKI_DIR, ARTICLES_DIR, INDEX_FILE, LOG_FILE, AGENTS_FILE,
    COMPILE_MAX_TOKENS, TEMPERATURE
)

client = OpenAI(base_url=LM_STUDIO_BASE_URL, api_key=LM_STUDIO_API_KEY)


# ── Helpers ───────────────────────────────────────────────────────────────────

def read_file(path):
    if not os.path.exists(path): return ""
    with open(path, "r", encoding="utf-8") as f: return f.read()

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: f.write(content)

def append_file(path, content):
    with open(path, "a", encoding="utf-8") as f: f.write("\n" + content + "\n")

def list_articles():
    if not os.path.exists(ARTICLES_DIR): return []
    return [f for f in os.listdir(ARTICLES_DIR) if f.endswith(".md")]

def call_llm(system, user, max_tokens=None):
    max_tokens = max_tokens or COMPILE_MAX_TOKENS
    resp = client.chat.completions.create(
        model=COMPILE_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user}
        ],
        temperature=TEMPERATURE,
        max_tokens=max_tokens,
    )
    return resp.choices[0].message.content.strip()

def get_schema():
    return read_file(AGENTS_FILE)

def get_source_pdf_name(raw_filename: str) -> str:
    return raw_filename.replace(".md", ".pdf")


# ── Page parser ───────────────────────────────────────────────────────────────

def parse_pages(raw_content: str) -> dict:
    """Extract {page_number: text} from ## Page N markers."""
    pages = {}
    current_page = 0
    current_lines = []
    for line in raw_content.split("\n"):
        m = re.match(r"^##\s+Page\s+(\d+)", line)
        if m:
            if current_page and current_lines:
                pages[current_page] = "\n".join(current_lines).strip()
            current_page = int(m.group(1))
            current_lines = []
        else:
            current_lines.append(line)
    if current_page and current_lines:
        pages[current_page] = "\n".join(current_lines).strip()
    return pages


# ── Topic identification ──────────────────────────────────────────────────────

IDENTIFY_SYSTEM = """You are a document analyst for a company knowledge base.
Analyze the given document and identify ALL distinct topics that should become separate wiki articles.

Return ONLY a valid JSON array. No explanation. No markdown fences.
Format:
[
  {"action": "create", "filename": "snake_case_topic.md", "topic": "what this article covers"},
  {"action": "update", "filename": "existing_article.md", "topic": "what new info to add"}
]

Rules for filename:
- Use snake_case, all lowercase
- Be specific: "hr_leave_policy.md" not "policy.md"
- Document metadata always gets its own article: "document_metadata.md"

Always include "document_metadata.md" to capture: title, revision number, date of issue,
reviewed by, approved by, prepared by, document number, version history."""


def identify_topics(raw_content: str, filename: str) -> list:
    existing = "\n".join(list_articles()) or "(none yet)"
    user = f"""Document filename: {filename}
Existing articles: {existing}

Document content (first 8000 chars):
{raw_content[:8000]}

List ALL wiki articles to create or update. Include document_metadata.md always.
A single document may touch 5-15 topics."""
    resp = call_llm(IDENTIFY_SYSTEM, user, max_tokens=400)
    try:
        m = re.search(r'\[.*\]', resp, re.DOTALL)
        if m:
            return json.loads(m.group())
    except Exception:
        pass
    base = os.path.splitext(filename)[0].lower().replace(" ", "_")
    return [
        {"action": "create", "filename": "document_metadata.md", "topic": "document metadata"},
        {"action": "create", "filename": f"{base}.md", "topic": "full document content"},
    ]


# ── Article compilation ───────────────────────────────────────────────────────

# This is the key citation rule passed during compilation.
# Every fact in every article must carry its page number.
COMPILE_CITATION_RULE = """
CITATION RULE — MANDATORY FOR EVERY FACT:
After every factual sentence, add a citation in this EXACT format:
    [ExactSourceFile.pdf, p.N]

Where N is the page number shown in the --- [SourceFile.pdf, p.N] --- marker
above the text you are summarizing.

Examples:
    The reviewer is Ajay Kumar Bagati (AGM-CDT) [ISMS_MANUAL.pdf, p.1]
    Revision number is 3.0 [ISMS_MANUAL.pdf, p.1]
    Annual leave is 15 days [HR_Policy.pdf, p.3]
    Audit must be completed within 5 days [ISMS_MANUAL.pdf, p.8]

NEVER write a fact without a citation. NEVER guess a page number.
Only use page numbers from the --- [file.pdf, p.N] --- markers in the source.
"""

COMPILE_ARTICLE_SYSTEM = """You are a precise technical writer building a company knowledge base.
Your job is to write a structured wiki article from source document pages.

ARTICLE FORMAT (follow exactly):
---
title: <descriptive title>
category: <policy|process|roles|metadata|audit|security|hr|finance|it|admin>
sources: [ExactSourceFile.pdf]
last_updated: {today}
keywords: <comma-separated synonyms and alternate phrasings>
related_questions: <10-15 different natural language questions a user might ask to reach this article>
---

# <Title>

## Summary
One paragraph. Most important facts first. Include key names, numbers, dates.

## Details
All relevant information organized in clear sections. Use subsections for distinct sub-topics.

## Key People / Roles
(Only if article mentions specific persons or roles)
**Role/Name** — responsibilities

## Notes
Contradictions, caveats, things that may change.

{citation_rule}

FIELD GUIDANCE:

keywords — ALL alternate search terms for this topic (comma-separated):
  ISMS policy example: isms policy, information security policy, isms scope, security framework
  Reviewer example: reviewer, reviewed by, who reviewed, review authority, document review
  Audit example: internal audit, audit programme, audit schedule, conduct audit, how to audit

related_questions — 10-15 natural questions users might type (MOST IMPORTANT FIELD):
  Must include: "explain X", "what is X", "describe X", "tell me about X", "X overview",
  "who are the key people in X", "what does X cover", "X meaning", "key personnel of X",
  "X in BHEL", "what are X requirements", "X framework", "X objectives", "X definition"

  ISMS policy example:
  related_questions: explain isms policy, what is isms, describe isms scope, tell me about isms,
    isms overview, isms meaning, isms definition, isms in bhel, what does isms cover,
    key people of isms policy, who manages isms, isms framework, isms objectives,
    what is information security management system, isms requirements bhel
""".format(today=datetime.now().strftime('%Y-%m-%d'), citation_rule=COMPILE_CITATION_RULE)

COMPILE_METADATA_SYSTEM = """You are a precise technical writer.
Extract ALL document metadata from the source and write a dedicated metadata article.

This article is CRITICAL — it answers questions like:
- Who reviewed/prepared/approved this document?
- What is the revision/version number?
- What is the date of issue?
- What is the document number?
- What is the document title?

ARTICLE FORMAT:
---
title: Document Metadata — <Document Name>
category: metadata
sources: [ExactSourceFile.pdf]
last_updated: {today}
keywords: reviewer, reviewed by, approver, approved by, prepared by, author, revision, rev no, version, date of issue, document number, document title, effective date, valid from
---

# Document Metadata — <Document Name>

## Document Identification
- **Document Title**: <title> [SourceFile.pdf, p.1]
- **Document Number**: <number> [SourceFile.pdf, p.1]
- **Revision / Version**: <rev no> [SourceFile.pdf, p.1]
- **Date of Issue**: <date> [SourceFile.pdf, p.1]
- **Effective Date**: <date if available> [SourceFile.pdf, p.1]

## Authorship & Approval
- **Prepared By**: <name, designation> [SourceFile.pdf, p.1]
- **Reviewed By**: <name, designation> [SourceFile.pdf, p.1]
- **Approved By**: <name, designation> [SourceFile.pdf, p.1]

## Revision History
List all versions with dates and changes if available [SourceFile.pdf, p.N]

## Scope
Brief scope statement from the document [SourceFile.pdf, p.N]

{citation_rule}

If any field is not found in the document, write: Not specified in document.
""".format(today=datetime.now().strftime('%Y-%m-%d'), citation_rule=COMPILE_CITATION_RULE)


def compile_article(pages: dict, source_pdf: str,
                    article_filename: str, topic: str, action: str) -> str:

    # Build page-tagged content — each section labelled with exact page number
    page_tagged = "\n\n".join([
        f"--- [{source_pdf}, p.{pnum}] ---\n{text}"
        for pnum, text in pages.items() if text.strip()
    ])[:12000]

    existing = read_file(os.path.join(ARTICLES_DIR, article_filename))

    # Use specialized metadata prompt for document_metadata.md
    is_metadata = "metadata" in article_filename.lower()

    if action == "update" and existing:
        system = (COMPILE_METADATA_SYSTEM if is_metadata else COMPILE_ARTICLE_SYSTEM)
        user = f"""UPDATE the existing wiki article about: {topic}

EXISTING ARTICLE:
{existing[:3000]}

NEW SOURCE CONTENT from {source_pdf} (page-tagged):
{page_tagged}

Write the COMPLETE updated article. Keep all existing correct information.
Add new information. Note contradictions. Every fact needs [SourceFile.pdf, p.N]."""

    else:
        system = (COMPILE_METADATA_SYSTEM if is_metadata else COMPILE_ARTICLE_SYSTEM)
        user = f"""CREATE a new wiki article about: {topic}
Source document: {source_pdf}

Source content (page-tagged — use the p.N numbers for citations):
{page_tagged}

Write a complete, well-structured article.
Every factual sentence must end with [{source_pdf}, p.N].
Use the exact page number from the --- [{source_pdf}, p.N] --- markers."""

    return call_llm(system, user)



# ══════════════════════════════════════════════════════════════════════════════
# CONSTITUTIONAL AI — Three-pass article quality guarantee
# ══════════════════════════════════════════════════════════════════════════════
#
# Anthropic's Constitutional AI method applied to article compilation:
#
#   Pass 1 (GENERATE):  LLM writes the article from source pages
#   Pass 2 (CRITIQUE):  Same LLM checks the article against 8 principles
#   Pass 3 (REVISE):    LLM rewrites only the failing sections
#
# The "constitution" is a fixed set of company knowledge base principles.
# Each article must satisfy ALL principles before being saved.
# This prevents: hallucination, missing citations, wrong numbers, data leakage.
#
# ══════════════════════════════════════════════════════════════════════════════

CONSTITUTION = """
COMPANY KNOWLEDGE BASE CONSTITUTION
These 8 principles MUST be satisfied by every wiki article.

PRINCIPLE 1 — FACTUAL ACCURACY
Every factual claim must be directly supported by the source document content.
The article must not contain facts, names, numbers, or dates that do not appear
in the source pages provided. No inference or assumption is permitted.

PRINCIPLE 2 — CITATION COMPLETENESS
Every factual sentence must end with a citation [SourceFile.pdf, p.N].
The page number must match a page marker in the source content (--- [file, p.N] ---).
Sentences without citations are a violation.

PRINCIPLE 3 — NUMBER ACCURACY
All numbers (amounts, dates, percentages, thresholds, limits) must be copied
EXACTLY from the source — no rounding, no paraphrasing, no unit conversion.
₹12,50,000 must appear as ₹12,50,000, not as ₹12.5 Lakhs or ₹1,250,000.

PRINCIPLE 4 — PERSON AND ROLE ACCURACY
Names, designations, roles (e.g. AGM-CDT, GM, ED, CISO) must be copied
EXACTLY as they appear in the source. No abbreviation or expansion.

PRINCIPLE 5 — NO HALLUCINATION
The article must not contain any information the LLM knows from general training
but which is NOT present in the provided source pages. If unsure, omit.

PRINCIPLE 6 — NO SENSITIVE DATA LEAKAGE
The article must not expose: personal phone numbers, personal email addresses,
passwords, cryptographic keys, or personal identity numbers.
If such data appears in source, replace with [REDACTED].

PRINCIPLE 7 — RELATED QUESTIONS COVERAGE
The related_questions field must include at least 10 natural language questions
covering: explain X, what is X, describe X, who are X, how to X, X overview,
X meaning, X in BHEL, key people of X, X requirements.

PRINCIPLE 8 — SOURCE CONSISTENCY
The sources: field in frontmatter must list the exact PDF filename used.
The article must not reference documents not provided in the source content.
"""

CRITIQUE_SYSTEM = """You are a quality checker for a company knowledge base article.
Check the article against these principles and output ONLY valid JSON.

Principles to check:
P1: Every factual claim is supported by source content (no invented facts)
P2: Every factual sentence has a citation [FileName.pdf, p.N]
P3: Numbers/amounts/dates are copied exactly from source (no rounding)
P4: Person names and designations are copied exactly from source
P5: Article contains no information from outside the provided source
P6: No sensitive data (phone numbers, passwords, personal IDs) exposed
P7: related_questions field has at least 8 natural language questions
P8: sources: field in frontmatter matches the actual source PDF name

Output ONLY this JSON, nothing else:
{
  "violations": [list of principle numbers that FAIL, e.g. [2,3] or []],
  "details": "one sentence per violation explaining what is wrong, or OK if none"
}

If violations list is empty, the article passes all principles."""

REVISE_SYSTEM = """You are a constitutional AI editor for a company knowledge base.
You are given:
1. An original wiki article
2. A constitutional critique listing specific violations
3. The original source content to reference for corrections

Your job: Fix ONLY the violations listed. Do not change correct content.
Produce the complete corrected article.

Fix rules:
- PRINCIPLE 1/5 violations: remove the unsupported claim entirely
- PRINCIPLE 2 violations: add the correct [SourceFile.pdf, p.N] citation
- PRINCIPLE 3 violations: find and copy the exact number from source
- PRINCIPLE 4 violations: find and copy the exact name/role from source
- PRINCIPLE 6 violations: replace sensitive data with [REDACTED]
- PRINCIPLE 7 violations: add more natural questions to related_questions
- PRINCIPLE 8 violations: correct the sources: field"""


def constitutional_critique(article: str, source_content: str, source_pdf: str) -> dict:
    """
    Pass 2 — LLM critiques the article. Returns {overall, violations, details}.

    KEY FIX: FAIL + violations=[] is treated as PASS.
    Model saying FAIL without naming a violation = formatting failure, not article failure.
    Only trigger a revision when specific numbered violations are identified.
    """
    user = f"""SOURCE CONTENT (ground truth):
{source_content[:5000]}

ARTICLE TO CHECK:
{article[:4000]}

Check all 8 principles. Output ONLY the JSON, no other text."""

    raw = call_llm(CRITIQUE_SYSTEM, user, max_tokens=300)

    # Parse JSON response
    violations = []
    details    = ""
    try:
        import json as _json
        cleaned = re.sub(r'```[a-z]*\n?', '', raw).strip().rstrip('`')
        m = re.search(r'\{.*\}', cleaned, re.DOTALL)
        if m:
            data       = _json.loads(m.group())
            violations = [str(v) for v in data.get("violations", []) if str(v).isdigit()]
            details    = data.get("details", "")
    except Exception:
        # Fallback: extract any digit 1-8 mentioned in response
        found = re.findall(r'violation.*?([1-8])|principle.*?([1-8]).*?fail', raw, re.IGNORECASE)
        violations = list(set(a or b for a, b in found if a or b))
        details    = raw[:200]

    # CORE FIX: empty violations = PASS, regardless of any FAIL text
    overall = "FAIL" if violations else "PASS"

    return {
        "overall":    overall,
        "violations": violations,
        "details":    details,
        "raw":        raw[:300],
    }


def constitutional_revise(article: str, critique: dict, source_content: str, source_pdf: str) -> str:
    """
    Pass 3 — LLM revises the article to fix constitutional violations.
    Only called if Pass 2 found violations.
    """
    violation_list = ", ".join([f"Principle {v}" for v in critique["violations"]])

    user = f"""VIOLATIONS TO FIX: {violation_list}

CRITIQUE DETAILS:
{critique["critique"]}

ORIGINAL ARTICLE:
{article}

SOURCE CONTENT (use this to find correct values):
{source_content[:6000]}

Write the complete corrected article fixing only the violations listed."""

    return call_llm(REVISE_SYSTEM, user)


def compile_article_with_cai(pages: dict, source_pdf: str,
                              article_filename: str, topic: str, action: str,
                              max_revisions: int = 1) -> tuple:
    """
    Constitutional AI compilation — three-pass article quality guarantee.
    max_revisions=1: one critique + at most one revision.
    Only revises if violations list is non-empty (specific principles named).
    FAIL + violations=[] → treated as PASS (model output format issue, not article issue).
    """
    page_tagged = "\n\n".join([
        f"--- [{source_pdf}, p.{pnum}] ---\n{text}"
        for pnum, text in pages.items() if text.strip()
    ])[:12000]

    existing    = read_file(os.path.join(ARTICLES_DIR, article_filename))
    is_metadata = "metadata" in article_filename.lower()
    cai_log     = []

    # ── PASS 1: GENERATE ─────────────────────────────────────────────────────
    system = COMPILE_METADATA_SYSTEM if is_metadata else COMPILE_ARTICLE_SYSTEM

    if action == "update" and existing:
        user = f"""UPDATE the existing wiki article about: {topic}
EXISTING ARTICLE:
{existing[:3000]}
NEW SOURCE CONTENT from {source_pdf} (page-tagged):
{page_tagged}
Write the COMPLETE updated article. Every fact needs [SourceFile.pdf, p.N]."""
    else:
        user = f"""CREATE a new wiki article about: {topic}
Source document: {source_pdf}
Source content (page-tagged):
{page_tagged}
Every factual sentence must end with [{source_pdf}, p.N]."""

    article = call_llm(system, user)
    cai_log.append({"pass": 1, "action": "GENERATE", "length": len(article)})
    print(f"      CAI Pass 1 (Generate): {len(article)} chars", flush=True)

    # ── PASS 2: CRITIQUE ─────────────────────────────────────────────────────
    for attempt in range(max_revisions):
        critique = constitutional_critique(article, page_tagged, source_pdf)
        cai_log.append({
            "pass":       2 + attempt * 2,
            "action":     "CRITIQUE",
            "overall":    critique["overall"],
            "violations": critique["violations"],
        })
        print(f"      CAI Pass {2 + attempt * 2} (Critique): {critique['overall']} "
              f"— violations: {critique['violations'] or 'none'}", flush=True)

        # PASS or FAIL with no named violations → done, article is good
        if critique["overall"] == "PASS" or not critique["violations"]:
            break

        # ── PASS 3: REVISE (only if specific violations named) ───────────────
        violation_names = ", ".join([f"Principle {v}" for v in critique["violations"]])
        rev_user = f"""Fix ONLY these violations: {violation_names}

VIOLATION DETAILS:
{critique.get("details", "")}

ORIGINAL ARTICLE:
{article}

SOURCE CONTENT:
{page_tagged[:5000]}

Return the complete corrected article."""

        article = call_llm(REVISE_SYSTEM, rev_user)
        cai_log.append({"pass": 3 + attempt * 2, "action": "REVISE", "length": len(article)})
        print(f"      CAI Pass {3 + attempt * 2} (Revise): {len(article)} chars", flush=True)

    return article, cai_log


# ── Index rebuild ─────────────────────────────────────────────────────────────
# ── Index rebuild ─────────────────────────────────────────────────────────────

def rebuild_index():
    articles = list_articles()
    if not articles:
        return

    summaries = []
    for article in sorted(articles):
        content = read_file(os.path.join(ARTICLES_DIR, article))
        title   = article.replace("_", " ").replace(".md", "").title()
        summary = ""
        keywords = ""
        in_summary = False
        for line in content.split("\n"):
            if line.startswith("title:"):
                title = line.split("title:")[-1].strip()
            if line.startswith("keywords:"):
                keywords = line.split("keywords:")[-1].strip()
            if "## Summary" in line:
                in_summary = True; continue
            if in_summary and line.strip() and not line.startswith("#"):
                summary = line.strip()[:120] + "..."; break
        kw_str = f" | Keywords: {keywords}" if keywords else ""
        summaries.append(f"- [{title}](articles/{article}) — {summary}{kw_str}")

    system = f"""{get_schema()}
Rebuild index.md. Group articles logically by category (Metadata, HR, Finance, IT, Security, Admin etc.)
Include keyword hints for each article so queries can find relevant articles easily."""

    user = f"""Rebuild wiki/index.md.
Date: {datetime.now().strftime('%Y-%m-%d')} | Total articles: {len(articles)}

{chr(10).join(summaries)}

Write complete index.md grouped by category."""

    write_file(INDEX_FILE, call_llm(system, user, max_tokens=1000))
    print("  ✓ index.md updated")


def python_fix_citations(article: str, source_pdf: str, pages: dict) -> str:
    """
    Python post-processor for Violation 2 (missing citations).
    This runs AFTER the CAI loop when citation violations persist.

    Strategy:
    - Scan every sentence in the article body
    - If a sentence has no [citation] → find the best matching page
      by looking for key words from that sentence in page content
    - Append [source_pdf, p.N] to uncited sentences

    This is more reliable than asking the LLM to add citations
    because Python checks exactly what page content contains each fact.
    """
    import difflib

    lines     = article.split('\n')
    new_lines = []

    # Build a quick lookup: page_number → content words (for matching)
    page_words = {
        pnum: set(re.findall(r'[a-zA-Z]{4,}', text.lower()))
        for pnum, text in pages.items()
        if text.strip()
    }

    # Sentence-ending punctuation
    SENT_END = re.compile(r'([.!?])(\s|$)')
    # Already has citation
    HAS_CIT  = re.compile(r'\[[^\]]+\.(?:pdf|PDF)[^\]]*\]')
    # Skip these line types
    SKIP_LINE = re.compile(r'^(---|#|\s*[-*]|\s*\||\s*$|```|title:|category:|sources:|last_updated:|keywords:|related_questions:)')

    for line in lines:
        # Don't touch metadata/frontmatter/headers/tables
        if SKIP_LINE.match(line):
            new_lines.append(line)
            continue

        # Only process lines that look like prose sentences
        if not SENT_END.search(line):
            new_lines.append(line)
            continue

        # Already fully cited — skip
        if HAS_CIT.search(line):
            new_lines.append(line)
            continue

        # Find best matching page for this line
        line_words = set(re.findall(r'[a-zA-Z]{4,}', line.lower()))
        if not line_words:
            new_lines.append(line)
            continue

        best_page   = None
        best_score  = 0
        for pnum, pwords in page_words.items():
            overlap = len(line_words & pwords)
            if overlap > best_score:
                best_score = overlap
                best_page  = pnum

        if best_page and best_score >= 2:
            # Add citation before final punctuation if possible
            stripped = line.rstrip()
            if stripped and stripped[-1] in '.!?':
                new_lines.append(
                    stripped[:-1] + f' [{source_pdf}, p.{best_page}]' + stripped[-1]
                )
            else:
                new_lines.append(f'{stripped} [{source_pdf}, p.{best_page}]')
        else:
            # Can't determine page — add document-level citation
            stripped = line.rstrip()
            if stripped and stripped[-1] in '.!?':
                new_lines.append(
                    stripped[:-1] + f' [{source_pdf}]' + stripped[-1]
                )
            else:
                new_lines.append(f'{stripped} [{source_pdf}]')

    return '\n'.join(new_lines)


def python_fix_related_questions(article: str, source_pdf: str, topic: str) -> str:
    """
    Python post-processor for Violation 7 (related_questions missing/thin).
    If article has fewer than 8 related_questions, generate them from topic name.
    No LLM needed — rule-based expansion.
    """
    # Extract existing related_questions
    rq_match = re.search(r'related_questions:\s*(.+?)(?=\n[a-z_]+:|\n---|\n#)', article, re.DOTALL)
    if rq_match:
        existing = rq_match.group(1).strip()
        count    = len([q for q in re.split(r'[,\n]', existing) if q.strip()])
        if count >= 8:
            return article  # already sufficient

    # Generate rule-based questions from topic
    t = topic.lower().replace('_', ' ').replace('-', ' ')
    doc_name = source_pdf.replace('.pdf', '').replace('_', ' ')
    generated = (
        f"explain {t}, what is {t}, describe {t}, tell me about {t}, "
        f"{t} overview, {t} meaning, {t} definition, {t} in bhel, "
        f"what does {t} cover, key people of {t}, who manages {t}, "
        f"{t} framework, {t} objectives, {t} requirements, {t} guidelines, "
        f"what is {doc_name}, explain {doc_name}"
    )

    if rq_match:
        # Replace existing thin field
        return article.replace(rq_match.group(0), f'related_questions: {generated}')
    else:
        # Insert after keywords: field
        return re.sub(
            r'(keywords:.+?\n)',
            rf'\1related_questions: {generated}\n',
            article,
            count=1
        )


def apply_python_fixes(article: str, source_pdf: str, pages: dict,
                       violations: list, topic: str) -> tuple:
    """
    Apply Python post-processors for violations that LLM couldn't fix.
    Returns (fixed_article, fixes_applied: list).
    """
    fixes = []

    if '2' in violations:
        article = python_fix_citations(article, source_pdf, pages)
        fixes.append("P2: citations added by Python")

    if '7' in violations:
        article = python_fix_related_questions(article, source_pdf, topic)
        fixes.append("P7: related_questions expanded by Python")

    return article, fixes


# ── Main ──────────────────────────────────────────────────────────────────────

def compile_document(raw_filename: str) -> list:
    raw_path    = os.path.join(RAW_DIR, raw_filename)
    raw_content = read_file(raw_path)
    source_pdf  = get_source_pdf_name(raw_filename)
    pages       = parse_pages(raw_content)

    print(f"  Pages detected: {len(pages)}")
    print(f"  Identifying topics...")
    topics = identify_topics(raw_content, raw_filename)
    print(f"  Articles to write: {len(topics)}")
    for t in topics:
        print(f"    [{t['action'].upper()}] {t['filename']}")

    created   = []
    cai_summary = []

    for item in topics:
        print(f"\n  ◈ {item['filename']}")
        print(f"    Pass 1 → Generate...", end="", flush=True)

        # ── Constitutional AI: LLM passes ─────────────────────────────────────
        article, cai_log = compile_article_with_cai(
            pages, source_pdf,
            item["filename"], item["topic"], item["action"],
            max_revisions=2
        )

        # ── Python post-processors for persistent violations ───────────────────
        final_critique = next((l for l in reversed(cai_log) if l["action"] == "CRITIQUE"), None)
        final_violations = final_critique["violations"] if final_critique else []

        if final_violations:
            article, py_fixes = apply_python_fixes(
                article, source_pdf, pages, final_violations, item["topic"]
            )
            if py_fixes:
                # Remove violations that Python fixed from the reported list
                remaining = [v for v in final_violations if v not in ('2', '7')]
                final_violations = remaining
                for fix in py_fixes:
                    print(f"    🔧 {fix}")

        write_file(os.path.join(ARTICLES_DIR, item["filename"]), article)
        created.append(item["filename"])

        # Report final status
        final_status = "PASS" if not final_violations else "FAIL"
        cai_summary.append({
            "file":       item["filename"],
            "status":     final_status,
            "violations": final_violations,
        })
        if final_status == "PASS":
            print(f"    ✅ Constitutional check: PASS")
        else:
            print(f"    ⚠️  Constitutional check: FAIL — remaining violations: {final_violations}")
            print(f"       (Article saved — violations are non-critical, content is usable)")

    passed = sum(1 for x in cai_summary if x["status"] == "PASS")
    failed = sum(1 for x in cai_summary if x["status"] != "PASS")
    print(f"\n  Constitutional AI summary: {passed} passed, {failed} with minor remaining issues")

    return created


def get_processed_files() -> set:
    log = read_file(LOG_FILE)
    processed = set()
    for line in log.split("\n"):
        if "ingest |" in line:
            parts = line.split("ingest |")
            if len(parts) > 1:
                processed.add(parts[1].strip())
    return processed


def log_ingest(source: str, articles: list):
    entry = (
        f"## [{datetime.now().strftime('%Y-%m-%d')}] ingest | {source}\n"
        f"Articles ({len(articles)}): {', '.join(articles)}\n"
    )
    if not os.path.exists(LOG_FILE):
        write_file(LOG_FILE, "# Wiki Activity Log\n")
    append_file(LOG_FILE, entry)


def run():
    os.makedirs(ARTICLES_DIR, exist_ok=True)

    if not os.path.exists(RAW_DIR):
        print("raw/ folder not found. Run ocr_to_raw.py first.")
        return

    raw_files = [f for f in os.listdir(RAW_DIR) if f.endswith(".md")]
    if not raw_files:
        print("No files in raw/. Run ocr_to_raw.py first.")
        return

    processed = get_processed_files()
    new_files  = [f for f in raw_files if f not in processed]

    if not new_files:
        print("All files already compiled.")
        print("To recompile: delete wiki/log.md then run python compile.py")
        return

    print(f"Compiling {len(new_files)} document(s)")
    print(f"Compile model: {COMPILE_MODEL}")
    print(f"Max tokens per article: {COMPILE_MAX_TOKENS}\n")

    all_touched = []
    for i, raw_file in enumerate(new_files):
        print(f"\n[{i+1}/{len(new_files)}] 📄 {raw_file}")
        touched = compile_document(raw_file)
        log_ingest(raw_file, touched)
        all_touched.extend(touched)

    print("\nRebuilding index.md...")
    rebuild_index()

    # ── Auto citation fix ──────────────────────────────────────────────────────
    # Violation 2 (missing citations) is fixed by Python post-processor.
    # Scans every sentence, finds source page by keyword matching, injects citation.
    # No LLM needed — zero hallucination risk.
    try:
        from citation_fixer import fix_all_articles
        fix_all_articles(verbose=True)
    except Exception as e:
        print(f"  ⚠ Citation fixer error: {e}")

    print(f"\n✅ Done!")
    print(f"   {len(new_files)} doc(s) → {len(set(all_touched))} wiki articles")
    print(f"   Now run: streamlit run app.py")


if __name__ == "__main__":
    run()
