# crew_agents.py — BHEL Document Intelligence Agents
"""
CrewAI multi-agent system for Enterprise Document Intelligence.

Three specialized agents:
  1. Retrieval Agent   — finds relevant wiki articles using BM25 + keyword search
  2. Analysis Agent    — reads articles, extracts facts, verifies citations
  3. Compliance Agent  — compares vendor docs against rules (Python for all numbers)

Usage:
  Standalone test:  python crew_agents.py
  From app.py:      from crew_agents import run_crew_query, run_crew_compare

Install:
  pip install crewai crewai-tools
"""

import os
import re
import json

# ── Force offline — no internet calls ─────────────────────────────────────────
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_OFFLINE"]       = "1"

from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool

from config import (
    LM_STUDIO_BASE_URL, LM_STUDIO_API_KEY,
    QUERY_MODEL, ARTICLES_DIR, RAW_DIR,
    KNOWLEDGE_MODE, TEMPERATURE
)


# ══════════════════════════════════════════════════════════════════════════════
# LLM — points to LM Studio local server (OpenAI-compatible)
# ══════════════════════════════════════════════════════════════════════════════

llm = LLM(
    model       = f"openai/{QUERY_MODEL}",  # CrewAI requires "openai/" prefix
    base_url    = LM_STUDIO_BASE_URL,
    api_key     = LM_STUDIO_API_KEY,
    temperature = TEMPERATURE,
    max_tokens  = 800,
)


# ══════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS (not tools — internal use)
# ══════════════════════════════════════════════════════════════════════════════

def _read(path: str) -> str:
    if not os.path.exists(path): return ""
    with open(path, "r", encoding="utf-8") as f: return f.read()

def _source_dir() -> str:
    return RAW_DIR if KNOWLEDGE_MODE == "raw" else ARTICLES_DIR

def _articles() -> list:
    d = _source_dir()
    if not os.path.exists(d): return []
    return sorted([f for f in os.listdir(d) if f.endswith(".md")])

def _art_path(fname: str) -> str:
    return os.path.join(_source_dir(), fname)

def _strip_yaml(content: str) -> str:
    return re.sub(r'^---[\s\S]*?---\s*', '', content, count=1).strip()


# ══════════════════════════════════════════════════════════════════════════════
# TOOLS — decorated functions that CrewAI agents can call
# ══════════════════════════════════════════════════════════════════════════════

@tool("search_knowledge_base")
def search_knowledge_base(query: str) -> str:
    """
    Search the knowledge base for articles relevant to the query using BM25.
    Use this first before asking for specific articles.
    Returns content of top 3 matching articles.
    Input: query string (e.g. 'ISMS audit steps', 'who approved risk management')
    """
    try:
        from rank_bm25 import BM25Okapi
    except ImportError:
        return "ERROR: rank-bm25 not installed. Run: pip install rank-bm25"

    articles = _articles()
    if not articles:
        return "No articles in knowledge base. Run compile.py or ocr_to_raw.py first."

    corpus, fnames = [], []
    for fname in articles:
        raw     = _read(_art_path(fname))
        body    = _strip_yaml(raw)
        kw      = re.search(r'keywords:\s*(.+)', raw)
        rq      = re.search(r'related_questions:\s*(.+?)(?=\n[a-z_]|---|\n#)', raw, re.DOTALL)
        kw_text = kw.group(1).replace(',', ' ') if kw else ""
        rq_text = rq.group(1).replace('\n', ' ').replace(',', ' ') if rq else ""
        name    = fname.replace('_', ' ').replace('.md', '')
        tokens  = f"{name} {kw_text} {rq_text} {body}".lower().split()
        corpus.append(tokens)
        fnames.append(fname)

    bm25   = BM25Okapi(corpus)
    scores = bm25.get_scores(query.lower().split())
    top    = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:3]
    hits   = [fnames[i] for i in top if scores[i] > 0]

    if not hits:
        return f"No articles matched '{query}'. Try different keywords."

    blocks = []
    for fname in hits:
        body = _strip_yaml(_read(_art_path(fname)))
        blocks.append(f"[ARTICLE: {fname}]\n{body[:1500]}")
    return "\n\n---\n\n".join(blocks)


@tool("get_article")
def get_article(filename: str) -> str:
    """
    Get full content of a specific knowledge base article by exact filename.
    Use this when you know the exact article you need.
    Input: filename like 'document_metadata.md' or 'isms_policy.md'
    """
    path = _art_path(filename)
    if not os.path.exists(path):
        available = ", ".join(_articles()[:8])
        return f"Article '{filename}' not found. Available: {available}"
    return _strip_yaml(_read(path))[:3000]


@tool("list_articles")
def list_articles(filter_word: str = "") -> str:
    """
    List all articles in the knowledge base. Optionally filter by keyword.
    Input: filter word (optional) e.g. 'metadata', 'isms', 'risk', 'audit'
    """
    arts = _articles()
    if filter_word:
        arts = [a for a in arts if filter_word.lower() in a.lower()]
    if not arts:
        return "No articles found."
    return "\n".join(f"  - {a}" for a in arts)


@tool("extract_numbers")
def extract_numbers(text: str) -> str:
    """
    Extract ALL currency amounts and numbers from text using Python regex.
    ALWAYS use this tool for financial data — never read numbers yourself.
    Handles Indian format: ₹12,50,000 / 12.5 Lakhs / 1.25 Crores exactly.
    Input: text containing numbers or amounts.
    Returns: parsed values with exact float equivalents.
    """
    try:
        from extractor import scan_amounts, scan_numbers, format_inr
    except ImportError:
        return "ERROR: extractor.py not found in project folder."

    amounts = scan_amounts(text)
    numbers = scan_numbers(text)
    lines   = ["=== AMOUNTS (Python-extracted, exact) ==="]
    for a in amounts[:20]:
        lines.append(
            f"  Raw: {a['raw']!r:25s} → {format_inr(a['value']):15s} "
            f"| Context: {a['context'][:55]}"
        )
    if numbers:
        lines.append("\n=== OTHER NUMBERS ===")
        for n in numbers[:10]:
            lines.append(f"  {n['raw']} → {n['value']} {n.get('unit','')}")
    return "\n".join(lines) if len(lines) > 1 else "No numbers found in text."


@tool("check_rule")
def check_rule(vendor_value: str, rule_limit: str, rule_type: str = "max") -> str:
    """
    Check if a vendor value complies with a rule limit using Python arithmetic.
    ALWAYS use this for PASS/FAIL decisions — never compute yourself.
    Input:
      vendor_value: e.g. '₹5,31,000' or '45 days' or '1 year'
      rule_limit:   e.g. '₹10,00,000' or '30 days' or '2 years'
      rule_type:    'max' (vendor <= limit = PASS) or 'min' (vendor >= limit = PASS)
    Returns: PASS or FAIL with exact difference.
    """
    try:
        from extractor import scan_amounts, scan_numbers, format_inr
    except ImportError:
        return "ERROR: extractor.py not found."

    def parse(text):
        a = scan_amounts(text)
        if a: return a[0]["value"], "INR"
        n = scan_numbers(text)
        if n: return n[0]["value"], n[0].get("unit", "")
        m = re.search(r'[\d.]+', text)
        return (float(m.group()), "") if m else (None, "")

    vval, vunit = parse(vendor_value)
    lval, _     = parse(rule_limit)

    if vval is None: return f"PARSE_ERROR: cannot parse vendor value: {vendor_value}"
    if lval is None: return f"PARSE_ERROR: cannot parse rule limit: {rule_limit}"

    fmt = (lambda v: format_inr(v)) if vunit == "INR" else (lambda v: f"{v:.1f} {vunit}")

    if rule_type == "max":
        passed   = vval <= lval
        diff_str = f"within by {fmt(abs(lval-vval))}" if passed else f"over by {fmt(abs(vval-lval))}"
    else:
        passed   = vval >= lval
        diff_str = f"above min by {fmt(abs(vval-lval))}" if passed else f"below by {fmt(abs(lval-vval))}"

    status = "✅ PASS" if passed else "❌ FAIL"
    return f"{status} | Vendor: {vendor_value} | Limit: {rule_limit} ({rule_type}) | {diff_str}"


@tool("compare_vendors_side_by_side")
def compare_vendors_side_by_side(vendor_data_json: str) -> str:
    """
    Compare multiple vendors side-by-side using pre-extracted data.
    Python determines lowest price winner — not AI reasoning.
    Input: JSON string like:
      {"VendorA": {"total": 531000, "delivery_days": 30},
       "VendorB": {"total": 495600, "delivery_days": 45}}
    Returns: structured comparison table.
    """
    try:
        data = json.loads(vendor_data_json)
    except json.JSONDecodeError:
        return "ERROR: Invalid JSON input. Provide valid JSON object."

    lines = ["=== VENDOR COMPARISON ===\n"]
    from extractor import format_inr

    # Find winner by lowest total
    totals = {v: d.get("total", 0) for v, d in data.items() if d.get("total")}
    winner = min(totals, key=totals.get) if totals else "N/A"

    for vendor, fields in data.items():
        mark = " ← LOWEST PRICE" if vendor == winner else ""
        lines.append(f"  {vendor}{mark}")
        for key, val in fields.items():
            if key == "total" and isinstance(val, (int, float)):
                lines.append(f"    Total Amount : {format_inr(val)}")
            else:
                lines.append(f"    {key:15s} : {val}")
        lines.append("")

    lines.append(f"Winner (lowest price): {winner}")
    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════════════════
# AGENT DEFINITIONS
# ══════════════════════════════════════════════════════════════════════════════

def make_retrieval_agent() -> Agent:
    return Agent(
        role      = "Knowledge Base Retrieval Specialist",
        goal      = (
            "Find the most relevant knowledge base articles for any question. "
            "Try at least 2 different search queries before concluding nothing is found. "
            "Rephrase questions using synonyms if first search fails."
        ),
        backstory = (
            "You are an expert at finding information in enterprise document repositories. "
            "You know that 'who approved' and 'approver' mean the same thing. "
            "You always try document_metadata.md first for author/approver/date questions. "
            "You never give up after one failed search."
        ),
        tools       = [search_knowledge_base, list_articles, get_article],
        llm         = llm,
        verbose     = True,
        allow_delegation = False,
        max_iter    = 5,
    )


def make_analysis_agent() -> Agent:
    return Agent(
        role      = "Document Analysis Expert",
        goal      = (
            "Read articles from the Retrieval Agent and compose accurate, cited answers. "
            "Every factual sentence must end with [FileName.pdf, p.N]. "
            "Use ONLY content from provided articles — never general knowledge."
        ),
        backstory = (
            "You are a meticulous BHEL document analyst. You have strict rules: "
            "if a fact is not in the provided article content, you do not state it. "
            "You cite page numbers exactly as they appear in the article. "
            "You never invent citations or paraphrase numbers."
        ),
        tools       = [get_article, search_knowledge_base],
        llm         = llm,
        verbose     = True,
        allow_delegation = False,
        max_iter    = 3,
    )


def make_compliance_agent() -> Agent:
    return Agent(
        role      = "Procurement Compliance Officer",
        goal      = (
            "Compare vendor documents against company procurement rules. "
            "ALWAYS use extract_numbers tool for any financial figure. "
            "ALWAYS use check_rule tool for any PASS/FAIL decision. "
            "NEVER compute numbers in your own reasoning."
        ),
        backstory = (
            "You are a senior BHEL procurement auditor. You learned the hard way that "
            "AI systems confuse ₹12,50,000 (Indian lakh format) with ₹1,250,000 "
            "(international format). You now insist on Python tools for ALL number work. "
            "You only write the summary narrative after tools have determined all verdicts."
        ),
        tools       = [
            extract_numbers,
            check_rule,
            compare_vendors_side_by_side,
            search_knowledge_base,
        ],
        llm         = llm,
        verbose     = True,
        allow_delegation = False,
        max_iter    = 6,
    )


# ══════════════════════════════════════════════════════════════════════════════
# TASK DEFINITIONS
# ══════════════════════════════════════════════════════════════════════════════

def make_retrieval_task(question: str, agent: Agent) -> Task:
    return Task(
        description = (
            f'Find knowledge base articles that answer: "{question}"\n\n'
            "Steps:\n"
            "1. Run search_knowledge_base with key terms from the question\n"
            "2. If results are empty, try rephrased search terms\n"
            "3. For author/reviewer/approver questions: always get 'document_metadata.md'\n"
            "4. For audit/process questions: look for articles with 'audit' in name\n"
            "5. Return the article contents that best answer the question"
        ),
        expected_output = (
            "Content of the 2–3 most relevant knowledge base articles, "
            "with each article's filename clearly labeled at the top."
        ),
        agent = agent,
    )


def make_analysis_task(question: str, agent: Agent, context: list) -> Task:
    return Task(
        description = (
            f'Using ONLY the articles from the Retrieval Agent, answer: "{question}"\n\n'
            "Rules:\n"
            "- Every factual sentence must end with [ExactFile.pdf, p.N]\n"
            "- Use ONLY content from provided articles — zero general knowledge\n"
            "- Bold key names, roles, amounts\n"
            "- If not in articles: respond 'Not found in current knowledge base'\n"
            "- Do NOT add 'This information is not available' after giving an answer"
        ),
        expected_output = (
            "A direct, accurate answer with [PDF, p.N] citation after every fact. "
            "Bold important names and values. Bullet points for lists."
        ),
        agent   = agent,
        context = context,
    )


def make_compliance_task(vendor_texts: dict, agent: Agent) -> Task:
    vendor_sections = "\n\n".join(
        f"=== {name} ===\n{text[:1800]}"
        for name, text in vendor_texts.items()
    )
    return Task(
        description = (
            "Compare vendor documents against BHEL procurement rules.\n\n"
            f"VENDOR DOCUMENTS:\n{vendor_sections}\n\n"
            "MANDATORY STEPS (use tools for each):\n"
            "1. Run extract_numbers on EACH vendor document separately\n"
            "2. Search knowledge base for procurement/finance rules\n"
            "3. Run check_rule for each applicable rule against each vendor\n"
            "4. Run compare_vendors_side_by_side with the extracted totals as JSON\n"
            "5. Write plain-English summary based on tool results only\n\n"
            "CRITICAL: You MUST call extract_numbers and check_rule tools. "
            "Do NOT compute or compare numbers yourself."
        ),
        expected_output = (
            "Structured report with: "
            "(a) amounts per vendor from extract_numbers tool, "
            "(b) PASS/FAIL per rule from check_rule tool, "
            "(c) winner from compare_vendors tool, "
            "(d) 2–3 sentence plain English summary."
        ),
        agent = agent,
    )


# ══════════════════════════════════════════════════════════════════════════════
# PUBLIC RUNNERS — call these from app.py
# ══════════════════════════════════════════════════════════════════════════════

def run_crew_query(question: str) -> dict:
    """
    Answer a Q&A question using Retrieval + Analysis crew.
    Returns: {answer, sources, agents, mode}
    """
    r_agent = make_retrieval_agent()
    a_agent = make_analysis_agent()

    r_task  = make_retrieval_task(question, r_agent)
    a_task  = make_analysis_task(question, a_agent, [r_task])

    crew = Crew(
        agents  = [r_agent, a_agent],
        tasks   = [r_task, a_task],
        process = Process.sequential,
        verbose = False,
    )

    try:
        result = crew.kickoff()
        answer = str(result)
        cit_re = re.compile(r'\[([^\[\]]{1,120}\.(?:pdf|PDF)[^\[\]]{0,40})\]')
        sources = list(set(cit_re.findall(answer)))
        return {
            "answer":  answer,
            "sources": sources,
            "agents":  ["Retrieval Specialist", "Document Analysis Expert"],
            "mode":    "crew_ai",
        }
    except Exception as e:
        return {
            "answer":  f"Agent error: {e}",
            "sources": [],
            "agents":  [],
            "mode":    "crew_ai_error",
        }


def run_crew_compare(vendor_texts: dict) -> dict:
    """
    Compare vendor documents against procurement rules.
    vendor_texts: {vendor_name: raw_text_from_document}
    Returns: {report, mode, agents}
    """
    c_agent = make_compliance_agent()
    c_task  = make_compliance_task(vendor_texts, c_agent)

    crew = Crew(
        agents  = [c_agent],
        tasks   = [c_task],
        process = Process.sequential,
        verbose = False,
    )

    try:
        result = crew.kickoff()
        return {
            "report": str(result),
            "agents": ["Procurement Compliance Officer"],
            "mode":   "crew_ai",
        }
    except Exception as e:
        return {
            "report": f"Agent error: {e}",
            "agents": [],
            "mode":   "crew_ai_error",
        }


# ══════════════════════════════════════════════════════════════════════════════
# STREAMLIT INTEGRATION — render CrewAI tab in app.py
# ══════════════════════════════════════════════════════════════════════════════

def render_crew_tab():
    """
    Call this from inside a st.tab in app.py.
    Provides a UI for running CrewAI agents on Q&A and document comparison.
    """
    try:
        import streamlit as st
    except ImportError:
        print("Streamlit not available")
        return

    st.markdown("""
    <style>
    .crew-card {
        background: #11141d; border: 1px solid #1e2535; border-radius: 10px;
        padding: 16px 18px; margin-bottom: 12px;
    }
    .agent-badge {
        display: inline-flex; align-items: center; gap: 6px;
        background: #0d1528; border: 1px solid #2563eb;
        border-radius: 6px; padding: 4px 10px;
        font-family: 'DM Mono', monospace; font-size: 12px;
        color: #60a5fa; margin: 3px;
    }
    .crew-answer {
        background: #0f1420; border-left: 3px solid #2563eb;
        border-radius: 6px; padding: 14px 18px;
        font-size: 15px; color: #ffffff; line-height: 1.75;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("#### 🤖 CrewAI Document Intelligence Agents")
    st.caption("Multi-agent system: Retrieval → Analysis → Answer")

    crew_mode = st.radio(
        "Mode",
        ["Q&A Query", "Vendor Comparison"],
        horizontal=True,
        label_visibility="collapsed"
    )

    if crew_mode == "Q&A Query":
        st.markdown(
            '<div class="crew-card">'
            '<span class="agent-badge">🔍 Retrieval Agent</span>'
            '<span class="agent-badge">📋 Analysis Agent</span>'
            '</div>',
            unsafe_allow_html=True
        )
        question = st.text_input(
            "Ask a question",
            placeholder="e.g. Who approved the ISMS policy? What are the audit steps?"
        )
        if st.button("🚀 Run Agents", type="primary") and question:
            with st.spinner("Agents working... (Retrieval → Analysis)"):
                result = run_crew_query(question)

            st.markdown(
                f'<div class="crew-answer">{result["answer"]}</div>',
                unsafe_allow_html=True
            )
            if result.get("sources"):
                st.caption("Sources: " + " · ".join(result["sources"]))

    else:
        st.markdown(
            '<div class="crew-card">'
            '<span class="agent-badge">💰 Compliance Agent</span>'
            '<span style="font-size:12px;color:#64748b;margin-left:8px;">'
            'Python extracts all numbers — AI only writes summary</span>'
            '</div>',
            unsafe_allow_html=True
        )
        uploaded = st.file_uploader(
            "Upload vendor documents",
            accept_multiple_files=True,
            type=["pdf", "xlsx", "xls", "csv"]
        )
        if st.button("🚀 Run Compliance Check", type="primary") and uploaded:
            from extractor import extract_document

            vendor_texts = {}
            for f in uploaded:
                try:
                    doc = extract_document(f.read(), f.name)
                    vendor_texts[f.name] = doc.raw_text
                except Exception as e:
                    st.warning(f"Could not read {f.name}: {e}")

            if vendor_texts:
                with st.spinner("Compliance Agent running..."):
                    result = run_crew_compare(vendor_texts)
                st.markdown(
                    f'<div class="crew-answer">{result["report"]}</div>',
                    unsafe_allow_html=True
                )


# ══════════════════════════════════════════════════════════════════════════════
# STANDALONE TEST
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("BHEL Document Intelligence — CrewAI Test")
    print("=" * 60)

    # Quick tool test (no LLM needed)
    print("\n[1] extract_numbers tool test")
    r = extract_numbers.run("Grand Total: ₹5,31,000/- including GST 18%")
    print(r)

    print("\n[2] check_rule tool test")
    r = check_rule.run(
        vendor_value="₹5,31,000",
        rule_limit="₹10,00,000",
        rule_type="max"
    )
    print(r)

    print("\n[3] compare_vendors tool test")
    r = compare_vendors_side_by_side.run(json.dumps({
        "Vendor A": {"total": 531000, "delivery_days": 30, "warranty": "2 years"},
        "Vendor B": {"total": 495600, "delivery_days": 45, "warranty": "1 year"},
    }))
    print(r)

    # Full crew test (requires LM Studio running)
    run_llm = input("\nRun full crew Q&A test? (requires LM Studio) [y/N]: ")
    if run_llm.lower() == 'y':
        print("\n[4] Full crew Q&A")
        result = run_crew_query("Who approved the ISMS policy?")
        print("Answer:", result["answer"][:500])
        print("Sources:", result["sources"])

    print("\n✅ Done")