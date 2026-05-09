# AGENTS.md — Company Wiki Schema

This file defines how the LLM maintains the company internal wiki.
It is the single source of truth for all wiki conventions.

---

## Wiki Structure

The wiki has three layers:

1. **raw/** — Immutable OCR'd source documents. Never modify these. Read-only.
2. **wiki/articles/** — LLM-compiled knowledge pages. You write and maintain these.
3. **wiki/index.md** — Master catalog. One line per article. You keep this updated.
4. **wiki/log.md** — Append-only activity log. You append entries here after every operation.

---

## Article Format

Every article in wiki/articles/ must follow this format:

```markdown
---
source_document:<Name of the pdf>
title: <Title of the article>
category: <policy|process|department|system|person|project|term>
sources: [filename1.md, filename2.md]
last_updated: YYYY-MM-DD
related: [other_article.md, another_article.md]
---

# <Title>

## Summary
One paragraph summary of the most important facts.

## Key Details
The main information, organized logically.

## Related Policies / Procedures
Links and cross-references to other wiki pages.

## Notes
Contradictions, caveats, things to verify.
```

---

## index.md Format

index.md must list every article in wiki/articles/:

```markdown
# Company Wiki Index
Last updated: YYYY-MM-DD | Total articles: N

## Policies
- [HR Leave Policy](articles/hr_leave_policy.md) — Annual leave, sick leave, maternity/paternity rules
- [IT Security Policy](articles/it_security.md) — Password rules, device usage, data classification

## Processes
- [Purchase Order Process](articles/purchase_order.md) — How to raise POs, approval thresholds
...

## Departments
...
```

---

## log.md Format

Every operation must be appended to log.md:

```
## [YYYY-MM-DD] ingest | <source filename>
Processed: <filename>. Created/updated N articles: article1.md, article2.md, ...

## [YYYY-MM-DD] lint
Health check complete. Issues found: N. Fixed: M. Flagged: K.

## [YYYY-MM-DD] query | <brief question summary>
Question answered using articles: article1.md, article2.md
```

---

## Ingest Workflow (when processing a new raw/ document)

1. Read the raw document fully.
2. Identify all key topics, entities, policies, processes, departments mentioned.
3. For each topic:
   - If an article already exists: update it with new information, note any contradictions.
   - If no article exists: create a new one in wiki/articles/.
4. Update wiki/index.md with any new articles.
5. Append an entry to wiki/log.md.
6. A single document may touch 5–15 wiki articles.

---

## Query Workflow

1. Read wiki/index.md to find relevant articles.
2. Read those specific article files.
3. Answer the question using only information in those articles.
4. Cite which articles you used.
5. If the answer is not found in any article, say so clearly.

---

## Lint Workflow

Scan all wiki articles and check for:
- Contradictions between pages (flag and attempt to resolve)
- Orphan pages (no inbound links from other articles or index)
- Important concepts mentioned but lacking their own page
- Missing cross-references between related pages
- Stale information (if dates suggest it may be outdated)

Write a lint report to wiki/lint_report.md with findings and actions taken.

---

## Rules

- Never modify files in raw/. They are immutable source of truth.
- Every article must be linked from index.md.
- Every operation must be logged in log.md.
- When information contradicts an existing article, note the contradiction in the Notes section.
- Cross-reference liberally — use [[article_name]] style links.
- Write for clarity. A colleague who has never seen the source document should understand the article.
