"""Skill 1 — analyze_message: rule-based message analysis.

Classifies intent, assesses sentiment, determines urgency, extracts entities,
detects language, and computes confidence. Pure keyword/heuristic approach
with no external dependencies.

Input:  message dict (from Message.to_dict())
Output: analysis dict (compatible with AnalysisResult.from_dict())
"""

import re

from src.models.analysis import AnalysisResult

# ---------------------------------------------------------------------------
# Keyword dictionaries
# ---------------------------------------------------------------------------

INTENT_KEYWORDS = {
    "cancellation": [
        "cancel", "cancellation", "terminate", "end my", "close my account",
        "stop my subscription", "downgrade", "unsubscribe", "opt out",
        "don't want", "do not want", "discontinue",
    ],
    "bug_report": [
        "bug", "error", "crash", "broken", "not working", "doesn't work",
        "won't load", "fails", "failure", "issue", "glitch", "problem",
        "can't open", "cannot open", "stuck", "freeze", "frozen",
        "unexpected", "wrong", "incorrect", "not appear", "doesn't appear",
        "don't appear", "sync error", "conflict", "not syncing",
    ],
    "billing_inquiry": [
        "billing", "invoice", "payment", "charge", "charged", "subscription",
        "pricing", "price", "cost", "refund", "receipt", "credit card",
        "plan upgrade", "plan downgrade", "renewal", "overcharged", "fee",
    ],
    "account_issue": [
        "login", "log in", "sign in", "password", "locked out", "can't access",
        "cannot access", "access denied", "permission", "two-factor", "2fa",
        "mfa", "authentication", "reset password", "forgot password",
        "account locked", "verify", "verification",
    ],
    "feature_request": [
        "feature request", "would be nice", "wish", "suggest", "suggestion",
        "could you add", "please add", "new feature", "enhancement",
        "it would help", "would love", "improvement", "missing feature",
        "would appreciate", "would be great", "it would be great",
        "is it possible", "future update", "integrate", "integration",
    ],
    "complaint": [
        "terrible", "awful", "worst", "unacceptable", "disappointed",
        "frustrating", "frustrated", "ridiculous", "horrible", "disgusted",
        "fed up", "waste of time", "useless", "pathetic", "furious",
        "angry", "outraged",
    ],
    "praise": [
        "great", "awesome", "love it", "excellent", "fantastic", "amazing",
        "wonderful", "thank you", "thanks", "helpful", "impressed",
        "well done", "good job", "perfect", "appreciate", "happy with",
        "satisfied", "brilliant",
    ],
    "question": [
        "how do i", "how can i", "how to", "what is", "where is", "when",
        "can i", "could you tell", "is it possible", "help me", "guide",
        "tutorial", "instructions", "explain", "what does", "how does",
        "where can", "do you have",
    ],
}

POSITIVE_WORDS = [
    "great", "good", "excellent", "awesome", "love", "happy", "pleased",
    "fantastic", "amazing", "wonderful", "thank", "thanks", "appreciate",
    "helpful", "perfect", "impressed", "brilliant", "nice", "best",
    "satisfied", "enjoy", "superb", "outstanding", "delighted",
]

NEGATIVE_WORDS = [
    "bad", "terrible", "awful", "worst", "hate", "angry", "frustrated",
    "disappointing", "disappointed", "horrible", "useless", "broken",
    "annoying", "unacceptable", "ridiculous", "pathetic", "furious",
    "disgusted", "waste", "problem", "fail", "failed", "failure",
    "poor", "slow", "crash", "bug", "error", "wrong", "sucks",
]

URGENCY_CRITICAL_KEYWORDS = [
    "data loss", "data lost", "security breach", "hacked", "compromised",
    "service down", "outage", "all data gone", "deleted everything",
    "legal action", "lawyer", "lawsuit", "emergency", "urgent",
    "self-harm", "suicide", "violence", "threat",
]

URGENCY_HIGH_KEYWORDS = [
    "blocking", "blocked", "can't work", "cannot work", "deadline",
    "cancel", "cancellation", "billing error", "overcharged",
    "double charged", "production down", "critical", "asap",
    "immediately", "right now",
]

URGENCY_MEDIUM_KEYWORDS = [
    "bug", "error", "not working", "doesn't work", "broken", "confused",
    "help", "issue", "problem", "trouble", "stuck", "slow",
]

# Product features for CloudSync entity extraction
PRODUCT_ENTITIES = [
    "cloudsync", "file sync", "file sharing", "collaboration",
    "real-time editing", "desktop app", "mobile app", "web app",
    "integrations", "slack", "google drive", "dropbox", "onedrive",
    "smart sync", "selective sync", "version history", "conflict resolution",
    "shared folders", "link sharing", "team workspace", "permissions",
    "comments", "annotations", "task management", "notifications",
    "enterprise", "business", "starter", "professional",
    "sso", "encryption", "audit log", "compliance",
]

ERROR_CODE_PATTERN = re.compile(
    r"(?:^|[\s,.;:])(?:error|err|code|#)\s*[:# -]?\s*([A-Z][A-Z0-9][\w-]{1,14})",
    re.IGNORECASE | re.MULTILINE,
)

# Simple non-English detection: common non-English words
NON_ENGLISH_MARKERS = {
    "es": ["hola", "gracias", "por favor", "ayuda", "quiero", "necesito",
           "problema", "cuenta"],
    "fr": ["bonjour", "merci", "s'il vous", "aide", "problème", "compte",
           "comment"],
    "de": ["hallo", "danke", "bitte", "hilfe", "problem", "konto", "wie"],
    "pt": ["olá", "obrigado", "por favor", "ajuda", "problema", "conta"],
    "ja": ["ありがとう", "助けて", "問題"],
    "zh": ["你好", "谢谢", "帮助", "问题"],
}

HTML_TAG_PATTERN = re.compile(r"<[^>]+>")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _normalize(body: str, channel: str) -> str:
    """Strip HTML (email), trim whitespace, collapse blank lines."""
    text = body or ""
    if channel == "email":
        text = HTML_TAG_PATTERN.sub("", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _detect_language(text: str) -> str:
    """Return ISO 639-1 code. Defaults to 'en'."""
    lower = text.lower()
    for lang, markers in NON_ENGLISH_MARKERS.items():
        hits = sum(1 for m in markers if m in lower)
        if hits >= 2:
            return lang
    return "en"


QUESTION_FRAME_PATTERNS = [
    "how do i", "how can i", "how to", "what is", "what are",
    "where is", "where can", "can i", "is it possible",
    "could you tell", "help me", "what does", "how does",
]

# Intents that override question framing (user is clearly doing this action)
STRONG_ACTION_INTENTS = ("cancellation", "complaint", "praise", "feature_request")


def _classify_intent(text: str) -> tuple[str, float]:
    """Return (intent, raw_confidence) using keyword scoring.

    When the message is framed as a question (e.g. "how do I reset my
    password?"), we treat it as intent=question about a topic, unless a
    strong-action intent (cancellation, complaint, etc.) also matches.
    """
    lower = text.lower()
    scores: dict[str, int] = {}

    for intent, keywords in INTENT_KEYWORDS.items():
        count = sum(1 for kw in keywords if kw in lower)
        if count > 0:
            scores[intent] = count

    if not scores:
        return "general_inquiry", 0.3

    # Detect question-framing patterns
    question_frame = sum(1 for p in QUESTION_FRAME_PATTERNS if p in lower)

    # If the message is framed as a question and "question" matched at all,
    # boost question score — unless a strong action intent dominates.
    if question_frame >= 1 and "question" in scores:
        strong_action_present = any(
            i in scores and scores[i] >= 2 for i in STRONG_ACTION_INTENTS
        )
        if not strong_action_present:
            scores["question"] += question_frame

    # Pick intent with highest keyword hits
    best_intent = max(scores, key=scores.get)
    best_count = scores[best_intent]

    # Confidence: more keyword hits → higher confidence, capped at 1.0
    # Use min(total_keywords, 8) as denominator so large keyword lists
    # don't unfairly penalize confidence when several keywords match.
    # Base of 0.5 ensures short, clear messages with 2+ hits clear the
    # 0.6 escalation threshold (previously 0.4 caused false escalations).
    effective_max = min(len(INTENT_KEYWORDS[best_intent]), 8)
    raw_confidence = min(1.0, 0.5 + (best_count / max(effective_max, 1)) * 0.5)

    # Length-based boost: longer, substantive messages (100+ chars) show
    # the customer took time to explain — give a small uplift (+0.05 at
    # 200+ chars). This prevents well-written messages from being penalized
    # for having fewer keyword hits relative to the keyword list size.
    msg_len = len(lower)
    if msg_len >= 200:
        raw_confidence = min(1.0, raw_confidence + 0.05)
    elif msg_len >= 100:
        raw_confidence = min(1.0, raw_confidence + 0.03)

    # If multiple intents tied or close, reduce confidence.
    # Exclude "question" and "praise" from ambiguity check when another
    # intent won — question is a framing style (not a conflicting intent)
    # and praise is often just politeness ("thanks").
    competing_scores = [
        v for k, v in scores.items()
        if k != best_intent and not (
            best_intent not in ("question", "praise")
            and k in ("question", "praise")
        )
    ]
    if competing_scores and max(competing_scores) >= best_count * 0.8:
        raw_confidence *= 0.8

    return best_intent, round(raw_confidence, 2)


def _assess_sentiment(text: str) -> tuple[float, str]:
    """Return (score, label) from word counting."""
    lower = text.lower()
    pos = sum(1 for w in POSITIVE_WORDS if w in lower)
    neg = sum(1 for w in NEGATIVE_WORDS if w in lower)

    raw = pos - neg
    # Clamp to -2.0 .. +2.0
    score = max(-2.0, min(2.0, float(raw)))

    if score >= 1.5:
        label = "very_positive"
    elif score >= 0.5:
        label = "positive"
    elif score <= -1.5:
        label = "very_negative"
    elif score <= -0.5:
        label = "negative"
    else:
        label = "neutral"

    return round(score, 1), label


def _determine_urgency(text: str, intent: str) -> str:
    """Return urgency level from keyword signals and intent."""
    lower = text.lower()

    for kw in URGENCY_CRITICAL_KEYWORDS:
        if kw in lower:
            return "critical"

    for kw in URGENCY_HIGH_KEYWORDS:
        if kw in lower:
            return "high"

    # Intent-driven overrides (before generic medium keywords)
    if intent == "cancellation":
        return "high"
    if intent in ("praise", "general_inquiry"):
        return "low"
    if intent == "complaint":
        return "medium"

    for kw in URGENCY_MEDIUM_KEYWORDS:
        if kw in lower:
            return "medium"

    if intent == "question":
        return "low"

    return "medium"


_KB_STOP_WORDS = frozenset(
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


def _extract_message_keywords(text: str) -> list[str]:
    """Extract content words from the message for KB search.

    Strips stop words and punctuation, returns unique lower-case terms
    in order of appearance. Capped at 10 keywords.
    """
    # Split on non-alpha chars, lower-case, deduplicate
    words = re.findall(r"[a-zA-Z]{2,}", text.lower())
    seen: set[str] = set()
    keywords: list[str] = []
    for w in words:
        if w not in _KB_STOP_WORDS and w not in seen:
            seen.add(w)
            keywords.append(w)
    return keywords[:10]


def _extract_entities(text: str) -> list[str]:
    """Extract product names and error codes from the message."""
    lower = text.lower()
    entities = []

    # Product / feature mentions
    for product in PRODUCT_ENTITIES:
        if product in lower:
            entities.append(product)

    # Error codes (e.g., "Error CODE-123", "#ERR-404")
    for match in ERROR_CODE_PATTERN.finditer(text):
        code = match.group(1)
        if code.lower() not in ("the", "for", "and", "not"):
            entities.append(f"error:{code}")

    return entities


def _channel_flags(message: dict) -> dict:
    """Build channel-specific context flags."""
    channel = message.get("channel", "")
    flags: dict = {}

    if channel == "email":
        flags["has_thread"] = bool(message.get("thread_id"))
        flags["has_attachments"] = bool(message.get("has_attachments"))
        flags["has_subject"] = bool(message.get("subject"))
    elif channel == "whatsapp":
        body_len = len(message.get("body", ""))
        flags["is_short_message"] = body_len < 50
        flags["message_length"] = body_len
    elif channel == "web_form":
        flags["has_subject"] = bool(message.get("subject"))
        flags["has_metadata"] = bool(message.get("metadata"))

    return flags


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def analyze_message(message: dict) -> dict:
    """Analyze a customer message and return structured analysis.

    Args:
        message: dict matching Message.to_dict() schema
                 (customer_id, channel, body, timestamp, ...)

    Returns:
        dict compatible with AnalysisResult.from_dict()
    """
    channel = message.get("channel", "email")
    body = message.get("body", "")

    # Step 1 — Normalize
    text = _normalize(body, channel)

    # Handle empty / whitespace-only messages
    if not text:
        result = AnalysisResult(
            intent="empty_message",
            sentiment=0.0,
            sentiment_label="neutral",
            urgency="low",
            confidence=1.0,
            entities=[],
            language="en",
            channel_flags=_channel_flags(message),
        )
        return result.to_dict()

    # Step 2 — Language detection
    language = _detect_language(text)

    # Step 3 — Intent classification
    intent, confidence = _classify_intent(text)

    # Step 4 — Sentiment assessment
    sentiment_score, sentiment_label = _assess_sentiment(text)

    # Step 5 — Urgency determination
    urgency = _determine_urgency(text, intent)

    # Step 6 — Entity extraction
    entities = _extract_entities(text)

    # Step 7 — Channel flags
    flags = _channel_flags(message)

    # Step 8 — Message keywords for KB search (content words minus stop words)
    message_keywords = _extract_message_keywords(text)

    # Build validated result through the model
    result = AnalysisResult(
        intent=intent,
        sentiment=sentiment_score,
        sentiment_label=sentiment_label,
        urgency=urgency,
        confidence=confidence,
        entities=entities,
        language=language,
        channel_flags=flags,
    )

    output = result.to_dict()
    output["message_keywords"] = message_keywords
    return output
