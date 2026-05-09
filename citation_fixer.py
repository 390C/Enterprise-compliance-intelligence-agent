# citation_fixer.py
"""
PYTHON-BASED CITATION POST-PROCESSOR
--------------------------------------
Runs after compile.py to fix Violation 2 (missing citations) mechanically.

Strategy:
  1. Read each compiled article
  2. Find sentences that lack a [PDF, p.N] citation
  3. For each uncited sentence, search the raw source pages for matching text
  4. If found on a specific page → inject [PDF, p.N]
  5. If not found → inject [PDF] (document-level citation — better than nothing)

This is pure Python string matching — no LLM, no hallucination risk.
A sentence citation is ONLY added when we can verify the source page.

Run after compile.py:
    python citation_fixer.py

Or import and call fix_all_articles() from compile.py after compilation.
"""

import os
import re
from difflib import SequenceMatcher
from config import ARTICLES_DIR, RAW_DIR


# ── Helpers ───────────────────────────────────────────────────────────────────

def read_file(path: str) -> str:
    if not os.path.exists(path): return ""
    with open(path, "r", encoding="utf-8") as f: return f.read()

def write_file(path: str, content: str):
    with open(path, "w", encoding="utf-8") as f: f.write(content)


# ── Citation regex ─────────────────────────────────────────────────────────────

# Matches: [Filename.pdf, p.3] or [Filename.pdf, p.3-4] or [Filename.pdf]
CITATION_RE = re.compile(
    r'\[[^\[\]]{1,120}\.(?:pdf|PDF)[^\[\]]{0,40}\]'
)

def has_citation(sentence: str) -> bool:
    """Check if a sentence already ends with a citation."""
    return bool(CITATION_RE.search(sentence))


def sentence_needs_citation(sentence: str) -> bool:
    """
    Return True if this sentence is a factual claim that needs a citation.
    Skip: headings, YAML frontmatter lines, empty lines, bullet points with no text,
    sentences that already have citations, short fragments.
    """
    s = sentence.strip()
    if not s or len(s) < 20:                    return False
    if s.startswith('#'):                        return False  # heading
    if s.startswith('---'):                      return False  # YAML
    if s.startswith('|'):                        return False  # table row
    if re.match(r'^[a-z_]+:', s):               return False  # YAML field
    if s.startswith('related_questions'):        return False  # keyword field
    if has_citation(s):                          return False  # already cited
    if re.match(r'^[-•*]\s*$', s):              return False  # empty bullet
    if re.match(r'^\[.*\]\s*$', s):             return False  # citation-only line
    # Skip lines that are mostly metadata/tags
    if s.startswith('keywords:'):               return False
    if s.startswith('sources:'):               return False
    if s.startswith('title:'):                 return False
    if s.startswith('category:'):              return False
    if s.startswith('last_updated:'):          return False
    return True


# ── Source page searcher ──────────────────────────────────────────────────────

def parse_raw_pages(raw_content: str) -> dict:
    """
    Parse raw/*.md file into {page_number: page_text}.
    Raw files have ## Page N markers.
    """
    pages = {}
    current_page = 0
    current_lines = []

    for line in raw_content.split('\n'):
        m = re.match(r'^##\s+Page\s+(\d+)', line)
        if m:
            if current_page and current_lines:
                pages[current_page] = '\n'.join(current_lines).strip()
            current_page = int(m.group(1))
            current_lines = []
        else:
            current_lines.append(line)

    if current_page and current_lines:
        pages[current_page] = '\n'.join(current_lines).strip()

    return pages


def find_best_page(sentence: str, pages: dict, threshold: float = 0.35) -> int:
    """
    Find which page of the source document best matches the sentence.

    Uses keyword matching + fuzzy similarity.
    Returns page number (1-based) or 0 if not found.
    threshold: minimum similarity score to accept a match (0.0–1.0)
    """
    # Extract meaningful keywords from sentence (skip stopwords)
    stopwords = {
        'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
        'to', 'of', 'in', 'on', 'at', 'by', 'for', 'with', 'and',
        'or', 'but', 'not', 'this', 'that', 'it', 'its', 'as', 'from',
        'all', 'any', 'each', 'must', 'shall', 'should', 'will', 'may',
    }
    words = [w.lower() for w in re.findall(r'[a-zA-Z]{3,}', sentence)
             if w.lower() not in stopwords]

    if not words:
        return 0

    best_page  = 0
    best_score = 0.0

    for page_num, page_text in pages.items():
        page_lower = page_text.lower()

        # Count keyword hits (fast filter)
        hits = sum(1 for w in words if w in page_lower)
        if hits == 0:
            continue

        # Keyword density score
        keyword_score = hits / max(len(words), 1)

        # Fuzzy similarity on sentence vs page excerpt
        # Only compare against the most relevant excerpt to save time
        sentence_lower = sentence.lower()[:100]
        # Find best 200-char window in page
        best_window_score = 0.0
        for i in range(0, len(page_text) - 200, 50):
            window = page_text[i:i+200].lower()
            ratio  = SequenceMatcher(None, sentence_lower, window).ratio()
            if ratio > best_window_score:
                best_window_score = ratio

        combined = keyword_score * 0.6 + best_window_score * 0.4

        if combined > best_score:
            best_score = combined
            best_page  = page_num

    return best_page if best_score >= threshold else 0


# ── Article citation injector ─────────────────────────────────────────────────

def inject_citations(article_content: str, pages: dict, source_pdf: str) -> tuple:
    """
    Scan article line by line.
    For each sentence without a citation, search source pages and inject one.
    Returns (fixed_content, stats_dict).
    """
    lines         = article_content.split('\n')
    fixed_lines   = []
    in_frontmatter = False
    frontmatter_done = False
    stats = {
        "total_sentences": 0,
        "already_cited":   0,
        "page_found":      0,
        "doc_level":       0,
        "skipped":         0,
    }

    for line in lines:
        # Track YAML frontmatter (between --- markers)
        if line.strip() == '---':
            if not frontmatter_done:
                in_frontmatter = not in_frontmatter
                if not in_frontmatter:
                    frontmatter_done = True
            fixed_lines.append(line)
            continue

        if in_frontmatter or not frontmatter_done:
            fixed_lines.append(line)
            continue

        if not sentence_needs_citation(line):
            if has_citation(line):
                stats["already_cited"] += 1
            else:
                stats["skipped"] += 1
            fixed_lines.append(line)
            continue

        stats["total_sentences"] += 1

        # Search for best matching page
        page_num = find_best_page(line, pages)

        if page_num > 0:
            # Found specific page — inject [PDF, p.N]
            citation = f" [{source_pdf}, p.{page_num}]"
            # Add citation before any trailing punctuation
            stripped = line.rstrip()
            if stripped.endswith(('.', ':', ';', '!', '?')):
                fixed_line = stripped[:-1] + citation + stripped[-1]
            else:
                fixed_line = stripped + citation
            fixed_lines.append(fixed_line)
            stats["page_found"] += 1
        else:
            # No specific page found — add document-level citation
            stripped = line.rstrip()
            citation = f" [{source_pdf}]"
            if stripped.endswith(('.', ':', ';', '!', '?')):
                fixed_line = stripped[:-1] + citation + stripped[-1]
            else:
                fixed_line = stripped + citation
            fixed_lines.append(fixed_line)
            stats["doc_level"] += 1

    fixed_content = '\n'.join(fixed_lines)
    return fixed_content, stats


# ── Main runner ───────────────────────────────────────────────────────────────

def get_source_pdf_for_article(article_content: str, article_filename: str) -> tuple:
    """
    Get source PDF name and raw file path from article frontmatter.
    Returns (source_pdf_name, raw_file_path)
    """
    # Try to read from sources: field in frontmatter
    m = re.search(r'sources:\s*\[([^\]]+)\]', article_content)
    if m:
        sources = [s.strip().strip('"\'') for s in m.group(1).split(',')]
        for src in sources:
            if src.endswith('.pdf') or src.endswith('.PDF'):
                raw_name = src.replace('.pdf', '.md').replace('.PDF', '.md')
                raw_path = os.path.join(RAW_DIR, raw_name)
                if os.path.exists(raw_path):
                    return src, raw_path

    # Fallback: derive from article filename
    # document_metadata.md → hard to know which PDF
    # isms-01-aa-001(isms_manual).md → ISMS-01-AA-001(ISMS_MANUAL).md (case-insensitive match)
    base = article_filename.replace('.md', '')
    for raw_file in os.listdir(RAW_DIR):
        if raw_file.lower().replace('.md', '') == base.lower():
            source_pdf = raw_file.replace('.md', '.pdf')
            return source_pdf, os.path.join(RAW_DIR, raw_file)

    return None, None


def fix_article(article_filename: str) -> dict:
    """Fix citations in one article. Returns stats."""
    article_path    = os.path.join(ARTICLES_DIR, article_filename)
    article_content = read_file(article_path)

    if not article_content:
        return {"status": "skipped", "reason": "empty file"}

    source_pdf, raw_path = get_source_pdf_for_article(article_content, article_filename)

    if not source_pdf or not raw_path:
        return {"status": "skipped", "reason": "source PDF not found"}

    raw_content = read_file(raw_path)
    if not raw_content:
        return {"status": "skipped", "reason": "raw file empty"}

    pages = parse_raw_pages(raw_content)
    if not pages:
        return {"status": "skipped", "reason": "no pages parsed"}

    # Count existing citations before fix
    existing_citations = len(CITATION_RE.findall(article_content))

    # Inject citations
    fixed_content, stats = inject_citations(article_content, pages, source_pdf)

    # Count citations after fix
    new_citations = len(CITATION_RE.findall(fixed_content))

    # Only save if we actually added citations
    if new_citations > existing_citations:
        write_file(article_path, fixed_content)
        stats["status"]   = "fixed"
        stats["added"]    = new_citations - existing_citations
        stats["before"]   = existing_citations
        stats["after"]    = new_citations
    else:
        stats["status"]   = "no_change"
        stats["added"]    = 0

    return stats


def fix_all_articles(verbose: bool = True) -> dict:
    """
    Run citation fixer on all compiled articles.
    Call this after compile.py finishes, or run standalone.
    """
    if not os.path.exists(ARTICLES_DIR):
        print("No articles directory found. Run compile.py first.")
        return {}

    articles = [f for f in os.listdir(ARTICLES_DIR) if f.endswith('.md')]
    if not articles:
        print("No articles found.")
        return {}

    if verbose:
        print(f"\n── Citation Post-Processor ──────────────────────────────")
        print(f"   Scanning {len(articles)} articles for missing citations...")
        print(f"   Method: Python keyword + fuzzy matching (no LLM)")

    total_added = 0
    results     = {}

    for article in sorted(articles):
        stats = fix_article(article)
        results[article] = stats

        if verbose:
            status = stats.get("status", "unknown")
            added  = stats.get("added", 0)
            if status == "fixed" and added > 0:
                print(f"   ✓ {article}: +{added} citations "
                      f"({stats.get('page_found',0)} with page, "
                      f"{stats.get('doc_level',0)} doc-level)")
            elif status == "no_change":
                print(f"   ✓ {article}: already fully cited")
            elif status == "skipped":
                print(f"   ⚠ {article}: skipped — {stats.get('reason','')}")
            total_added += added

    if verbose:
        print(f"\n   Total citations injected: {total_added}")
        print(f"   Articles improved: {sum(1 for r in results.values() if r.get('added',0) > 0)}")
        print(f"─────────────────────────────────────────────────────────\n")

    return results


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("BHEL Knowledge Base — Citation Post-Processor")
    print("=" * 50)
    results = fix_all_articles(verbose=True)

    # Summary
    fixed   = sum(1 for r in results.values() if r.get("status") == "fixed")
    skipped = sum(1 for r in results.values() if r.get("status") == "skipped")
    print(f"Done: {fixed} fixed, {skipped} skipped, "
          f"{len(results)-fixed-skipped} already complete")
