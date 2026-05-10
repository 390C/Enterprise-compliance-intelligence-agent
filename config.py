# config.py 

import os
from dotenv import load_dotenv
load_dotenv()

LM_STUDIO_BASE_URL = "https://api.fireworks.ai/inference/v1"
LM_STUDIO_API_KEY  = os.getenv("FIREWORKS_API_KEY")
QUERY_MODEL        = "accounts/fireworks/models/qwen3-8b"
COMPILE_MODEL      = "accounts/fireworks/models/llama-v3p3-70b-instruct"

# Reranker (FREE — runs locally on CPU, no API call needed)
RERANKER_MODEL = "BAAI/bge-reranker-base"

# ── Paths ──────────────────────────────────────────────────────────────────────
DOCUMENTS_DIR = "./documents"
RAW_DIR       = "./raw"
WIKI_DIR      = "./wiki"
ARTICLES_DIR  = "./wiki/articles"
INDEX_FILE    = "./wiki/index.md"
LOG_FILE      = "./wiki/log.md"
AGENTS_FILE   = "./AGENTS.md"

# ── Tesseract ──────────────────────────────────────────────────────────────────
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# ── Token limits ───────────────────────────────────────────────────────────────
# ROOT CAUSE OF WRONG ANSWERS: MAX_TOKENS was 300 — articles were cut off at 300 tokens.
# COMPILE needs high tokens to write complete articles (2000 minimum).
# QUERY needs moderate tokens for answers (600 is enough).
COMPILE_MAX_TOKENS = 4000   # for compile.py — writing articles
QUERY_MAX_TOKENS   = 600    # for app.py — answering questions
SELECTOR_MAX_TOKENS = 80    # for article selector — just a JSON array

# Keep MAX_TOKENS for backward compatibility (used by compile.py)
MAX_TOKENS = COMPILE_MAX_TOKENS

TEMPERATURE   = 0.0  # Very low = factual, deterministic, no creativity
CONTEXT_LIMIT = 8000

# ── Add these lines to your existing config.py ────────────────────

RAW_DIR = "./raw"

# "raw" = use OCR'd text directly (no compile needed, exact PDF words)
# "wiki" = use compiled wiki/articles/ (needs compile.py)
KNOWLEDGE_MODE = "raw"

# Token limits (split from old MAX_TOKENS = 300 which was the bug)
COMPILE_MAX_TOKENS  = 2000
QUERY_MAX_TOKENS    = 600
SELECTOR_MAX_TOKENS = 80
MAX_TOKENS          = COMPILE_MAX_TOKENS   # keeps compile.py working

TEMPERATURE = 0.0   # fully deterministic — eliminates answer instability

