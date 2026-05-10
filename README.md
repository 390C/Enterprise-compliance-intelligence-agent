# 🏛️ Enterprise Compliance Intelligence Agent

> **AI-powered multi-agent system for procurement document intelligence, vendor comparison, and policy compliance — built for the Anthropic Claude Hackathon 2025**

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.38-red?logo=streamlit)
![Claude](https://img.shields.io/badge/Powered%20by-Claude%20%2F%20Fireworks%20AI-purple)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 📌 Problem Statement

Enterprise procurement teams deal with hundreds of vendor quotes, tender documents, and policy manuals every month. The challenge:

- **Manual review** of PDF vendor quotes takes hours per tender
- **Policy compliance** checks are error-prone and inconsistent
- **No single tool** connects the policy knowledge base to live document comparison
- **Procurement decisions** lack objective, data-driven scoring

---

## 💡 Solution

**Enterprise Compliance Intelligence Agent** is a multi-agent AI system with two core capabilities:

| Module | What it does |
|---|---|
| 📚 **Q&A Chat** | Ask natural language questions against your uploaded procurement policy documents. Uses BM25 + cross-encoder reranking for accurate retrieval. |
| 📊 **Document Compare** | Upload vendor quotes → get automatic extraction, compliance checking, and a full procurement scorecard — all computed by Python, not hallucinated by AI. |

---

## ✨ Key Features

### Q&A Chat Tab
- Upload PDFs (policy manuals, procurement guides, tender specs)
- Ask questions in plain English: *"What is the penalty for late delivery?"*
- Hybrid retrieval: **BM25 lexical search + sentence-transformer reranking**
- Citation-accurate answers with page references
- Works in offline mode (no internet required after first model download)

### Document Compare Tab
- Upload 2–5 vendor quote PDFs (or DOCX, Excel, CSV)
- **Python-first extraction** — all numbers extracted by regex, never by LLM (no hallucination risk)
- **Procurement Scorecard** — multi-factor ranking:
  - Price **40%** (lower = better)
  - Delivery Period **30%** (shorter = better)
  - Warranty Period **15%** (longer = better)
  - Payment Terms **15%** (longer = better for buyer)
- **Rule Compliance Check** — auto-extracts thresholds from policy wiki, checks each vendor
- **PDF + Text report download** — professional landscape A4 report with scorecard table
- AI-generated executive narrative (LLM supplements Python results, never replaces them)

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Streamlit Web Application                      │
│  ┌──────────────────────────┐  ┌──────────────────────────────┐ │
│  │     Q&A Chat Tab          │  │   Document Compare Tab        │ │
│  │  (app.py)                 │  │   (app_compare.py)            │ │
│  └──────────┬───────────────┘  └──────────────┬───────────────┘ │
└─────────────┼──────────────────────────────────┼─────────────────┘
              │                                   │
    ┌─────────▼──────────┐             ┌──────────▼──────────────┐
    │   Retrieval Engine  │             │   Comparison Pipeline    │
    │  ─────────────────  │             │  ──────────────────────  │
    │  BM25 (rank-bm25)   │             │  Phase 1: Python regex   │
    │  + Cross-encoder    │             │  extract all numbers     │
    │    reranker          │             │  (extractor.py)          │
    │  (sentence-trans.)  │             │                          │
    └─────────┬──────────┘             │  Phase 2: Rule matching  │
              │                         │  from wiki articles      │
    ┌─────────▼──────────┐             │  (comparator.py)         │
    │   Knowledge Base    │             │                          │
    │  ─────────────────  │             │  Phase 3: LLM narrative  │
    │  wiki/articles/*.md │             │  (Fireworks AI / LM      │
    │  raw/*.md (OCR)     │             │   Studio local)          │
    └─────────────────────┘             └──────────────────────────┘
              │                                   │
    ┌─────────▼───────────────────────────────────▼──────────────┐
    │               LLM Backend (configurable)                     │
    │   Fireworks AI  →  accounts/fireworks/models/qwen3-8b        │
    │   LM Studio     →  any local GGUF model (OpenAI-compatible) │
    └─────────────────────────────────────────────────────────────┘
```

---

## 🤖 Multi-Agent Design

The system uses **5 specialized agents** via the CrewAI framework (`crew_agents.py`):

| Agent | Role |
|---|---|
| **Document Analyst** | Extracts structured fields from raw vendor documents |
| **Policy Auditor** | Parses compliance rules from the knowledge base |
| **Comparator** | Runs Python arithmetic comparisons — no LLM for numbers |
| **Procurement Advisor** | Generates the executive narrative and recommendation |
| **Citation Checker** | Validates that all claims are backed by source text |

**Key principle:** Python handles all numbers. LLM handles language. This eliminates the #1 failure mode of AI procurement tools — hallucinated prices and quantities.

---

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| Frontend | Streamlit 1.38 |
| LLM API | Fireworks AI (qwen3-8b) / LM Studio (local) |
| PDF Extraction | PyMuPDF (fitz) + Pytesseract OCR fallback |
| Retrieval | rank-bm25 + sentence-transformers (BAAI/bge-reranker-base) |
| Comparison | Pure Python regex + arithmetic |
| PDF Reports | ReportLab (landscape A4) |
| Excel/CSV | openpyxl + xlrd + pandas |
| Agent Framework | CrewAI |

---

## 🚀 Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/390C/Enterprise-compliance-intelligence-agent.git
cd Enterprise-compliance-intelligence-agent
```

### 2. Create a virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
pip install reportlab python-docx
```

### 4. Set up your API key
Create a `.env` file in the project root:
```
FIREWORKS_API_KEY=your_fireworks_api_key_here
```
Get a free API key at [fireworks.ai](https://fireworks.ai) — the `qwen3-8b` model is free tier.

> **Using LM Studio instead?** Change `config.py`:
> ```python
> LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
> LM_STUDIO_API_KEY  = "lm-studio"
> QUERY_MODEL        = "your-local-model-name"
> ```

### 5. Add your policy documents
Place PDF policy documents in the `documents/` folder, then compile to wiki:
```bash
python compile.py   # builds wiki/articles/ from documents/
```

Or set `KNOWLEDGE_MODE = "raw"` in `config.py` to use OCR text directly.

### 6. Launch the app
```bash
streamlit run app.py
```
Open [http://localhost:8501](http://localhost:8501)

---

## 📁 Project Structure

```
Enterprise-compliance-intelligence-agent/
│
├── app.py                  # Main app — Q&A Chat tab
├── app_compare.py          # Document Compare tab (UI + PDF generation)
├── comparator.py           # Comparison pipeline and vendor scoring engine
├── extractor.py            # Python-only document extraction (PDF/Excel/CSV)
├── retrieval.py            # BM25 + reranker retrieval engine
├── compile.py              # Compiles policy PDFs into wiki articles
├── crew_agents.py          # CrewAI multi-agent definitions
├── config.py               # API keys, paths, model settings
├── citation_fixer.py       # Citation validation utility
│
├── documents/              # Source policy PDFs (input)
│   ├── pd_brochure.pdf
│   ├── conduct_english.pdf
│   └── procurement-manual-english.pdf
│
├── raw/                    # OCR-extracted markdown (auto-generated)
├── wiki/
│   ├── articles/           # Compiled policy articles (auto-generated)
│   └── index.md
│
├── requirements.txt
├── .env                    # API key — NOT committed to git
└── .gitignore
```

---

## 🧪 Demo Walkthrough

### Q&A Chat
1. App loads procurement policy documents from `wiki/articles/`
2. Type: *"What are the payment terms?"* → get a cited answer
3. Type: *"What is the penalty for late delivery?"* → exact clause with page reference

### Document Compare
1. Select **Vendor Quote Comparison**
2. Upload 3–5 vendor PDF quotes
3. Click **Run Comparison** and see:
   - **Procurement Scorecard** — vendors ranked by weighted score
   - **Executive Summary** — recommended vendor with score breakdown
   - **Side-by-Side** — price, delivery, warranty, payment terms
   - **Rule Compliance** — PASS/FAIL against policy thresholds (no AI involved)
   - **AI Summary** — narrative analysis
4. Click **Download PDF Report** — professional landscape A4 report

---

## 🔒 Design Principles

1. **Python extracts numbers, LLM interprets language** — zero hallucination risk on prices
2. **Compliance verdicts are arithmetic** — PASS/FAIL never delegated to AI
3. **Offline-capable** — works with LM Studio locally, no cloud dependency required
4. **Audit trail** — every extracted value shows its raw source text
5. **Modular agents** — each agent has a single, auditable responsibility

---

## 📊 Procurement Scoring Methodology

```
Score = (Price x 0.40) + (Delivery x 0.30) + (Warranty x 0.15) + (PaymentTerms x 0.15)

Where each metric is normalised 0–100 across all vendors:
  Price score         = 100 for cheapest vendor,  0 for most expensive
  Delivery score      = 100 for shortest lead time, 0 for longest
  Warranty score      = 100 for longest warranty,  0 for shortest
  Payment Terms score = 100 for most days offered, 0 for fewest
                        (longer payment terms = better buyer cash flow)

Compliant vendors always ranked above non-compliant vendors.
```

---

## 🏆 Hackathon Details

**Event:** Anthropic Claude Hackathon 2025
**Category:** Enterprise AI / Agentic Systems

**Why this matters:**
- Government and enterprise procurement worth trillions of dollars relies on manual document review
- A single compliance error in a tender can cost millions in penalties or disqualification
- This system turns a multi-day compliance audit into a 30-second automated check

**Innovation highlights:**
- Hybrid Python + LLM pipeline eliminates number hallucination
- Real multi-agent architecture (Document Analyst, Policy Auditor, Comparator, Advisor, Citation Checker)
- First system to apply weighted procurement scoring with live policy compliance in one tool
- Works 100% offline with LM Studio for air-gapped government deployments

---

## 📄 License

MIT License

---

*Built with Claude AI, Fireworks AI, and Streamlit*
