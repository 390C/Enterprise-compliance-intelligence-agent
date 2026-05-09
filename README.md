<<<<<<< HEAD
# Company LLM Wiki — Karpathy Pattern
**Stack:** LM Studio + PyMuPDF + Tesseract OCR + Pure Markdown (NO vector DB)
**Hardware:** Windows, 8GB GPU + 128GB RAM — fully offline after install

---

## ARCHITECTURE

```
┌─────────────────────────────────────────────────────────────────┐
│                    KARPATHY LLM WIKI                            │
│                                                                 │
│  PHASE 1 — OCR  (run once per new PDF batch)                   │
│  ─────────────────────────────────────────                      │
│  Scanned PDFs ──► ocr_to_raw.py ──► raw/*.md  (immutable)      │
│                                                                 │
│  PHASE 2 — COMPILE  (run once after OCR)                       │
│  ──────────────────────────────────────                         │
│  raw/*.md ──► LLM reads & synthesizes ──► wiki/articles/*.md   │
│                                       ──► wiki/index.md         │
│                                       ──► wiki/log.md           │
│                                                                 │
│  PHASE 3 — QUERY  (every user question)                        │
│  ─────────────────────────────────────                          │
│  Question                                                       │
│    └─► LLM reads index.md  (catalog fits in context)           │
│    └─► LLM picks relevant article pages                         │
│    └─► LLM reads those articles                                 │
│    └─► LLM answers from pre-compiled knowledge                  │
│                                                                 │
│  PHASE 4 — LINT  (run weekly)                                  │
│  ────────────────────────────                                   │
│  LLM scans wiki ──► finds contradictions, gaps, orphans        │
│                 ──► writes fixes back to wiki                   │
└─────────────────────────────────────────────────────────────────┘

WHY THIS BEATS YOUR OLD RAG:
  Old RAG query:  question → embed → cold search → raw chunks → LLM (slow, misses synthesis)
  Wiki query:     question → read index → read articles → answer (fast, pre-synthesized)
```

---

## FOLDER STRUCTURE

```
company-wiki/
├── documents/          ← Drop your scanned PDFs here
├── raw/                ← Auto: OCR'd markdown per PDF (immutable, LLM reads only)
├── wiki/
│   ├── index.md        ← Master catalog of all wiki pages (LLM maintains)
│   ├── log.md          ← Append-only activity log (LLM maintains)
│   └── articles/       ← Compiled knowledge pages (LLM writes)
├── AGENTS.md           ← Schema: tells LLM how to maintain the wiki
├── config.py           ← All settings including LM Studio URL + model
├── ocr_to_raw.py       ← Step 1: PDF → raw/
├── compile.py          ← Step 2: raw/ → wiki/ (the Karpathy step)
├── app.py              ← Streamlit chat UI
├── lint.py             ← Weekly wiki health check
└── requirements.txt
```

---

## LM STUDIO MODEL RECOMMENDATIONS (for your 8GB GPU + 128GB RAM)

| Purpose | Model | Where it runs |
|---------|-------|---------------|
| Compile (accuracy) | Qwen2.5-32B Q4_K_M | CPU (128GB RAM) — run overnight |
| Query (speed) | Qwen2.5-14B Q4_K_M | GPU (8GB VRAM) — instant answers |
| One model for both | Mistral-Nemo-12B Q6 | GPU (8GB VRAM) |

In LM Studio: Models → Search → Download → Local Server → Start (port 1234)

---

## SETUP STEPS

```bat
# 1. Install Python deps
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# 2. Install Tesseract (for scanned PDFs)
#    Download: https://github.com/UB-Mannheim/tesseract/wiki
#    Install to default: C:\Program Files\Tesseract-OCR\

# 3. Start LM Studio server (load your model first)

# 4. Drop PDFs into documents/ folder

# 5. OCR the PDFs
python ocr_to_raw.py

# 6. Compile the wiki (run once, or after adding new PDFs)
python compile.py

# 7. Start chat UI
streamlit run app.py

# 8. Weekly: run health check
python lint.py
```
=======
# Enterprise-compliance-intelligence-agent
Multi-agent document auditing beyond RAG
>>>>>>> e26aff4dc8cfc4fab753729871ee77a14016d0dd
