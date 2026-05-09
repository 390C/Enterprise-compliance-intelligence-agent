# lint.py
"""
STEP 4 (weekly) — Wiki health check.

Run weekly or after large ingestion batches:
    python lint.py

The LLM scans all wiki articles and:
  - Finds contradictions between pages
  - Finds orphan pages (no cross-links)
  - Identifies important concepts without their own page
  - Suggests missing cross-references
  - Fixes what it can, flags what it can't
  - Writes a lint report to wiki/lint_report.md
  - Appends to wiki/log.md
"""
import os
from datetime import datetime
from openai import OpenAI
from config import (
    LM_STUDIO_BASE_URL, LM_STUDIO_API_KEY, COMPILE_MODEL,
    ARTICLES_DIR, INDEX_FILE, LOG_FILE, AGENTS_FILE,
    MAX_TOKENS, TEMPERATURE
)

client = OpenAI(base_url=LM_STUDIO_BASE_URL, api_key=LM_STUDIO_API_KEY)
LINT_REPORT = os.path.join(os.path.dirname(ARTICLES_DIR), "lint_report.md")


def read_file(path):
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_file(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def append_file(path, content):
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n" + content + "\n")


def call_llm(system, user):
    response = client.chat.completions.create(
        model=COMPILE_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.2,
        max_tokens=MAX_TOKENS,
    )
    return response.choices[0].message.content.strip()


def run():
    articles = [f for f in os.listdir(ARTICLES_DIR) if f.endswith(".md")] \
               if os.path.exists(ARTICLES_DIR) else []

    if not articles:
        print("No wiki articles found. Run compile.py first.")
        return

    print(f"Running lint on {len(articles)} wiki articles...\n")

    # Read all articles
    all_content = {}
    for article in articles:
        all_content[article] = read_file(os.path.join(ARTICLES_DIR, article))

    # Build a combined view (truncated for context window)
    wiki_summary = "\n\n---\n\n".join([
        f"**{fname}** (excerpt):\n{content[:500]}"
        for fname, content in all_content.items()
    ])

    schema = read_file(AGENTS_FILE)

    system = f"""{schema}

You are performing a health check (lint) on the company wiki.
Your job: find and fix issues. Be thorough but specific."""

    user = f"""Perform a health check on the company wiki.

Wiki articles ({len(articles)} total):
{wiki_summary}

Check for and report:
1. CONTRADICTIONS — facts that conflict between articles
2. ORPHAN PAGES — articles with no cross-links from other articles  
3. MISSING PAGES — important concepts mentioned but lacking their own article
4. MISSING CROSS-REFERENCES — articles that should link to each other but don't
5. STALE INFORMATION — anything that appears outdated

For each issue found:
- State the issue clearly
- Name the affected article(s)
- Suggest the fix

Write a structured lint report in markdown format.
Start with an executive summary: total issues found, severity breakdown."""

    print("Asking LLM to review wiki...")
    report = call_llm(system, user)

    # Save report
    report_with_header = f"""# Wiki Lint Report
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}
Articles checked: {len(articles)}

{report}
"""
    write_file(LINT_REPORT, report_with_header)
    print(f"✓ Lint report saved to: wiki/lint_report.md")

    # Append to log
    log_entry = f"""## [{datetime.now().strftime('%Y-%m-%d')}] lint
Health check complete. {len(articles)} articles reviewed.
See wiki/lint_report.md for full report.
"""
    if os.path.exists(LOG_FILE):
        append_file(LOG_FILE, log_entry)

    print("\n--- LINT SUMMARY ---")
    # Print first 30 lines of report
    for line in report.split("\n")[:30]:
        print(line)
    print("\n[Full report saved to wiki/lint_report.md]")


if __name__ == "__main__":
    run()
