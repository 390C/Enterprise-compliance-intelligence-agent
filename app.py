# app.py — BHEL Knowledge Base
# Best offline RAG: Karpathy Wiki + BM25 Hybrid + Local Reranker
# Run: streamlit run app.py

# ── Force fully offline mode — prevents sentence-transformers from
#    trying to reach huggingface.co on every startup ──────────────
import os
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"]  = "1"
os.environ["HF_HUB_OFFLINE"]       = "1"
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

MAX_CHARS_PER_ARTICLE   = 1500  # reduced: cuts prompt tokens → faster with thinking models
MAX_CANDIDATE_ARTICLES  = 6
MAX_FINAL_ARTICLES      = 3

st.set_page_config(
    page_title="BHEL Knowledge Base",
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

/* ── CHAT INPUT BAR — FIXED TO BOTTOM ─────────────────────────────────────
   Root cause of "moving up" bug: inside st.tabs(), Streamlit renders stBottom
   INSIDE the tab container div which has overflow:hidden — this breaks
   position:fixed. JavaScript below moves stBottom to document.body level.
   ── */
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
@media (max-width: 768px) {
    [data-testid="stBottom"] { left: 0 !important; }
}
.main .block-container { padding-bottom: 120px !important; }
#chat-bottom-anchor { height: 1px; }

hr { border-color: #1e2535 !important; }
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: #0c0e13; }
::-webkit-scrollbar-thumb { background: #1e2535; border-radius: 3px; }
.stSpinner > div { border-top-color: #4d7ef7 !important; }
</style>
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
    """Return list of article filenames from the active knowledge source."""
    if KNOWLEDGE_MODE == "raw":
        if not os.path.exists(RAW_DIR): return []
        return sorted([f for f in os.listdir(RAW_DIR) if f.endswith(".md")])
    else:
        if not os.path.exists(ARTICLES_DIR): return []
        return sorted([f for f in os.listdir(ARTICLES_DIR) if f.endswith(".md")])

def _article_path(fname: str) -> str:
    """Get full path for an article filename."""
    if KNOWLEDGE_MODE == "raw":
        return os.path.join(RAW_DIR, fname)
    return os.path.join(ARTICLES_DIR, fname)

@st.cache_data(show_spinner=False)
def load_all_articles() -> dict:
    """Load all article content into {filename: content}. Cached per session."""
    result = {}
    for fname in list_articles():
        c = read_file(_article_path(fname))
        if c:
            result[fname] = c
    return result

@st.cache_data(show_spinner=False)
def get_index():
    if KNOWLEDGE_MODE == "raw":
        # In raw mode, index is just the list of raw filenames
        files = list_articles()
        return "\n".join(f"- {f}" for f in files) if files else ""
    return read_file(INDEX_FILE)

@st.cache_data(show_spinner=False)
def get_schema(): return read_file(AGENTS_FILE)


# ── LLM caller ────────────────────────────────────────────────────────────────

def strip_thinking(text: str) -> str:
    """
    Remove <think>...</think> blocks from Qwen3/DeepSeek-R1 model outputs.
    These thinking tokens must NEVER appear in answers or selector JSON.
    Bug: With max_tokens=80, thinking filled all tokens → no JSON output → selector failed.
    """
    # Remove full think blocks
    text = re.sub(r'<think>[\s\S]*?</think>', '', text, flags=re.IGNORECASE)
    # Remove unclosed think blocks (model hit max_tokens mid-think)
    text = re.sub(r'<think>[\s\S]*$', '', text, flags=re.IGNORECASE)
    return text.strip()


def call_llm(system_prompt: str, user_prompt: str, max_tokens: int = None) -> str:
    max_tokens = max_tokens or QUERY_MAX_TOKENS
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
    # Always strip thinking tokens — safe for all models (no-op if no think blocks)
    return strip_thinking(raw).strip()


# ── Off-topic detection ───────────────────────────────────────────────────────

_GREETING_RE = re.compile(
    r'^(hi|hey|hai|hello|helo|hii|yo|howdy|sup|'
    r'vanakkam|namaskaram|namaskar|namaste|ayya|anna|'
    r'salaam|salam|bonjour|hola|ciao)\b', re.IGNORECASE
)
_SOCIAL_RE = re.compile(
    r'^(good\s+(morning|afternoon|evening|night)|'
    r'thank\s+you|thanks|nandri|romba\s+thanks|'
    r'ok|okay|great|noted|understood|got\s+it)\b', re.IGNORECASE
)
_IDENTITY_RE = re.compile(
    r'\b(who are you|what are you|introduce yourself|your name|what can you do|'
    r'are you (a|an) (bot|ai|chatbot|robot|assistant))\b', re.IGNORECASE
)

GREETING_RESPONSE = (
    "Hai! I am the BHEL Knowledge Base assistant. "
    "Ask me anything about BHEL policies, procedures, or internal documents."
)

def is_offtopic(question: str) -> bool:
    q = question.strip()
    if _GREETING_RE.match(q) and len(q) < 40: return True
    if _SOCIAL_RE.match(q)   and len(q) < 60: return True
    if _IDENTITY_RE.search(q):                return True
    return False


# ── Synonym expansion ─────────────────────────────────────────────────────────

SYNONYM_MAP = {
    r'\b(reviewer|reviewed by|who reviewed|review authority|review officer)\b':
        "reviewer reviewed by who reviewed review authority prepared",
    r'\b(approver|approved by|who approved|approval authority|sanctioned by)\b':
        "approver approved by who approved approval authority",
    r'\b(author|auther|who wrote|prepared by|who prepared|document author|who created)\b':
        "author prepared by who prepared who wrote document author",
    r'\b(rev no|revision|revision number|version|doc version|current version|rev number|revision no)\b':
        "revision rev no version document version",
    r'\b(date of issue|issue date|issued|effective date|valid from|published date|when was)\b':
        "date of issue effective date issued when published",
    r'\b(document number|doc no|document id)\b':
        "document number doc no",
    r'\b(dro|direct reporting officer|reporting officer|corp office head)\b':
        "DRO direct reporting officer head of corporate office",
    r'\b(ciso|chief information security officer|security officer)\b':
        "CISO chief information security officer",
    # FIX: internal audit was NOT in synonym map — this caused wrong article selection
    r'\b(internal audit|audit programme|audit program|audit schedule|audit plan|conduct audit|isms audit)\b':
        "internal audit programme audit schedule audit plan conduct audit procedure",
    r'\b(cloud|cloud strategy|cloud computing|deployment model)\b':
        "cloud strategy cloud computing deployment",
    r'\b(email|email policy|mail policy|e-mail)\b':
        "email policy e-mail official correspondence",
    r'\b(isms manual|isms policy|information security manual|security manual)\b':
        "ISMS manual information security management system policy",
    r'\b(management review|review meeting|management review meeting)\b':
        "management review meeting ISMS review",
    r'\b(business continuity|bcp|disaster recovery|bcm)\b':
        "business continuity plan BCP disaster recovery BCM",
    # Key people / personnel questions — very common failure pattern
    r'\b(key people|key personnel|key persons|important people|main people|'
    r'who are the|stakeholders|team members|members of|people involved)\b':
        "key people personnel roles responsibilities stakeholders team members",
    # "explain X" type queries — map to overview/scope/summary
    r'\b(explain|describe|tell me about|overview of|meaning of|definition of|'
    r'what does|elaborate|detail about|information about)\b':
        "explain describe overview scope summary definition meaning what is",
    # Data centre / physical security
    r'\b(data cent(re|er)|dc management|data center management|dc mgmt)\b':
        "data centre management DC_Mgmt data center physical security environmental",
    r'\b(physical security|physical access|access control|cctv|surveillance|biometric)\b':
        "physical security access control data centre management personnel",
    r'\b(environmental control|fire safety|server room|network room|noc room)\b':
        "environmental control data centre management fire safety server room",
    r'\b(incident|incident management|incident response|security incident)\b':
        "incident management response handling procedure",
    r'\b(asset|asset management|it asset|hardware asset)\b':
        "asset management IT assets inventory",
    r'\b(password|password policy|user account|account management)\b':
        "password policy user account access control",
    r'\b(network|network security|firewall|vpn|network policy)\b':
        "network security policy firewall VPN",
    r'\b(backup|data backup|recovery|restore)\b':
        "backup data recovery restore procedure",
    r'\b(risk|risk assessment|risk management|risk treatment)\b':
        "risk assessment management treatment ISMS",
}

def expand_query(question: str) -> str:
    """Add synonym terms so BM25 and selector find the right article."""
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
    """
    Build text for BM25 indexing.
    Filename + title + keywords boosted 3× for high relevance.
    related_questions boosted 5× — this fixes vocabulary mismatch:
    "explain isms" now matches "explain isms" in related_questions even if
    the word "explain" never appears in the article body.
    """
    title_match = re.search(r'title:\s*(.+)', content)
    title       = title_match.group(1).strip() if title_match else ""

    kw_match = re.search(r'keywords:\s*(.+)', content)
    keywords = kw_match.group(1).replace(',', ' ') if kw_match else ""

    # NEW: extract related_questions field
    rq_match = re.search(r'related_questions:\s*(.+?)(?=\n[a-z_]+:|---|\n#)', content, re.DOTALL)
    related_q = rq_match.group(1).replace('\n', ' ').replace(',', ' ').strip() if rq_match else ""

    fname_text = fname.replace('_', ' ').replace('.md', '')
    body = re.sub(r'^---[\s\S]*?---\s*', '', content, count=1).strip()

    # Boost hierarchy: filename+title (3×) < keywords (3×) < related_questions (5×)
    boost_name = f"{fname_text} {title} {keywords} " * 3
    boost_rq   = f"{related_q} " * 5   # highest boost — most natural language matches here

    return f"{boost_rq}{boost_name}{body}"


# ── BM25 hybrid search ────────────────────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def build_bm25_index():
    """
    Build BM25 index from all wiki articles.
    Cached once per session. Returns (BM25Okapi, filenames_list).
    """
    try:
        from rank_bm25 import BM25Okapi
    except ImportError:
        st.warning("rank-bm25 not installed. Run: pip install rank-bm25")
        return None, []

    all_articles = load_all_articles()
    if not all_articles:
        return None, []

    corpus    = []
    filenames = []
    for fname, content in all_articles.items():
        text   = extract_article_text_for_bm25(fname, content)
        tokens = text.lower().split()
        corpus.append(tokens)
        filenames.append(fname)

    return BM25Okapi(corpus), filenames


def bm25_search(query: str, bm25, filenames: list, top_k: int = 6) -> list:
    """Return top_k article filenames by BM25 score for the query."""
    if bm25 is None or not filenames:
        return []
    expanded = expand_query(query)
    tokens   = expanded.lower().split()
    scores   = bm25.get_scores(tokens)
    # Only return articles with positive score
    indices  = [i for i in np.argsort(scores)[::-1][:top_k] if scores[i] > 0]
    return [filenames[i] for i in indices]


def reciprocal_rank_fusion(
    llm_results: list,
    bm25_results: list,
    llm_weight:  float = 0.7,
    bm25_weight: float = 0.3,   # increased BM25 weight from 0.2→0.3 for exact match boost
) -> list:
    """Merge two ranked lists. Returns unified ranked list."""
    scores = {}
    for rank, fname in enumerate(llm_results):
        scores[fname] = scores.get(fname, 0) + llm_weight  * (1 / (rank + 1))
    for rank, fname in enumerate(bm25_results):
        scores[fname] = scores.get(fname, 0) + bm25_weight * (1 / (rank + 1))
    return sorted(scores, key=scores.get, reverse=True)


# ── Local cross-encoder reranker ──────────────────────────────────────────────

@st.cache_resource(show_spinner="Loading reranker (one-time)...")
def load_reranker():
    """
    Load cross-encoder/ms-marco-MiniLM-L-6-v2 once per session.
    ~270MB download on first run, fully offline after.
    """
    try:
        from sentence_transformers import CrossEncoder
        return CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2', max_length=512, local_files_only=True)
    except Exception:
        return None


def rerank_articles(question: str, candidates: dict, top_k: int = MAX_FINAL_ARTICLES) -> dict:
    """
    Rerank candidate articles using local cross-encoder.
    FIX: If top score is very low (< -5), reranker is unsure — return top_k+1
    to avoid cutting off the right article.
    Falls back to positional ordering if reranker unavailable.
    """
    if len(candidates) <= top_k:
        return candidates

    reranker = load_reranker()
    if reranker is None:
        return dict(list(candidates.items())[:top_k])

    fnames   = list(candidates.keys())
    contents = list(candidates.values())

    pairs = []
    for fname, content in zip(fnames, contents):
        body = re.sub(r'^---[\s\S]*?---\s*', '', content, count=1).strip()
        # Use article title + first 500 chars of body for scoring
        title_m = re.search(r'# (.+)', body)
        title   = title_m.group(1) if title_m else fname.replace('_', ' ')
        pairs.append((question, f"{title}\n{body[:500]}"))

    scores = reranker.predict(pairs)

    ranked = sorted(
        zip(fnames, contents, scores),
        key=lambda x: x[2],
        reverse=True
    )

    # If top score is very low, reranker is uncertain — return one extra article
    top_score = ranked[0][2] if ranked else 0
    effective_k = top_k + 1 if top_score < -3 else top_k

    return {fname: content for fname, content, _ in ranked[:effective_k]}


# ── Article metadata helpers ──────────────────────────────────────────────────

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
        # Raw mode: content is direct OCR output with ## Page N markers
        # Source PDF name = filename with .md → .pdf
        source_label = fname.replace('.md', '.pdf')
        # Keep content as-is — exact PDF words, exact page markers
        # Truncate to avoid huge prompts
        return (
            f"[SOURCE DOCUMENT: {source_label}]\n"
            f"[Use EXACTLY '{source_label}' in all citations]\n"
            f"[Page citations are marked as ## Page N in the content below]\n\n"
            f"{content[:MAX_CHARS_PER_ARTICLE]}"
        )
    else:
        # Wiki mode: compiled article with YAML frontmatter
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
    """
    LLMs sometimes give a correct answer and then append
    'This information is not available in the current knowledge base.'
    as a hedge. Strip it if real content already exists before it.
    """
    marker = "This information is not available in the current knowledge base"
    idx = text.find(marker)
    if idx == -1:
        return text
    # Only strip if there is actual content before the marker
    content_before = text[:idx].strip()
    # If content before is substantial (>80 chars), the marker is spurious — remove it
    if len(content_before) > 80:
        return content_before.rstrip(".").rstrip() + "."
    # Otherwise the answer really is "not available" — keep as is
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
        if c.lower().startswith('file.pdf'):      continue
        if 'source_document' in c.lower():        continue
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
    stripped   = strip_not_available_suffix(raw_answer)
    cleaned    = clean_answer(stripped)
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

SELECTOR_PROMPT = """You are a document index navigator for BHEL's knowledge base.
Return ONLY a JSON array of the most relevant article filenames for the given question.

SELECTION RULES:
- Maximum 5 filenames. Include all articles that MIGHT contain the answer.
- ALWAYS include "document_metadata.md" for ANY question about:
  reviewer, reviewed by, approver, approved by, prepared by, author, auther,
  revision, rev no, version, date of issue, document number, who signed, who authorized,
  who issued, who prepared, who wrote, when was issued.
- For audit/internal audit/audit programme/audit schedule/conduct audit/ISMS audit:
  include articles with "audit" in the filename.
- For policy questions: include articles with "policy" in the filename.
- For roles/people/officer: include articles with "roles" or "organizational" in the filename.
- For cloud/cloud strategy: include articles with "cloud" in the filename.
- For email/mail: include articles with "email" in the filename.
- For ISMS manual/ISMS policy: include articles with "isms_manual" or "isms_policy" in filename.
- For data centre/data center/physical security/server room/environmental/fire safety/access control:
  include articles with "dc", "data_cent", "datacent", or "physical" in filename.
- For any topic not listed above: match the KEY NOUNS in the question against article filenames.
  Example: "physical security data centre" → look for articles whose filename contains
  "physical", "security", "data", "centre", "dc", "management".
- Never return empty array. If unsure, return ALL available filenames.
- Return ONLY the JSON array. No explanation. No other text."""

ANSWER_PROMPT = """You are a precise BHEL document assistant.
Answer ONLY from the knowledge base content provided below.

STRICT RULES:
1. Answer exactly what was asked. No padding or extra sections.

2. SOURCE FILENAME:
   Each content block starts with [SOURCE DOCUMENT: Filename.pdf].
   Use that EXACT filename in every citation — never write "File.pdf" or "source_document".

3. PAGE NUMBERS:
   The content contains page markers like "## Page 3" or "--- [File.pdf, p.3] ---".
   Use the nearest page marker above each fact as the page number.
   Cite as: [Filename.pdf, p.3]
   If you cannot determine the page number, cite as [Filename.pdf].
   NEVER invent or guess a page number.

4. NOT FOUND RULE:
   - If you found and answered: END your response. Do NOT add any disclaimer.
   - If genuinely not found: say ONLY "This information is not available in the current knowledge base."
   - NEVER append "not available" after giving an answer.

5. FORMAT: Direct sentences. Bold key names/values. Bullets only for lists. No code blocks.

6. TYPOS: Understand the intended meaning and answer correctly."""


# ── Query pipeline ─────────────────────────────────────────────────────────────

def llm_select_articles(question: str, all_articles: list) -> list:
    """LLM semantic selector — returns ranked list of filenames.
    FIX: Add /no_think prefix to disable Qwen3 thinking for this call.
         Increase max_tokens to 300 so even if model thinks, JSON still fits.
         Log warning if model output thinking instead of JSON (selector bug).
    """
    expanded    = expand_query(question)
    user_prompt = (
        "/no_think\n"   # Qwen3: disable thinking for this call — we need JSON only
        f"Question: {expanded}\n\n"
        "Available articles:\n"
        + "\n".join(f"- {a}" for a in all_articles)
        + "\n\nReturn a JSON array of relevant filenames. Output the JSON array only, nothing else."
    )
    resp = call_llm(SELECTOR_PROMPT, user_prompt, max_tokens=300)  # was 80 — too small for thinking models

    # Detect if model still output explanation instead of JSON
    if not resp.strip().startswith('['):
        # Try to extract JSON array from anywhere in response
        m = re.search(r'\[.*?\]', resp, re.DOTALL)
        if m:
            resp = m.group()
        else:
            # Complete fallback — force-include rules + metadata
            return []

    try:
        items = eval(resp.strip())
        valid = [f for f in items if isinstance(f, str) and f.endswith(".md")]
        if valid:
            return valid[:MAX_CANDIDATE_ARTICLES]
    except Exception:
        pass

    # Fallback — always try document_metadata first
    fallback = []
    if "document_metadata.md" in all_articles:
        fallback.append("document_metadata.md")
    fallback += [a for a in all_articles if a not in fallback]
    return fallback[:MAX_CANDIDATE_ARTICLES]


def force_include_articles(question: str, all_articles: list) -> list:
    """
    Rule-based article forcing — two strategies:
    1. Explicit topic triggers mapped to filename patterns
    2. Dynamic keyword matching: extract nouns from question, match against filenames
       This auto-handles any new document type without hardcoding.
    """
    q = question.lower()
    forced = []

    # ── Strategy 1: Explicit triggers ─────────────────────────────────────────

    # Metadata questions
    metadata_triggers = [
        'author', 'auther', 'reviewer', 'reviewed by', 'approver', 'approved by',
        'prepared by', 'rev no', 'revision', 'version', 'date of issue', 'issued',
        'who wrote', 'who issued', 'who prepared', 'when was', 'document number'
    ]
    if any(t in q for t in metadata_triggers):
        if "document_metadata.md" in all_articles:
            forced.append("document_metadata.md")

    # Audit articles
    if any(t in q for t in ['audit', 'internal audit', 'audit programme', 'audit schedule']):
        forced.extend([a for a in all_articles if 'audit' in a.lower()])

    # ISMS / manual articles
    if any(t in q for t in ['isms', 'policy', 'manual', 'information security']):
        forced.extend([a for a in all_articles
                       if 'isms' in a.lower() or 'manual' in a.lower()][:2])

    # Data centre / physical security
    dc_triggers = [
        'data cent', 'data center', 'dc management', 'physical security',
        'server room', 'network room', 'noc room', 'environmental control',
        'fire safety', 'access control', 'cctv', 'biometric', 'dc mgmt'
    ]
    if any(t in q for t in dc_triggers) or 'dc' in q.split():
        forced.extend([a for a in all_articles
                       if any(k in a.lower() for k in ['dc', 'data_cent', 'datacent', 'physical'])])

    # ── Strategy 2: Dynamic keyword → filename matching ────────────────────────
    # Catches any document topic without needing explicit rules per document
    stopwords = {
        'the', 'are', 'for', 'and', 'what', 'how', 'who', 'when', 'where',
        'is', 'in', 'of', 'to', 'a', 'an', 'at', 'be', 'was', 'were',
        'about', 'with', 'this', 'that', 'from', 'can', 'will', 'do',
        'does', 'did', 'has', 'have', 'had', 'its', 'their', 'our'
        'explain', 'describe', 'tell', 'give', 'list', 'show', 'define',
        'rules', 'rule', 'guidelines', 'guideline', 'overview', 'meaning',
    }
    import re as _re
    q_words = [w for w in _re.findall(r'[a-z]{3,}', q) if w not in stopwords]

    for article in all_articles:
        if article in forced:
            continue
        # data_centre_management.md → ['data', 'centre', 'management']
        fname_words = _re.findall(r'[a-z]{3,}', article.lower().replace('.md', ''))
        # 2+ query words overlap with filename words → force include
        matches = sum(1 for qw in q_words
                      if any(qw in fw or fw in qw for fw in fname_words))
        if matches >= 2:
            forced.append(article)

    return list(dict.fromkeys(forced))  # deduplicate preserving order


def answer_from_wiki(question: str, articles: dict) -> str:
    if not articles:
        return "This information is not available in the current knowledge base."

    articles_block = "\n\n---\n\n".join(
        prepare_article_block(fname, content)
        for fname, content in articles.items()
    )

    user_prompt = (
        "/no_think\n"
        f"Question: {question}\n\n"
        f"Knowledge base:\n{articles_block}\n\n"
        "Answer directly. Use exact filename from [SOURCE DOCUMENT: ...] for citations. "
        "No invented page numbers. No code blocks. No general knowledge."
    )
    return call_llm(ANSWER_PROMPT, user_prompt, max_tokens=QUERY_MAX_TOKENS)


def query(question: str) -> tuple:
    if is_offtopic(question):
        return GREETING_RESPONSE, [], []

    index = get_index()
    if not index:
        return "The knowledge base is not ready. Please contact your administrator.", [], []

    all_articles = list_articles()
    if not all_articles:
        return "No documents have been indexed yet.", [], []

    all_content = load_all_articles()

    # ── Step 1: Force-include rule-based articles ─────────────────────────────
    forced       = force_include_articles(question, all_articles)

    # ── Step 2: LLM semantic selector ────────────────────────────────────────
    llm_results  = llm_select_articles(question, all_articles)

    # ── Step 3: BM25 keyword search ──────────────────────────────────────────
    bm25, fnames = build_bm25_index()
    bm25_results = bm25_search(question, bm25, fnames, top_k=MAX_CANDIDATE_ARTICLES)

    # ── Step 4: Reciprocal Rank Fusion ───────────────────────────────────────
    fused = reciprocal_rank_fusion(llm_results, bm25_results)

    # ── Step 5: Merge forced + fused (forced articles always included) ────────
    candidate_names = list(dict.fromkeys(forced + fused))[:MAX_CANDIDATE_ARTICLES]

    # ── Step 6: Load candidate article content ────────────────────────────────
    candidates = {}
    for fname in candidate_names:
        if fname in all_content:
            candidates[fname] = all_content[fname]

    # ── Step 7: Cross-encoder reranking ──────────────────────────────────────
    final_articles = rerank_articles(question, candidates, top_k=MAX_FINAL_ARTICLES)

    # ── Step 8: LLM answer ───────────────────────────────────────────────────
    answer = answer_from_wiki(question, final_articles)
    answer = strip_not_available_suffix(answer)

    NOT_FOUND = "This information is not available in the current knowledge base"

    # ── Step 9: Retry with all articles if first attempt failed ──────────────
    # If the answer is "not available" but we haven't tried all articles yet,
    # retry once with every article in the knowledge base.
    # This is the safety net — catches all vocabulary mismatch failures.
    if NOT_FOUND in answer and len(all_content) > len(final_articles):
        # Load all articles, take top MAX_CANDIDATE_ARTICLES by reranker score
        all_candidates = {
            fname: content
            for fname, content in all_content.items()
        }
        all_reranked = rerank_articles(question, all_candidates,
                                       top_k=MAX_FINAL_ARTICLES + 1)
        retry_answer = answer_from_wiki(question, all_reranked)
        retry_answer = strip_not_available_suffix(retry_answer)
        # Use retry answer if it's more informative than "not available"
        if NOT_FOUND not in retry_answer:
            answer = retry_answer
            final_articles = all_reranked

    cleaned   = clean_answer(answer)
    citations = extract_citations(cleaned)
    return answer, list(final_articles.keys()), citations


# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown(
        '<div class="sb-brand"><div class="sb-brand-title">◈ Documents</div></div>',
        unsafe_allow_html=True
    )
    docs = get_uploaded_docs()
    st.markdown('<div class="sb-label">Documents</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="sb-stat"><div class="sb-stat-num">{len(docs)}</div>'
        f'<div class="sb-stat-lbl">Documents uploaded</div></div>',
        unsafe_allow_html=True
    )
    for doc in docs:
        display = _html.escape(doc if len(doc) <= 38 else doc[:35] + "…")
        st.markdown(
            f'<div class="sb-doc"><span class="sb-doc-icon">📄</span>{display}</div>',
            unsafe_allow_html=True
        )
    st.markdown(
        '<div class="sb-method">BM25 HYBRID · CROSS-ENCODER RERANK</div>',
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
    '<div class="kb-title">BHEL Knowledge Base</div></div>',
    unsafe_allow_html=True
)

# ── Two-tab layout ────────────────────────────────────────────────────────────

tab_labels = ["💬 Q&A Chat", "📋 Document Compare"]
tab1, tab2 = st.tabs(tab_labels)

# ════════════════════════════════════════════════════════════════════
# TAB 1 — Q&A CHAT
# ════════════════════════════════════════════════════════════════════
with tab1:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    if not st.session_state.messages:
        st.markdown(
            '<div class="welcome"><div class="welcome-icon">◈</div>'
            '<div class="welcome-title">What would you like to know?</div>'
            '<span class="hint">Who is the reviewer?</span>'
            '<span class="hint">How to conduct an internal audit?</span>'
            '<span class="hint">What is the revision number?</span>'
            '<span class="hint">Who is the author?</span>'
            '</div>',
            unsafe_allow_html=True
        )

    for msg in st.session_state.messages:
        if msg["role"] == "user":
            render_user_message(msg["content"])
        else:
            render_ai_message(msg["content"], msg.get("citations", []))

    # JS fix: move stBottom out of tab container → body level → position:fixed works
    st.markdown(
        '<div id="chat-bottom-anchor"></div>'
        '<script>'
        '(function fixChatBar(){'
        '  var bar=document.querySelector("[data-testid=\'stBottom\']");'
        '  if(bar && bar.parentElement !== document.body){'
        '    document.body.appendChild(bar);'
        '  }'
        '  var anchor=document.getElementById("chat-bottom-anchor");'
        '  if(anchor){anchor.scrollIntoView({behavior:"smooth",block:"end"});}'
        '  setTimeout(fixChatBar, 300);'  # re-run after Streamlit rerenders
        '})();'
        '</script>',
        unsafe_allow_html=True
    )

    if question := st.chat_input("Ask anything about BHEL policies, processes, or documents..."):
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
        st.error("Document Compare module failed to load. Check app_compare.py and extractor.py are in the same folder.")
        st.code("pip install openpyxl pymupdf pytesseract", language="bash")