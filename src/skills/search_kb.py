"""Skill 4 — search_kb: keyword-based knowledge base search.

Loads all *.md files from data/kb/, extracts query keywords from the
analysis intent and entities, scores each article section by keyword
frequency, and returns the top 3 results with source, heading, score,
and snippet.

Input:  analysis dict (from AnalysisResult.to_dict())
Output: list[dict]  (up to 3 results, or empty list if nothing matches)
"""

import os
import re

KB_DIR = os.path.join("data", "kb")
MAX_RESULTS = 3
MAX_SNIPPET_CHARS = 500

# ---------------------------------------------------------------------------
# Stop words to strip from search queries
# ---------------------------------------------------------------------------

STOP_WORDS = frozenset(
    "a an the is are was were be been being have has had do does did "
    "will would shall should may might can could of in on at to for "
    "with by from up about into over after and but or nor not no so "
    "yet if then than that this these those it its i me my we our you "
    "your he she they them their what which who whom how where when "
    "why all each every both few more most other some such any many "
    "much very too also just only own same still even again further "
    "once here there above below between through during before hi "
    "hello please help thanks thank need want".split()
)

# Intent-to-keyword hints: inject extra search terms based on intent
INTENT_KEYWORDS = {
    "question": [],
    "bug_report": ["error", "issue", "problem", "fix", "troubleshoot"],
    "feature_request": ["feature", "plan", "upgrade"],
    "billing_inquiry": ["billing", "payment", "invoice", "subscription",
                        "pricing", "refund"],
    "account_issue": ["account", "login", "password", "access"],
    "complaint": [],
    "praise": [],
    "cancellation": ["cancel", "refund", "policy"],
    "general_inquiry": [],
    "empty_message": [],
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def search_kb(analysis: dict) -> list[dict]:
    """Search the knowledge base for articles matching the analysis.

    Args:
        analysis: dict matching AnalysisResult.to_dict() schema

    Returns:
        list of up to 3 result dicts, each with:
          - source: filename
          - section: matched section heading
          - relevance_score: float
          - snippet: up to 500 chars of content
        Returns empty list if no matches found.
    """
    # Step 1 — Build search terms from analysis
    terms = _build_search_terms(analysis)
    if not terms:
        return []

    # Step 2 — Load and parse all KB articles into sections
    articles = _load_kb_articles()
    if not articles:
        return []

    # Step 3 — Score each section against the search terms
    scored = []
    for article in articles:
        # Boost articles whose filename matches search terms
        fname_lower = article["filename"].lower().replace("-", " ")
        fname_boost = 1.0
        for term in terms:
            if term in fname_lower:
                fname_boost = 1.5
                break

        for section in article["sections"]:
            score = _score_section(section["text"], terms)
            # Also boost when the section heading matches a search term
            heading_lower = section["heading"].lower()
            for term in terms:
                if term in heading_lower:
                    score += 2
                    break

            score *= fname_boost

            if score > 0:
                scored.append({
                    "source": article["filename"],
                    "section": section["heading"],
                    "relevance_score": score,
                    "snippet": _make_snippet(section["text"]),
                })

    if not scored:
        return []

    # Step 4 — Rank by score descending and return top N
    scored.sort(key=lambda r: r["relevance_score"], reverse=True)

    # Normalize scores relative to the best match (0.0-1.0 scale)
    best = scored[0]["relevance_score"]
    for item in scored:
        item["relevance_score"] = round(item["relevance_score"] / best, 2)

    return scored[:MAX_RESULTS]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _build_search_terms(analysis: dict) -> list[str]:
    """Extract meaningful search terms from the analysis dict."""
    terms = []

    # Add message_keywords from analysis (content words from original message)
    for kw in analysis.get("message_keywords", []):
        cleaned = kw.lower().strip()
        if cleaned and cleaned not in STOP_WORDS and cleaned not in terms:
            terms.append(cleaned)

    # Add entities (most specific signal)
    for entity in analysis.get("entities", []):
        # Skip error-code entities for KB search (they're ticket-specific)
        if entity.startswith("error:"):
            continue
        cleaned = entity.lower().strip()
        if cleaned and cleaned not in STOP_WORDS and cleaned not in terms:
            terms.append(cleaned)

    # Add intent-derived keywords
    intent = analysis.get("intent", "")
    for kw in INTENT_KEYWORDS.get(intent, []):
        if kw not in terms:
            terms.append(kw)

    # If still no terms, derive from intent name itself
    if not terms and intent and intent != "empty_message":
        # Convert intent like "billing_inquiry" -> ["billing", "inquiry"]
        for part in intent.split("_"):
            if part not in STOP_WORDS:
                terms.append(part)

    return terms


def _load_kb_articles() -> list[dict]:
    """Load all *.md files from data/kb/ and parse into sections.

    Returns list of article dicts with:
        - filename: str
        - sections: list of {heading, text}
    """
    articles = []

    if not os.path.isdir(KB_DIR):
        return articles

    for filename in sorted(os.listdir(KB_DIR)):
        if not filename.endswith(".md"):
            continue
        filepath = os.path.join(KB_DIR, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
        except OSError:
            continue

        sections = _parse_sections(content, filename)
        articles.append({
            "filename": filename,
            "sections": sections,
        })

    return articles


def _parse_sections(content: str, filename: str) -> list[dict]:
    """Split markdown content into sections by headings.

    Each section includes the heading and all text until the next heading
    of equal or higher level.
    """
    lines = content.split("\n")
    sections = []
    current_heading = filename.replace(".md", "").replace("-", " ").title()
    current_lines = []

    for line in lines:
        heading_match = re.match(r"^(#{1,4})\s+(.+)$", line)
        if heading_match:
            # Save previous section if it has content
            if current_lines:
                text = "\n".join(current_lines).strip()
                if text:
                    sections.append({
                        "heading": current_heading,
                        "text": text,
                    })
            current_heading = heading_match.group(2).strip()
            current_lines = []
        else:
            current_lines.append(line)

    # Save final section
    if current_lines:
        text = "\n".join(current_lines).strip()
        if text:
            sections.append({
                "heading": current_heading,
                "text": text,
            })

    return sections


def _score_section(text: str, terms: list[str]) -> float:
    """Score a section by counting keyword occurrences (term frequency)."""
    lower = text.lower()
    total = 0
    matched_terms = 0

    for term in terms:
        count = lower.count(term)
        if count > 0:
            total += count
            matched_terms += 1

    # Bonus for matching multiple different terms
    if matched_terms >= 2:
        total *= 1.0 + (matched_terms - 1) * 0.25

    return total


def _make_snippet(text: str) -> str:
    """Return at most MAX_SNIPPET_CHARS characters of text."""
    text = text.strip()
    if len(text) <= MAX_SNIPPET_CHARS:
        return text
    # Reserve 3 chars for "..." suffix
    limit = MAX_SNIPPET_CHARS - 3
    truncated = text[:limit]
    # Cut at the last space to avoid mid-word truncation
    last_space = truncated.rfind(" ")
    if last_space > limit * 0.7:
        truncated = truncated[:last_space]
    return truncated + "..."
