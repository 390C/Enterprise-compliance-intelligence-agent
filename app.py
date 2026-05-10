# app.py — Enterprise Compliance Intelligence Agent
# BM25 Hybrid + Constitutional AI + Cross-Encoder Rerank
# Run: streamlit run app.py

import os
import re
import html as _html
import numpy as np
from datetime import datetime
from openai import OpenAI
import streamlit as st
try:
    from app_compare import render_compare_tab
    HAS_COMPARE = True
except Exception as _e:
    HAS_COMPARE = False
from config import (
    LM_STUDIO_BASE_URL, LM_STUDIO_API_KEY, QUERY_MODEL,
    ARTICLES_DIR, INDEX_FILE, LOG_FILE, AGENTS_FILE, RAW_DIR,
    QUERY_MAX_TOKENS, SELECTOR_MAX_TOKENS, TEMPERATURE, KNOWLEDGE_MODE
)

client = OpenAI(base_url=LM_STUDIO_BASE_URL, api_key=LM_STUDIO_API_KEY)

MAX_CHARS_PER_ARTICLE   = 2000   # increased for better explanation answers
MAX_CANDIDATE_ARTICLES  = 6
MAX_FINAL_ARTICLES      = 3

st.set_page_config(
    page_title="Enterprise Compliance Intelligence Agent",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Mono:wght@400;500&family=DM+Sans:wght@300;400;500;600&display=swap');
html, body, [data-testid="stApp"] { background-color: #0c0e13 !important; color: #ffffff !important; font-family: 'DM Sans', sans-serif !important; font-size: 17px !important; }
#MainMenu, footer, header, [data-testid="stToolbar"], [data-testid="stDecoration"] { display: none !important; }
.main .block-container { padding: 0 2.5rem 5rem 2.5rem !important; max-width: 900px !important; }
[data-testid="stSidebar"] { background-color: #0f1119 !important; border-right: 1px solid #1e2535 !important; }
[data-testid="stSidebar"] * { font-size: 15px !important; color: #ffffff !important; }
.sb-brand { background: #13161f; border-bottom: 1px solid #1e2535; padding: 24px 20px 20px 20px; }
.sb-brand-title { font-family: 'DM Serif Display', serif; font-size: 20px; color: #ffffff !important; font-weight: 400; }
.sb-label { font-family: 'DM Mono', monospace; font-size: 11px !important; color: #ffffff !important; text-transform: uppercase; letter-spacing: 0.12em; padding: 16px 20px 8px 20px; opacity: 0.5; }
.sb-stat { background: #13161f; border: 1px solid #1e2535; border-radius: 8px; padding: 14px 18px; margin: 0 12px 12px 12px; }
.sb-stat-num { font-family: 'DM Serif Display', serif; font-size: 30px; color: #4d7ef7 !important; line-height: 1; }
.sb-stat-lbl { font-family: 'DM Mono', monospace; font-size: 11px !important; color: #ffffff !important; text-transform: uppercase; letter-spacing: 0.08em; margin-top: 4px; opacity: 0.5; }
.sb-doc { display: flex; align-items: flex-start; gap: 10px; padding: 9px 20px; font-size: 14px !important; color: #ffffff !important; border-left: 2px solid transparent; transition: all 0.15s; line-height: 1.4; word-break: break-word; opacity: 0.75; }
.sb-doc:hover { color: #ffffff !important; border-left-color: #4d7ef7; background: #13161f; opacity: 1; }
.sb-doc-icon { color: #7aaaf8; flex-shrink: 0; margin-top: 1px; }
.sb-method { font-family: 'DM Mono', monospace; font-size: 10px !important; color: #ffffff !important; padding: 12px 20px 4px 20px; opacity: 0.3; }
.kb-header { display: flex; align-items: center; gap: 14px; padding: 32px 0 26px 0; border-bottom: 1px solid #1e2535; margin-bottom: 30px; }
.kb-logo { font-family: 'DM Mono', monospace; font-size: 32px; color: #4d7ef7; }
.kb-title { font-family: 'DM Serif Display', serif; font-size: 26px; color: #ffffff !important; font-weight: 400; letter-spacing: -0.3px; }
.user-bubble-wrap { display: flex; justify-content: flex-end; margin: 16px 0; }
.user-bubble { background: linear-gradient(135deg, #192858, #1d2e72); border: 1px solid #2d4090; border-radius: 18px 18px 4px 18px; padding: 16px 22px; max-width: 72%; font-size: 17px; font-weight: 500; line-height: 1.65; color: #ffffff !important; word-wrap: break-word; }
.ai-row { display: flex; gap: 14px; margin: 20px 0; align-items: flex-start; }
.ai-avatar { width: 38px; height: 38px; min-width: 38px; background: #13172a; border: 1px solid #2a3870; border-radius: 9px; display: flex; align-items: center; justify-content: center; font-family: 'DM Mono', monospace; font-size: 17px; color: #4d7ef7; margin-top: 2px; }
.ai-bubble { background: #11141d; border: 1px solid #1e2535; border-radius: 4px 18px 18px 18px; padding: 20px 24px; font-size: 17px; line-height: 1.80; color: #ffffff !important; word-wrap: break-word; flex: 1; min-width: 0; }
.ai-bubble p { margin: 0 0 12px 0; color: #ffffff !important; font-size: 17px; }
.ai-bubble p:last-child { margin-bottom: 0; }
.ai-bubble strong { color: #ffffff !important; font-weight: 700; }
.ai-bubble em { color: #ffffff !important; }
.ai-bubble ul, .ai-bubble ol { margin: 10px 0; padding-left: 22px; color: #ffffff !important; }
.ai-bubble li { margin: 6px 0; color: #ffffff !important; font-size: 17px; }
.cit { display: inline-flex; align-items: center; gap: 5px; background: #0d1630; border: 1px solid #1e3a90; border-radius: 5px; padding: 2px 9px; font-family: 'DM Mono', monospace; font-size: 13px; color: #7aaaf8 !important; margin: 0 3px; white-space: nowrap; vertical-align: middle; font-weight: 500; }
.sources-wrap { margin-top: 18px; padding-top: 14px; border-top: 1px solid #1e2535; }
.sources-lbl { font-family: 'DM Mono', monospace; font-size: 11px; color: #ffffff !important; text-transform: uppercase; letter-spacing: 0.12em; margin-bottom: 10px; opacity: 0.5; }
.src-chip { display: inline-flex; align-items: center; gap: 6px; background: #0d1428; border: 1px solid #1e2e50; border-radius: 6px; padding: 7px 13px; font-size: 13px; color: #7aaaf8 !important; margin: 3px 5px 3px 0; font-family: 'DM Mono', monospace; font-weight: 500; }
.welcome { text-align: center; padding: 70px 40px; }
.welcome-icon { font-family: 'DM Mono', monospace; font-size: 52px; color: #1e2535; margin-bottom: 18px; }
.welcome-title { font-family: 'DM Serif Display', serif; font-size: 28px; color: #ffffff !important; font-weight: 400; margin-bottom: 26px; opacity: 0.7; }
.hint { display: inline-block; background: #0f1320; border: 1px solid #1a2038; border-radius: 22px; padding: 9px 20px; font-size: 15px; color: #ffffff !important; margin: 5px; opacity: 0.55; }
.stButton > button { background: #0f1220 !important; border: 1px solid #1e2535 !important; color: #ffffff !important; border-radius: 8px !important; font-family: 'DM Mono', monospace !important; font-size: 13px !important; padding: 8px 14px !important; width: 100% !important; transition: all 0.15s !important; opacity: 0.7; }
.stButton > button:hover { border-color: #3050a0 !important; color: #ffffff !important; }
[data-testid="stChatInput"] { background: #0f1220 !important; border: 1px solid #1e3050 !important; border-radius: 12px !important; }
[data-testid="stChatInput"] textarea { background: transparent !important; color: #ffffff !important; font-family: 'DM Sans', sans-serif !important; font-size: 17px !important; font-weight: 400 !important; }
[data-testid="stChatInput"] textarea::placeholder { color: #4060a0 !important; }

/* ── CHAT INPUT — FIXED TO BOTTOM ───────────────────────────────────────── */
[data-testid="stBottom"] {
    position: fixed !important;
    bottom: 0 !important;
    left: 21rem !important;
    right: 0 !important;
    z-index: 99999 !important;
    background: #0c0e13 !important;
    padding: 10px 2.5rem 14px 2.5rem !important;
    border-top: 1px solid #1e2535 !important;
    box-shadow: 0 -8px 24px rgba(0,0,0,0.4) !important;
}
/* Fix: parent containers must NOT clip fixed children */
[data-testid="stTabsContent"],
[data-testid="stVerticalBlock"],
[data-testid="stTab"],
div[class*="stVerticalBlock"],
div[class*="stTabs"] {
    overflow: visible !important;
    transform: none !important;
}
@media (max-width: 768px) {
    [data-testid="stBottom"] { left: 0 !important; }
}
.main .block-container { padding-bottom: 120px !important; }

hr { border-color: #1e2535 !important; }
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: #0c0e13; }
::-webkit-scrollbar-thumb { background: #1e2535; border-radius: 3px; }
.stSpinner > div { border-top-color: #4d7ef7 !important; }
</style>

<script>
// Move stBottom to document.body so position:fixed works inside tabs
(function fixChatBar() {
    var bar = document.querySelector("[data-testid='stBottom']");
    if (bar && bar.parentElement !== document.body) {
        document.body.appendChild(bar);
    }
    // Use rAF for smooth continuous fixing (handles Streamlit rerenders)
    requestAnimationFrame(fixChatBar);
})();
</script>
""", unsafe_allow_html=True)


# ── File helpers ──────────────────────────────────────────────────────────────

def read_file(path):
    if not os.path.exists(path): return ""
    with open(path, "r", encoding="utf-8") as f: return f.read()

def get_uploaded_docs():
    from config import DOCUMENTS_DIR
    if not os.path.exists(DOCUMENTS_DIR): return []
    return sorted([f for f in os.listdir(DOCUMENTS_DIR) if f.lower().endswith(".pdf")])

def list_articles():
    if KNOWLEDGE_MODE == "raw":
        if not os.path.exists(RAW_DIR): return []
        return sorted([f for f in os.listdir(RAW_DIR) if f.endswith(".md")])
    else:
        if not os.path.exists(ARTICLES_DIR): return []
        return sorted([f for f in os.listdir(ARTICLES_DIR) if f.endswith(".md")])

def _article_path(fname: str) -> str:
    if KNOWLEDGE_MODE == "raw":
        return os.path.join(RAW_DIR, fname)
    return os.path.join(ARTICLES_DIR, fname)

@st.cache_data(show_spinner=False)
def load_all_articles() -> dict:
    result = {}
    for fname in list_articles():
        c = read_file(_article_path(fname))
        if c:
            result[fname] = c
    return result

@st.cache_data(show_spinner=False)
def get_index():
    if KNOWLEDGE_MODE == "raw":
        files = list_articles()
        return "\n".join(f"- {f}" for f in files) if files else ""
    return read_file(INDEX_FILE)

@st.cache_data(show_spinner=False)
def get_schema(): return read_file(AGENTS_FILE)


# ── LLM caller ────────────────────────────────────────────────────────────────

def strip_thinking(text: str) -> str:
    text = re.sub(r'<think>[\s\S]*?</think>', '', text, flags=re.IGNORECASE)
    text = re.sub(r'<think>[\s\S]*$', '', text, flags=re.IGNORECASE)
    return text.strip()


def call_llm(system_prompt: str, user_prompt: str, max_tokens: int = None) -> str:
    import time
    max_tokens = max_tokens or QUERY_MAX_TOKENS
    for attempt in range(4):
        try:
            resp = client.chat.completions.create(
                model=QUERY_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_prompt},
                ],
                temperature=TEMPERATURE,
                max_tokens=max_tokens,
            )
            raw = resp.choices[0].message.content or ""
            return strip_thinking(raw).strip()
        except Exception as e:
            if "429" in str(e) or "rate" in str(e).lower():
                wait = 10 * (attempt + 1)
                time.sleep(wait)
            else:
                raise
    return "Rate limit reached. Please wait a moment and try again."


# ── Query type detection ──────────────────────────────────────────────────────

def is_explanation_query(question: str) -> bool:
    """Detect if user wants a detailed explanation vs a quick fact lookup."""
    q = question.lower()
    triggers = [
        'explain', 'describe', 'elaborate', 'tell me about', 'overview',
        'summarize', 'detail', 'breakdown', 'walk me through', 'how does',
        'what are all', 'list all', 'give me all', 'comprehensive',
        'in detail', 'thoroughly', 'fully explain', 'what are the',
        'how do', 'what is the process', 'what are the steps',
        'what are the rules', 'what are the procedures', 'what are the requirements'
    ]
    return any(t in q for t in triggers)


# ── Off-topic detection ───────────────────────────────────────────────────────

_GREETING_RE = re.compile(
    r'^(hi|hey|hai|hello|helo|hii|yo|howdy|sup|vanakkam|namaskaram|namaskar|namaste|salaam)\b',
    re.IGNORECASE
)
_SOCIAL_RE = re.compile(
    r'^(good\s+(morning|afternoon|evening|night)|thank\s+you|thanks|ok|okay|great|noted|understood|got\s+it)\b',
    re.IGNORECASE
)
_IDENTITY_RE = re.compile(
    r'\b(who are you|what are you|introduce yourself|your name|what can you do|are you (a|an) (bot|ai|chatbot|robot|assistant))\b',
    re.IGNORECASE
)

GREETING_RESPONSE = (
    "Hello! I am the Enterprise Compliance Intelligence Agent. "
    "I can help you search, compare, and audit procurement and compliance documents. "
    "Ask me about procurement rules, vendor terms, compliance requirements, or upload documents for comparison."
)

def is_offtopic(question: str) -> bool:
    q = question.strip()
    if _GREETING_RE.match(q) and len(q) < 40: return True
    if _SOCIAL_RE.match(q)   and len(q) < 60: return True
    if _IDENTITY_RE.search(q):                return True
    return False


# ── Synonym expansion ─────────────────────────────────────────────────────────

SYNONYM_MAP = {
    r'\b(reviewer|reviewed by|who reviewed|review authority)\b':
        "reviewer reviewed by who reviewed review authority",
    r'\b(approver|approved by|who approved|approval authority)\b':
        "approver approved by who approved approval authority",
    r'\b(author|prepared by|who prepared|who wrote|document author)\b':
        "author prepared by who prepared who wrote document author",
    r'\b(rev no|revision|version|current version)\b':
        "revision rev no version document version",
    r'\b(date of issue|issue date|effective date|valid from|published date)\b':
        "date of issue effective date issued when published",
    r'\b(document number|doc no|reference number|ref no)\b':
        "document number doc no reference number",
    r'\b(procurement rules|procurement policy|procurement procedure|purchasing rules)\b':
        "procurement rules policy procedure purchasing vendor selection",
    r'\b(tender|rfq|request for quotation|rfp|request for proposal|bid|bidding)\b':
        "tender RFQ RFP bid bidding quotation proposal",
    r'\b(vendor|supplier|contractor|service provider)\b':
        "vendor supplier contractor service provider",
    r'\b(payment terms|payment schedule|invoice|payment conditions)\b':
        "payment terms schedule invoice conditions due date",
    r'\b(delivery|lead time|delivery period|delivery schedule)\b':
        "delivery lead time period schedule",
    r'\b(compliance|compliant|non-compliant|regulation|regulatory)\b':
        "compliance regulation compliant requirements",
    r'\b(contract|agreement|purchase order|po|work order)\b':
        "contract agreement purchase order work order",
    r'\b(threshold|limit|ceiling|maximum|minimum|cap)\b':
        "threshold limit ceiling maximum minimum approval",
    r'\b(eligibility|qualification|criteria|requirement)\b':
        "eligibility qualification criteria requirement",
    r'\b(evaluation|assessment|scoring|ranking|selection)\b':
        "evaluation assessment scoring ranking selection criteria",
    r'\b(warranty|guarantee|defect|liability)\b':
        "warranty guarantee defect liability period",
    r'\b(audit|internal audit|audit programme|audit schedule)\b':
        "audit internal audit programme schedule procedure",
    r'\b(key people|key personnel|stakeholders|who are the)\b':
        "key people personnel roles responsibilities stakeholders",
    r'\b(explain|describe|tell me about|overview|what are)\b':
        "explain describe overview summary definition meaning",
}

def expand_query(question: str) -> str:
    q_lower = question.lower()
    extras  = set()
    for pattern, synonyms in SYNONYM_MAP.items():
        if re.search(pattern, q_lower, re.IGNORECASE):
            extras.update(synonyms.split())
    if extras:
        return f"{question} {' '.join(extras)}"
    return question


# ── Article keyword extractor ─────────────────────────────────────────────────

def extract_article_text_for_bm25(fname: str, content: str) -> str:
    title_match = re.search(r'title:\s*(.+)', content)
    title       = title_match.group(1).strip() if title_match else ""
    kw_match    = re.search(r'keywords:\s*(.+)', content)
    keywords    = kw_match.group(1).replace(',', ' ') if kw_match else ""
    rq_match    = re.search(r'related_questions:\s*(.+?)(?=\n[a-z_]+:|---|\n#)', content, re.DOTALL)
    related_q   = rq_match.group(1).replace('\n', ' ').replace(',', ' ').strip() if rq_match else ""
    fname_text  = fname.replace('_', ' ').replace('.md', '')
    body        = re.sub(r'^---[\s\S]*?---\s*', '', content, count=1).strip()
    boost_name  = f"{fname_text} {title} {keywords} " * 3
    boost_rq    = f"{related_q} " * 5
    return f"{boost_rq}{boost_name}{body}"


# ── BM25 hybrid search ────────────────────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def build_bm25_index():
    try:
        from rank_bm25 import BM25Okapi
    except ImportError:
        return None, []
    all_articles = load_all_articles()
    if not all_articles:
        return None, []
    corpus, filenames = [], []
    for fname, content in all_articles.items():
        text   = extract_article_text_for_bm25(fname, content)
        tokens = text.lower().split()
        corpus.append(tokens)
        filenames.append(fname)
    return BM25Okapi(corpus), filenames


def bm25_search(query: str, bm25, filenames: list, top_k: int = 6) -> list:
    if bm25 is None or not filenames: return []
    expanded = expand_query(query)
    tokens   = expanded.lower().split()
    scores   = bm25.get_scores(tokens)
    indices  = [i for i in np.argsort(scores)[::-1][:top_k] if scores[i] > 0]
    return [filenames[i] for i in indices]


def reciprocal_rank_fusion(llm_results, bm25_results, llm_weight=0.7, bm25_weight=0.3):
    scores = {}
    for rank, fname in enumerate(llm_results):
        scores[fname] = scores.get(fname, 0) + llm_weight  * (1 / (rank + 1))
    for rank, fname in enumerate(bm25_results):
        scores[fname] = scores.get(fname, 0) + bm25_weight * (1 / (rank + 1))
    return sorted(scores, key=scores.get, reverse=True)


# ── Cross-encoder reranker ────────────────────────────────────────────────────

@st.cache_resource(show_spinner="Loading reranker (first time only)...")
def load_reranker():
    """
    Load cross-encoder reranker. Downloads on first run (~270MB), then cached.
    NOTE: HF_HUB_OFFLINE is NOT set in this version — allows download.
    """
    try:
        from sentence_transformers import CrossEncoder
        # No local_files_only — allows download on first run
        return CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2', max_length=512)
    except Exception as e:
        return None


def rerank_articles(question: str, candidates: dict, top_k: int = MAX_FINAL_ARTICLES) -> dict:
    if len(candidates) <= top_k:
        return candidates
    reranker = load_reranker()
    if reranker is None:
        return dict(list(candidates.items())[:top_k])
    fnames   = list(candidates.keys())
    contents = list(candidates.values())
    pairs    = []
    for fname, content in zip(fnames, contents):
        body    = re.sub(r'^---[\s\S]*?---\s*', '', content, count=1).strip()
        title_m = re.search(r'# (.+)', body)
        title   = title_m.group(1) if title_m else fname.replace('_', ' ')
        pairs.append((question, f"{title}\n{body[:500]}"))
    scores = reranker.predict(pairs)
    ranked = sorted(zip(fnames, contents, scores), key=lambda x: x[2], reverse=True)
    top_score  = ranked[0][2] if ranked else 0
    effective_k = top_k + 1 if top_score < -3 else top_k
    return {fname: content for fname, content, _ in ranked[:effective_k]}


# ── Article helpers ───────────────────────────────────────────────────────────

def extract_source_pdfs(content: str) -> list:
    sources = []
    m = re.search(r'sources:\s*\[([^\]]+)\]', content)
    if m:
        for p in m.group(1).split(','):
            p = p.strip().strip('"\'')
            if p and '.' in p:
                if p.endswith('.md'): p = p[:-3] + '.pdf'
                sources.append(p)
    return sources


def prepare_article_block(fname: str, content: str) -> str:
    if KNOWLEDGE_MODE == "raw":
        source_label = fname.replace('.md', '.pdf')
        return (
            f"[SOURCE DOCUMENT: {source_label}]\n"
            f"[Use EXACTLY '{source_label}' in all citations]\n\n"
            f"{content[:MAX_CHARS_PER_ARTICLE]}"
        )
    else:
        source_pdfs  = extract_source_pdfs(content)
        source_label = source_pdfs[0] if source_pdfs else fname.replace('.md', '.pdf')
        body = re.sub(r'^---[\s\S]*?---\s*', '', content, count=1).strip()
        return (
            f"[SOURCE DOCUMENT: {source_label}]\n"
            f"[Use EXACTLY '{source_label}' in all citations]\n\n"
            f"{body[:MAX_CHARS_PER_ARTICLE]}"
        )


# ── Citation cleaning ─────────────────────────────────────────────────────────

CIT_RE = re.compile(r'\[([^\[\]\n]{1,120}\.(?:pdf|PDF)[^\[\]\n]{0,40})\]')

def strip_not_available_suffix(text: str) -> str:
    marker = "This information is not available in the current knowledge base"
    idx = text.find(marker)
    if idx == -1: return text
    content_before = text[:idx].strip()
    if len(content_before) > 80:
        return content_before.rstrip(".").rstrip() + "."
    return text

def clean_answer(text: str) -> str:
    text = re.sub(r'```[\s\S]*?```', '', text)
    text = re.sub(r'`([^`\n]+)`', r'\1', text)
    text = re.sub(r'\[([^\[\]]+?)\.md([^\[\]]*?)\]',
                  lambda m: f'[{m.group(1)}.pdf{m.group(2)}]', text)
    text = re.sub(r'\[File\.pdf[^\]]*\]', '', text)
    text = re.sub(r'\[source_document[^\]]*\]', '', text)
    return text.strip()

def extract_citations(text: str) -> list:
    found = CIT_RE.findall(text)
    seen, unique = set(), []
    for c in found:
        c = c.strip()
        if c.lower().startswith('file.pdf'): continue
        if 'source_document' in c.lower():  continue
        if c not in seen: seen.add(c); unique.append(c)
    return unique


# ── Answer → HTML ─────────────────────────────────────────────────────────────

def answer_to_html(text: str) -> str:
    parts    = CIT_RE.split(text)
    segments = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            cit = part.strip()
            if cit.lower().startswith('file.pdf'): continue
            if 'source_document' in cit.lower():  continue
            segments.append(f'<span class="cit">📄 {_html.escape(cit)}</span>')
        else:
            if not part: continue
            e = _html.escape(part)
            e = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', e)
            e = re.sub(r'\*(.+?)\*',     r'<em>\1</em>',          e)
            segments.append(e)
    joined = "".join(segments)
    paras  = re.split(r'\n{2,}', joined)
    result = []
    for para in paras:
        para = para.strip()
        if not para: continue
        para = para.replace('\n', '<br>')
        if re.match(r'^[-•]\s', para):
            items = re.split(r'<br>[-•]\s', para)
            first = re.sub(r'^[-•]\s', '', items[0])
            result.append('<ul>' + ''.join(f'<li>{it}</li>' for it in [first] + items[1:]) + '</ul>')
        else:
            result.append(f'<p>{para}</p>')
    return ''.join(result) or '<p>—</p>'


def render_user_message(text: str):
    st.markdown(
        f'<div class="user-bubble-wrap"><div class="user-bubble">{_html.escape(text)}</div></div>',
        unsafe_allow_html=True
    )

def render_ai_message(raw_answer: str, citations: list):
    stripped  = strip_not_available_suffix(raw_answer)
    cleaned   = clean_answer(stripped)
    body_html = answer_to_html(cleaned)
    src_html  = ""
    if citations:
        chips    = "".join(f'<span class="src-chip">📄 {_html.escape(c)}</span>' for c in citations)
        src_html = f'<div class="sources-wrap"><div class="sources-lbl">Referenced from</div>{chips}</div>'
    st.markdown(
        f'<div class="ai-row"><div class="ai-avatar">◈</div>'
        f'<div class="ai-bubble">{body_html}{src_html}</div></div>',
        unsafe_allow_html=True
    )


# ── Prompts ───────────────────────────────────────────────────────────────────

SELECTOR_PROMPT = """You are a document index navigator for an enterprise procurement knowledge base.
Return ONLY a JSON array of the most relevant article filenames for the given question.

SELECTION RULES:
- Maximum 5 filenames. Include all articles that MIGHT contain the answer.
- For metadata questions (reviewer, approver, prepared by, revision, version, date):
  always include "document_metadata.md"
- For procurement rules, procedures, policy: include articles with "procurement" or "policy" in filename
- For vendor questions: include articles with "vendor" in filename
- For payment terms: include articles with "payment" in filename
- For delivery: include articles with "delivery" in filename
- For compliance, legal: include articles with "compliance" in filename
- For eligibility, qualification: include articles with "eligibility" in filename
- For evaluation, scoring: include articles with "evaluation" in filename
- For contract terms: include articles with "contract" in filename
- For audit: include articles with "audit" in filename
- Never return empty array. If unsure, return ALL available filenames.
- Return ONLY the JSON array. No explanation. No other text."""

# Base answer prompt
ANSWER_PROMPT_BASE = """You are a precise enterprise procurement document assistant.
Answer ONLY from the knowledge base content provided below.

STRICT RULES:
1. Answer exactly what was asked using ONLY information from the provided documents.

2. SOURCE FILENAME: Each content block starts with [SOURCE DOCUMENT: Filename.pdf].
   Use that EXACT filename in every citation. Never write "File.pdf".

3. PAGE NUMBERS: Use page markers (## Page N or --- [File.pdf, p.N] ---) for citations.
   Cite as: [Filename.pdf, p.N]. If page unknown, cite as [Filename.pdf].
   NEVER invent page numbers.

4. NOT FOUND: If genuinely not in the documents, say ONLY:
   "This information is not available in the current knowledge base."
   NEVER append this disclaimer after giving an answer.

5. FORMAT: Bold key values. Use bullets for lists. No code blocks."""

# Extended prompt for explanation queries
ANSWER_PROMPT_EXPLAIN = ANSWER_PROMPT_BASE + """

IMPORTANT — THIS IS AN EXPLANATION REQUEST:
Provide a COMPREHENSIVE, WELL-STRUCTURED answer that covers:
- Full context and background of the topic
- All relevant sub-topics and components
- Specific rules, thresholds, procedures mentioned in the documents
- Examples or cases if present in the source
- Key roles and responsibilities if mentioned
- Step-by-step processes if applicable

Use clear headings (##) to organize sections.
Minimum 400 words. Be thorough — the user wants to deeply understand this topic."""

def get_answer_config(question: str) -> tuple:
    """Return (prompt, max_tokens) based on query type."""
    if is_explanation_query(question):
        return ANSWER_PROMPT_EXPLAIN, 2000   # long answer
    return ANSWER_PROMPT_BASE, 800           # concise answer


# ── Query pipeline ─────────────────────────────────────────────────────────────

def llm_select_articles(question: str, all_articles: list) -> list:
    expanded    = expand_query(question)
    user_prompt = (
        "/no_think\n"
        f"Question: {expanded}\n\n"
        "Available articles:\n"
        + "\n".join(f"- {a}" for a in all_articles)
        + "\n\nReturn a JSON array of relevant filenames only."
    )
    resp = call_llm(SELECTOR_PROMPT, user_prompt, max_tokens=300)
    if not resp.strip().startswith('['):
        m = re.search(r'\[.*?\]', resp, re.DOTALL)
        if m: resp = m.group()
        else: return []
    try:
        items = eval(resp.strip())
        valid = [f for f in items if isinstance(f, str) and f.endswith(".md")]
        if valid: return valid[:MAX_CANDIDATE_ARTICLES]
    except Exception:
        pass
    fallback = []
    if "document_metadata.md" in all_articles:
        fallback.append("document_metadata.md")
    fallback += [a for a in all_articles if a not in fallback]
    return fallback[:MAX_CANDIDATE_ARTICLES]


def force_include_articles(question: str, all_articles: list) -> list:
    q      = question.lower()
    forced = []

    metadata_triggers = ['author', 'reviewer', 'approver', 'prepared by', 'rev no',
                         'revision', 'version', 'date of issue', 'document number']
    if any(t in q for t in metadata_triggers):
        if "document_metadata.md" in all_articles:
            forced.append("document_metadata.md")

    if any(t in q for t in ['audit', 'internal audit', 'audit programme']):
        forced.extend([a for a in all_articles if 'audit' in a.lower()])

    if any(t in q for t in ['procurement', 'purchasing', 'vendor selection']):
        forced.extend([a for a in all_articles if 'procurement' in a.lower()][:3])

    # Dynamic keyword matching
    stopwords = {'the','are','for','and','what','how','who','when','where','is',
                 'in','of','to','a','an','at','be','was','were','about','with',
                 'this','that','from','can','will','do','does','did','has','have',
                 'had','its','their','explain','describe','tell','give','list','show'}
    q_words = [w for w in re.findall(r'[a-z]{3,}', q) if w not in stopwords]
    for article in all_articles:
        if article in forced: continue
        fname_words = re.findall(r'[a-z]{3,}', article.lower().replace('.md', ''))
        matches = sum(1 for qw in q_words if any(qw in fw or fw in qw for fw in fname_words))
        if matches >= 2:
            forced.append(article)

    return list(dict.fromkeys(forced))


def answer_from_wiki(question: str, articles: dict) -> str:
    if not articles:
        return "This information is not available in the current knowledge base."

    prompt, max_tok = get_answer_config(question)

    articles_block = "\n\n---\n\n".join(
        prepare_article_block(fname, content)
        for fname, content in articles.items()
    )
    user_prompt = (
        "/no_think\n"
        f"Question: {question}\n\n"
        f"Knowledge base:\n{articles_block}\n\n"
        "Answer using exact filenames for citations. No invented page numbers."
    )
    return call_llm(prompt, user_prompt, max_tokens=max_tok)


def query(question: str) -> tuple:
    if is_offtopic(question):
        return GREETING_RESPONSE, [], []

    index = get_index()
    if not index:
        return "The knowledge base is not ready. Please run compile.py first.", [], []

    all_articles = list_articles()
    if not all_articles:
        return "No documents have been indexed yet.", [], []

    all_content  = load_all_articles()
    forced       = force_include_articles(question, all_articles)
    llm_results  = llm_select_articles(question, all_articles)
    bm25, fnames = build_bm25_index()
    bm25_results = bm25_search(question, bm25, fnames, top_k=MAX_CANDIDATE_ARTICLES)
    fused        = reciprocal_rank_fusion(llm_results, bm25_results)
    candidate_names = list(dict.fromkeys(forced + fused))[:MAX_CANDIDATE_ARTICLES]

    candidates = {fname: all_content[fname] for fname in candidate_names if fname in all_content}
    final_articles = rerank_articles(question, candidates, top_k=MAX_FINAL_ARTICLES)
    answer         = answer_from_wiki(question, final_articles)
    answer         = strip_not_available_suffix(answer)

    NOT_FOUND = "This information is not available in the current knowledge base"

    if NOT_FOUND in answer and len(all_content) > len(final_articles):
        all_reranked = rerank_articles(question, all_content, top_k=MAX_FINAL_ARTICLES + 1)
        retry_answer = answer_from_wiki(question, all_reranked)
        retry_answer = strip_not_available_suffix(retry_answer)
        if NOT_FOUND not in retry_answer:
            answer = retry_answer
            final_articles = all_reranked

    cleaned   = clean_answer(answer)
    citations = extract_citations(cleaned)
    return answer, list(final_articles.keys()), citations


# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown(
        '<div class="sb-brand"><div class="sb-brand-title">◈ Processed Documents</div></div>',
        unsafe_allow_html=True
    )
    docs = get_uploaded_docs()
    st.markdown('<div class="sb-label">Indexed Documents</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="sb-stat"><div class="sb-stat-num">{len(docs)}</div>'
        f'<div class="sb-stat-lbl">Documents processed</div></div>',
        unsafe_allow_html=True
    )
    for doc in docs:
        display = _html.escape(doc if len(doc) <= 38 else doc[:35] + "…")
        st.markdown(
            f'<div class="sb-doc"><span class="sb-doc-icon">📄</span>{display}</div>',
            unsafe_allow_html=True
        )
    st.markdown(
        '<div class="sb-method">BM25 HYBRID · RERANK · CONSTITUTIONAL AI</div>',
        unsafe_allow_html=True
    )
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("↺ Refresh"):
            st.cache_data.clear()
            st.cache_resource.clear()
            st.rerun()
    with c2:
        if st.button("✕ Clear"):
            st.session_state.messages = []
            st.rerun()


# ── Guard ─────────────────────────────────────────────────────────────────────

if KNOWLEDGE_MODE == "raw":
    if not os.path.exists(RAW_DIR) or not list_articles():
        st.error("No raw documents found. Run: python ocr_to_raw.py")
        st.stop()
else:
    if not os.path.exists(INDEX_FILE):
        st.error("Knowledge base not compiled. Run: python compile.py")
        st.stop()

# ── Header ────────────────────────────────────────────────────────────────────

st.markdown(
    '<div class="kb-header"><div class="kb-logo">◈</div>'
    '<div class="kb-title">Enterprise Compliance Intelligence Agent</div></div>',
    unsafe_allow_html=True
)

# ── Tabs ──────────────────────────────────────────────────────────────────────

tab1, tab2 = st.tabs(["💬 Q&A Chat", "📋 Document Compare"])

# ════════════════════════════════════════════════════════════════════
# TAB 1 — Q&A CHAT
# ════════════════════════════════════════════════════════════════════
with tab1:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    if not st.session_state.messages:
        st.markdown(
            '<div class="welcome"><div class="welcome-icon">◈</div>'
            '<div class="welcome-title">Ask anything about your procurement documents</div>'
            '<span class="hint">Explain the procurement rules</span>'
            '<span class="hint">What are the vendor eligibility criteria?</span>'
            '<span class="hint">What are the payment terms?</span>'
            '<span class="hint">Who approved this document?</span>'
            '<span class="hint">What is the delivery penalty clause?</span>'
            '<span class="hint">Compare vendor evaluation criteria</span>'
            '</div>',
            unsafe_allow_html=True
        )

    for msg in st.session_state.messages:
        if msg["role"] == "user":
            render_user_message(msg["content"])
        else:
            render_ai_message(msg["content"], msg.get("citations", []))

    if question := st.chat_input("Ask about procurement rules, vendor terms, compliance clauses..."):
        st.session_state.messages.append({"role": "user", "content": question})
        render_user_message(question)

        with st.spinner(""):
            answer, article_files, citations = query(question)

        render_ai_message(answer, citations)
        st.session_state.messages.append({
            "role": "assistant",
            "content": answer,
            "citations": citations,
        })

        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"\n## [{datetime.now().strftime('%Y-%m-%d')}] query | {question[:80]}\n")
        except Exception:
            pass

# ════════════════════════════════════════════════════════════════════
# TAB 2 — DOCUMENT COMPARE
# ════════════════════════════════════════════════════════════════════
with tab2:
    if HAS_COMPARE:
        render_compare_tab()
    else:
        st.error("Document Compare module failed to load. Check app_compare.py is in the same folder.")
        st.code("pip install openpyxl pymupdf reportlab", language="bash")
