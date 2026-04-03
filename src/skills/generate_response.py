"""Skill 6 — generate_response: channel-aware response generation.

Builds a customer-facing response using channel templates (email,
whatsapp, web_form), brand voice guidelines loaded from context/brand-voice.md,
KB results, and escalation state.

Response types:
  - full_resolution:            KB content answers the query
  - partial_with_followup:      some info available, more investigation needed
  - escalation_acknowledgment:  escalated — no resolution attempted
  - honest_unknown:             no KB match, no escalation — admit limitation

Brand voice principles (from context/brand-voice.md):
  1. Always address the customer by name
  2. Always include the ticket reference number
  3. Never fabricate information — only reference verified KB content
  4. Never provide final answers on pricing/refunds/legal/SLA
  5. Acknowledge the customer's issue before jumping to a solution
  6. Provide a clear next step at the end of every response
  7. Be honest about limitations

Input:  input_data dict with channel, analysis_result, kb_results, escalation,
        customer_history, ticket_info, customer_info
Output: dict with response_text, channel, response_type, word_count,
        char_count, length_check, brand_voice_applied
"""

import os
import re

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

VALID_CHANNELS = ("email", "whatsapp", "web_form")

BRAND_VOICE_PATH = os.path.join("context", "brand-voice.md")

# Channel limits — derived from brand-voice.md channel comparison table
CHANNEL_LIMITS = {
    "email":    {"max_words": 500,  "max_chars": None},
    "whatsapp": {"max_words": None, "max_chars": 300},
    "web_form": {"max_words": 300,  "max_chars": None},
}

# Topics where the agent must NOT provide substantive answers (brand voice
# universal rule 4). Escalation path should already handle these, but this
# is a belt-and-suspenders safety net.
RESTRICTED_TOPICS = [
    "pricing", "price", "cost", "refund", "reimbursement", "discount",
    "legal", "lawsuit", "attorney", "lawyer", "sue",
    "cancel my account", "close my account", "terminate my account",
    "sla commitment", "guaranteed uptime",
]

# Dollar-amount pattern for safety stripping
_DOLLAR_PATTERN = re.compile(r"\$\d+(?:\.\d{2})?")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_response(input_data: dict) -> dict:
    """Generate a channel-appropriate customer response.

    Args:
        input_data: dict containing:
            - analysis_result (dict):  from AnalysisResult.to_dict()
            - ticket_info (dict):      from Ticket.to_dict() — must have "id"
            - channel (str):           "email" | "whatsapp" | "web_form"
            - customer_info (dict):    from Customer.to_dict() — optional
            - kb_results (list[dict]): from search_kb() — optional
            - escalation (dict):       from decide_escalation() — optional
            - customer_history (dict): from get_history() — optional

    Returns:
        dict with:
            response_text       — the formatted response string
            channel             — channel used
            response_type       — classification of the response
            word_count          — word count of response_text
            char_count          — character count of response_text
            length_check        — "pass" or "truncated"
            brand_voice_applied — True if brand-voice.md was loaded
    """
    # --- Input validation ---------------------------------------------------
    _validate_input(input_data)

    channel       = input_data["channel"]
    analysis      = input_data.get("analysis_result", {})
    ticket_info   = input_data.get("ticket_info", {})
    customer_info = input_data.get("customer_info", {})
    kb_results    = input_data.get("kb_results", [])
    escalation    = input_data.get("escalation", {})
    history       = input_data.get("customer_history")

    ticket_id     = ticket_info.get("id", "")
    customer_name = customer_info.get("name", "Customer")

    # --- Load brand voice guidelines ----------------------------------------
    brand_voice, bv_loaded = _load_brand_voice()

    # --- Classify response type ---------------------------------------------
    response_type = _classify_response_type(escalation, kb_results, analysis)

    # --- Build channel-agnostic body parts ----------------------------------
    body = _build_body(response_type, analysis, kb_results, escalation,
                       history, customer_name)

    # --- Format into channel template ---------------------------------------
    formatters = {
        "email":    _format_email,
        "whatsapp": _format_whatsapp,
        "web_form": _format_web_form,
    }
    response_text = formatters[channel](
        customer_name, ticket_id, body, response_type, escalation,
    )

    # --- Safety pass: strip restricted content ------------------------------
    response_text = _strip_restricted_content(response_text)

    # --- Enforce channel length limits & smart truncation --------------------
    response_text, was_truncated = _enforce_length(response_text, channel)

    word_count = len(response_text.split())
    char_count = len(response_text)

    return {
        "response_text":       response_text,
        "channel":             channel,
        "response_type":       response_type,
        "word_count":          word_count,
        "char_count":          char_count,
        "length_check":        "truncated" if was_truncated else "pass",
        "brand_voice_applied": bv_loaded,
    }


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def _validate_input(input_data: dict) -> None:
    """Validate input_data structure. Raises ValueError on problems."""
    if not isinstance(input_data, dict):
        raise ValueError("input_data must be a dictionary")

    # Channel is required and must be valid
    channel = input_data.get("channel")
    if not channel:
        raise ValueError("input_data must include a 'channel' key")
    if channel not in VALID_CHANNELS:
        raise ValueError(
            f"Invalid channel '{channel}'. Must be one of {VALID_CHANNELS}"
        )

    # analysis_result should be a dict if present
    analysis = input_data.get("analysis_result")
    if analysis is not None and not isinstance(analysis, dict):
        raise ValueError("analysis_result must be a dict")

    # ticket_info should be a dict if present
    ticket = input_data.get("ticket_info")
    if ticket is not None and not isinstance(ticket, dict):
        raise ValueError("ticket_info must be a dict")

    # kb_results should be a list if present
    kb = input_data.get("kb_results")
    if kb is not None and not isinstance(kb, list):
        raise ValueError("kb_results must be a list")


# ---------------------------------------------------------------------------
# Brand voice loader
# ---------------------------------------------------------------------------

def _load_brand_voice() -> tuple[str, bool]:
    """Load brand-voice.md from context/. Returns (content, success)."""
    try:
        with open(BRAND_VOICE_PATH, "r", encoding="utf-8") as f:
            return f.read(), True
    except (FileNotFoundError, OSError):
        return "", False


# ---------------------------------------------------------------------------
# Response type classification
# ---------------------------------------------------------------------------

def _classify_response_type(escalation: dict, kb_results: list,
                            analysis: dict) -> str:
    """Decide which response template to use."""
    if escalation.get("should_escalate"):
        return "escalation_acknowledgment"

    if analysis.get("intent") == "empty_message":
        return "honest_unknown"

    if kb_results:
        top_score = kb_results[0].get("relevance_score", 0)
        if top_score >= 0.5:
            return "full_resolution"
        return "partial_with_followup"

    return "honest_unknown"


# ---------------------------------------------------------------------------
# Body content builder (channel-agnostic)
# ---------------------------------------------------------------------------

def _build_body(response_type: str, analysis: dict, kb_results: list,
                escalation: dict, history: dict | None,
                name: str) -> dict:
    """Build raw content pieces used by all channel formatters.

    Returns dict with keys:
        acknowledgment, steps, followup, context_note
    """
    intent    = analysis.get("intent", "general_inquiry")
    sentiment = analysis.get("sentiment", 0.0)

    ack          = _build_acknowledgment(intent, sentiment)
    steps        = _extract_steps_from_kb(kb_results) if response_type in (
                       "full_resolution", "partial_with_followup") else []
    followup     = _build_followup(response_type, escalation)
    context_note = _build_context_note(history)

    return {
        "acknowledgment": ack,
        "steps":          steps,
        "followup":       followup,
        "context_note":   context_note,
    }


def _build_acknowledgment(intent: str, sentiment: float) -> str:
    """Create an empathetic opening that acknowledges the customer's issue.

    Brand voice rules applied:
      - Rule 5: Acknowledge the issue before jumping to a solution
      - Empathy boost for negative sentiment (helpful, empathetic tone)
    """
    empathy = None
    if sentiment <= -1.0:
        empathy = "I'm sorry to hear you're experiencing this"
    elif sentiment <= -0.5:
        empathy = "I understand this can be frustrating"

    intent_ack = {
        "question":        "Thank you for your question",
        "bug_report":      "Thank you for reporting this issue",
        "feature_request": "Thank you for your feature suggestion",
        "billing_inquiry": "Thank you for reaching out about your billing",
        "account_issue":   "Thank you for letting us know about your account issue",
        "complaint":       "I appreciate you bringing this to our attention",
        "praise":          "Thank you so much for your kind words",
        "cancellation":    "Thank you for reaching out",
        "general_inquiry": "Thank you for contacting CloudSync Support",
        "empty_message":   "Thank you for reaching out",
    }
    ack = intent_ack.get(intent, "Thank you for contacting CloudSync Support")

    if empathy:
        return f"{empathy}. {ack}."
    return f"{ack}."


def _build_context_note(history: dict | None) -> str:
    """Optional note for returning customers (brand voice: customer-first)."""
    if not history:
        return ""
    total = history.get("total_interactions", 0)
    if total > 0:
        return (
            "I can see you've contacted us before, and I want to make "
            "sure we get this resolved for you."
        )
    return ""


def _build_followup(response_type: str, escalation: dict) -> str:
    """Generate the next-step / follow-up line.

    Brand voice rule 6: provide a clear next step at the end of every response.
    """
    if response_type == "escalation_acknowledgment":
        team = escalation.get("routing_team", "support")
        team_display = team.replace("_", " ").title()
        return (
            f"A specialist from our {team_display} team will be in touch "
            f"with you shortly to assist further."
        )

    if response_type == "full_resolution":
        return (
            "If you continue to experience any issues, please don't "
            "hesitate to reach out and we'll investigate further."
        )

    if response_type == "partial_with_followup":
        return (
            "I've shared what I have so far. A member of our team will "
            "follow up with additional details if needed."
        )

    # honest_unknown — brand voice rule 7: be honest about limitations
    return (
        "I wasn't able to find a specific answer for your query, but "
        "I've created a ticket so our team can look into this and get "
        "back to you."
    )


# ---------------------------------------------------------------------------
# KB step extraction
# ---------------------------------------------------------------------------

_NUMBERED_STEP_RE = re.compile(r"^\s*\d+[\.\)]\s+(.+)$", re.MULTILINE)


def _extract_steps_from_kb(kb_results: list) -> list[str]:
    """Pull actionable steps from KB snippets.

    Brand voice rule 3: never fabricate — only reference verified KB content.
    """
    steps = []
    seen: set[str] = set()

    for result in kb_results:
        snippet = result.get("snippet", "")
        if not snippet:
            continue

        extracted = _NUMBERED_STEP_RE.findall(snippet)
        if extracted:
            for step in extracted:
                step = step.strip()
                if len(step) > 10 and step not in seen:
                    seen.add(step)
                    steps.append(step)
        else:
            heading = result.get("section", "Information")
            summary = _condense_snippet(snippet)
            if summary and summary not in seen:
                seen.add(summary)
                steps.append(f"{heading}: {summary}")

    return steps[:6]


def _condense_snippet(text: str) -> str:
    """Return first meaningful sentence from a snippet."""
    text = text.replace("**", "").replace("*", "").strip()
    for line in text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#") or len(line) < 15:
            continue
        if len(line) > 200:
            return line[:197] + "..."
        return line
    return ""


# ---------------------------------------------------------------------------
# Channel formatters
# ---------------------------------------------------------------------------

def _format_email(name: str, ticket_id: str, body: dict,
                  response_type: str, escalation: dict) -> str:
    """Format response as a formal email.

    Brand voice email rules:
      - Greeting: "Dear [Name],"
      - Opening: acknowledge the inquiry
      - Body: full sentences, numbered steps for instructions
      - Ticket ref: "Reference: TICKET-..." on its own line near the end
      - Sign-off: "Best regards," + "CloudSync Support"
      - Emoji: Never
    """
    lines: list[str] = []

    # Greeting
    lines.append(f"Dear {name},")
    lines.append("")

    # Opening — brand voice: "Thank you for reaching out..."
    if response_type == "escalation_acknowledgment":
        lines.append(
            "Thank you for reaching out to CloudSync Support. "
            "I've reviewed your inquiry and want to make sure you "
            "receive the best possible assistance."
        )
    else:
        lines.append(
            f"Thank you for contacting CloudSync Support. "
            f"{body['acknowledgment']}"
        )
    lines.append("")

    # Context note for returning customers
    if body["context_note"]:
        lines.append(body["context_note"])
        lines.append("")

    # Resolution content
    if response_type == "escalation_acknowledgment":
        lines.append(
            "I've created a support ticket and a specialist from our "
            f"{_team_display(escalation)} team will be in touch with "
            "you shortly."
        )
    elif body["steps"]:
        lines.append("Here's what I found that should help:")
        lines.append("")
        for i, step in enumerate(body["steps"], 1):
            lines.append(f"{i}. {step}")
        lines.append("")
        lines.append(body["followup"])
    else:
        lines.append(body["followup"])
    lines.append("")

    # Ticket reference — brand voice: on its own line near the end
    if ticket_id:
        lines.append(f"Reference: {ticket_id}")
        lines.append("")

    # Sign-off
    lines.append("Best regards,")
    lines.append("CloudSync Support")

    return "\n".join(lines)


def _format_whatsapp(name: str, ticket_id: str, body: dict,
                     response_type: str, escalation: dict) -> str:
    """Format response as a concise WhatsApp message.

    Brand voice WhatsApp rules:
      - Greeting: "Hi [Name]!" or "Hey [Name]!"
      - Body: short sentences, arrow separators for steps
      - Ticket ref: "#TICKET-..." compact inline
      - Sign-off: none or very brief
      - Emoji: appropriate and brief (one or two max)
    """
    parts: list[str] = []

    # Greeting with wave emoji
    parts.append(f"Hi {name}! \U0001f44b")
    parts.append("")

    if response_type == "escalation_acknowledgment":
        parts.append(
            "I've noted your request and created a ticket. "
            f"A specialist will reach out to you soon to help."
        )
    elif body["steps"]:
        short_steps = [_shorten_step(s) for s in body["steps"][:4]]
        parts.append(" \u2192 ".join(short_steps))
        parts.append("")
        parts.append("Let me know if you need anything else!")
    else:
        # honest_unknown
        parts.append(body["followup"])

    # Ticket reference — compact inline
    if ticket_id:
        parts.append(f"#{ticket_id}")

    return "\n".join(parts)


def _format_web_form(name: str, ticket_id: str, body: dict,
                     response_type: str, escalation: dict) -> str:
    """Format response as a structured web form reply.

    Brand voice web form rules:
      - Greeting: "Hello [Name],"
      - Ticket ref upfront: "Your ticket: TICKET-..." right after greeting
      - Body: numbered steps with section headers if needed
      - Dedicated "Next steps:" section at the bottom
      - Sign-off: "Thank you," + "Customer Success Team"
      - Emoji: Never
    """
    lines: list[str] = []

    # Greeting
    lines.append(f"Hello {name},")
    lines.append("")

    # Ticket reference upfront — brand voice: right after greeting
    if ticket_id:
        lines.append(f"Your ticket: {ticket_id}")
        lines.append("")

    # Opening acknowledgment
    if response_type == "escalation_acknowledgment":
        lines.append(
            "Thank you for contacting us. Your request has been received "
            "and requires specialized attention."
        )
    else:
        lines.append(
            f"Thank you for submitting your request. "
            f"{body['acknowledgment']}"
        )
    lines.append("")

    # Context note for returning customers
    if body["context_note"]:
        lines.append(body["context_note"])
        lines.append("")

    # Resolution content
    if response_type == "escalation_acknowledgment":
        lines.append(
            f"A member of our {_team_display(escalation)} team will "
            "follow up with you directly."
        )
        lines.append("")
    elif body["steps"]:
        lines.append("Here's what we recommend:")
        lines.append("")
        for i, step in enumerate(body["steps"], 1):
            lines.append(f"{i}. {step}")
        lines.append("")
        # Next steps section after resolution steps
        lines.append("Next steps:")
        lines.append(body["followup"])
        lines.append("")
    else:
        # honest_unknown / partial_with_followup without steps —
        # followup IS the next step, so put it in the section only
        lines.append("Next steps:")
        lines.append(body["followup"])
        lines.append("")

    # Sign-off
    lines.append("Thank you,")
    lines.append("Customer Success Team")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _team_display(escalation: dict) -> str:
    """Human-readable team name from escalation dict."""
    team = escalation.get("routing_team", "Support")
    return team.replace("_", " ").title()


def _shorten_step(step: str) -> str:
    """Shorten a step for WhatsApp arrow-separated format.

    Strips "SectionName: " prefixes and caps at 60 chars.
    """
    if ": " in step:
        _, _, step = step.partition(": ")
    step = step.strip()
    if len(step) > 60:
        step = step[:57] + "..."
    return step


def _strip_restricted_content(response: str) -> str:
    """Safety pass — ensure no restricted-topic dollar amounts leaked.

    Brand voice rule 4: never provide final answers on pricing/refunds/legal.
    The escalation path should already prevent this, but this is a
    belt-and-suspenders check.
    """
    return _DOLLAR_PATTERN.sub("[amount removed]", response)


def _enforce_length(text: str, channel: str) -> tuple[str, bool]:
    """Enforce channel length limits with smart truncation.

    Returns (text, was_truncated).
    WhatsApp: max 300 characters — truncate at last word boundary.
    Email:    max 500 words — truncate at last sentence boundary.
    Web Form: max 300 words — truncate at last sentence boundary.
    """
    limits = CHANNEL_LIMITS.get(channel, {})
    max_chars = limits.get("max_chars")
    max_words = limits.get("max_words")

    # Character limit (WhatsApp)
    if max_chars and len(text) > max_chars:
        return _truncate_by_chars(text, max_chars, channel), True

    # Word limit (email, web_form)
    if max_words and len(text.split()) > max_words:
        return _truncate_by_words(text, max_words, channel), True

    return text, False


def _truncate_by_chars(text: str, limit: int, channel: str) -> str:
    """Truncate text to character limit at a word boundary.

    Preserves the ticket reference line if present.
    """
    # Find ticket reference to preserve it
    ticket_ref = ""
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped.startswith("#TICKET-") or stripped.startswith("#{"):
            ticket_ref = stripped
            break

    # If the ticket ref alone takes too much space, just hard-truncate
    overhead = len(ticket_ref) + 1 if ticket_ref else 0
    budget = limit - overhead

    if budget < 50:
        return text[:limit]

    # Truncate body at word boundary
    body = text
    if ticket_ref:
        body = text.replace(ticket_ref, "").strip()

    if len(body) > budget:
        truncated = body[:budget]
        last_space = truncated.rfind(" ")
        if last_space > budget * 0.6:
            truncated = truncated[:last_space]
        body = truncated.rstrip(".,!? ")

    if ticket_ref:
        return f"{body}\n{ticket_ref}"
    return body


def _truncate_by_words(text: str, limit: int, channel: str) -> str:
    """Truncate text to word limit at a sentence boundary.

    Preserves the sign-off block (last 2-3 lines).
    """
    lines = text.split("\n")

    # Identify sign-off block to preserve (last lines starting from
    # "Best regards," / "Thank you," / "CloudSync Support" etc.)
    signoff_markers = (
        "best regards", "cloudSync support", "customer success team",
        "thank you,",
    )
    signoff_start = len(lines)
    for i in range(len(lines) - 1, max(len(lines) - 5, -1), -1):
        if lines[i].strip().lower().rstrip(",") in [m.rstrip(",") for m in signoff_markers]:
            signoff_start = i
        elif lines[i].strip() == "":
            continue
        else:
            break

    signoff_block = lines[signoff_start:]
    body_lines = lines[:signoff_start]
    body_text = "\n".join(body_lines)

    words = body_text.split()
    signoff_words = "\n".join(signoff_block).split()
    body_word_budget = limit - len(signoff_words)

    if body_word_budget < 20:
        return text

    if len(words) > body_word_budget:
        trimmed = " ".join(words[:body_word_budget])
        # Cut at last sentence boundary
        for end_char in (".", "!", "?"):
            pos = trimmed.rfind(end_char)
            if pos > len(trimmed) * 0.6:
                trimmed = trimmed[:pos + 1]
                break
        return trimmed + "\n\n" + "\n".join(signoff_block)

    return text
