---
name: search-knowledge-base
description: >
  Searches the product knowledge base (documentation, FAQs, troubleshooting
  guides) to find relevant answers for a customer query. Returns ranked
  results with source citations so responses are grounded and verifiable.
triggers:
  - After message analysis identifies a question, bug report, or feature inquiry
  - When the agent needs factual product information to compose a response
tools:
  - filesystem
  - grep
  - glob
version: incubation-1.0
---

# Search Knowledge Base

## Purpose
Find the most relevant documentation snippets to answer a customer's question.
All AI-generated responses MUST be grounded in knowledge base content — never
fabricate product information.

## Inputs
| Field          | Type     | Required | Description                              |
|----------------|----------|----------|------------------------------------------|
| query          | string   | yes      | The customer's question or topic         |
| intent         | string   | yes      | Intent from analyze-customer-message     |
| product_areas  | list     | no       | Product areas from entity extraction     |
| max_results    | int      | no       | Max snippets to return (default: 5)      |

## Knowledge Base Structure (Incubation Phase)
During prototyping, the knowledge base lives as local files:

```
knowledge-base/
  docs/              # Product documentation (markdown)
  faqs/              # Frequently asked questions
  troubleshooting/   # Known issues and fixes
  release-notes/     # Version changelogs
  policies/          # Billing, refund, SLA policies
```

## Step-by-Step Instructions

### Step 1 — Prepare the search query
- Extract key terms from the customer query.
- Remove stop words and filler phrases.
- Identify synonyms for product-specific terminology.
- Build a list of 3-5 search terms ranked by relevance.

### Step 2 — Determine search scope
Based on intent, prioritize folders:

| Intent             | Primary Folders                     | Secondary         |
|--------------------|-------------------------------------|--------------------|
| `question`         | `docs/`, `faqs/`                    | `troubleshooting/` |
| `bug_report`       | `troubleshooting/`, `release-notes/`| `docs/`            |
| `feature_request`  | `release-notes/`, `docs/`           | `faqs/`            |
| `billing_inquiry`  | `policies/`, `faqs/`                | `docs/`            |
| `account_issue`    | `troubleshooting/`, `docs/`         | `faqs/`            |
| `general_inquiry`  | `faqs/`, `docs/`                    | all                |

### Step 3 — Search the knowledge base
- Use `glob` to find relevant files by name matching.
- Use `grep` to search file contents for key terms.
- Read the top matching files with `filesystem`.
- Score each result by:
  - Term frequency in the document
  - Recency (newer docs preferred)
  - Section heading relevance

### Step 4 — Extract relevant snippets
For each matching document:
- Pull the most relevant section (not the entire doc).
- Keep snippets under 500 words each.
- Preserve markdown formatting for code blocks and lists.
- Note the source file path and section heading.

### Step 5 — Rank and deduplicate
- Remove duplicate or near-duplicate snippets.
- Rank by relevance score (highest first).
- Return at most `max_results` snippets.

### Step 6 — Handle no results
If no relevant results are found:
- Set `found: false` in output.
- Suggest the query may need escalation to a human.
- Do NOT fabricate an answer.

## Output Schema
```python
{
    "found": bool,                # Whether relevant results exist
    "results": [
        {
            "snippet": str,       # Relevant text excerpt
            "source_file": str,   # Path to the source document
            "section": str,       # Section heading
            "relevance_score": float,  # 0.0 to 1.0
            "last_updated": str   # File modification date
        }
    ],
    "search_terms_used": list[str],
    "total_docs_searched": int,
    "suggestion": str | None      # Suggestion if no results found
}
```

## Safety Rules
- Never return internal-only documentation marked with `<!-- internal -->`.
- Do not expose file system paths to customers — strip them in responses.
- If the knowledge base is empty or missing, flag for human escalation.
- Always cite sources so humans can verify AI answers.
