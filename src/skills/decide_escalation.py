"""Skill 5 — decide_escalation: rule-based escalation decision engine.

Evaluates whether a customer interaction should be escalated to a human
agent using a 3-tier system:
  Tier 1: 7 mandatory rules (short-circuit on first match)
  Tier 2: Confidence threshold (<0.6)
  Tier 3: Customer health signals (2+ flags → escalate)

Input:  analysis dict, history dict | None, ticket dict
Output: escalation decision dict
"""

import re

# ---------------------------------------------------------------------------
# Tier 1: Mandatory escalation rules — checked in order
# ---------------------------------------------------------------------------

LEGAL_KEYWORDS = [
    "lawyer", "attorney", "legal action", "lawsuit", "court",
    "regulatory", "compliance violation", "gdpr", "data breach",
]
# Short words that need word-boundary matching to avoid false positives
# (e.g., "sue" inside "issue")
LEGAL_KEYWORD_PATTERNS = [
    re.compile(r"\bsue\b", re.IGNORECASE),
]

SAFETY_KEYWORDS = [
    "hurt myself", "self-harm", "suicide", "end it all",
    "no reason to live", "kill myself",
]

HUMAN_REQUEST_KEYWORDS = [
    "speak to a person", "talk to a human", "real person", "agent",
    "representative", "manager", "supervisor",
    "don't want to talk to a bot", "i want a human",
]

BILLING_DISPUTE_KEYWORDS = [
    "charged incorrectly", "wrong amount", "overcharged",
    "unauthorized charge", "didn't authorize", "double charged",
    "billing error", "billing dispute", "never authorized",
    "want it reversed", "charge on my credit card",
]

DOLLAR_PATTERN = re.compile(r"\$\d+")


# ---------------------------------------------------------------------------
# Tier 1 rule functions — each returns (matched: bool, detail: str)
# ---------------------------------------------------------------------------

def _rule_1_cancellation(analysis: dict, _msg_body: str,
                         _history: dict | None) -> tuple[bool, str]:
    """ESC-001: Cancellation intent → retention."""
    if analysis.get("intent") == "cancellation":
        return True, "Customer requested cancellation"
    return False, ""


def _rule_2_critical_urgency(analysis: dict, _msg_body: str,
                             _history: dict | None) -> tuple[bool, str]:
    """ESC-002: Critical urgency → customer_success."""
    if analysis.get("urgency") == "critical":
        return True, "Critical urgency detected"
    return False, ""


def _rule_3_very_negative_repeat(analysis: dict, _msg_body: str,
                                 history: dict | None) -> tuple[bool, str]:
    """ESC-003: Very negative sentiment + repeat contact → customer_success."""
    sentiment = analysis.get("sentiment", 0.0)
    is_repeat = False
    if history:
        is_repeat = history.get("health_signals", {}).get(
            "is_repeat_contact", False
        )
    if sentiment <= -1.5 and is_repeat:
        return True, "Very negative sentiment with repeat contact"
    return False, ""


def _rule_4_legal(analysis: dict, msg_body: str,
                  _history: dict | None) -> tuple[bool, str]:
    """ESC-004: Legal threats → management."""
    lower = msg_body.lower()
    for kw in LEGAL_KEYWORDS:
        if kw in lower:
            return True, f"Legal keyword detected: '{kw}'"
    for pattern in LEGAL_KEYWORD_PATTERNS:
        if pattern.search(msg_body):
            return True, f"Legal keyword detected: '{pattern.pattern}'"
    return False, ""


def _rule_5_safety(analysis: dict, msg_body: str,
                   _history: dict | None) -> tuple[bool, str]:
    """ESC-005: Safety concerns → management."""
    lower = msg_body.lower()
    for kw in SAFETY_KEYWORDS:
        if kw in lower:
            return True, f"Safety concern detected: '{kw}'"
    return False, ""


def _rule_6_human_request(analysis: dict, msg_body: str,
                          _history: dict | None) -> tuple[bool, str]:
    """ESC-006: Customer explicitly requests human → general_support."""
    lower = msg_body.lower()
    for kw in HUMAN_REQUEST_KEYWORDS:
        if kw in lower:
            return True, f"Customer requested human agent: '{kw}'"
    return False, ""


def _rule_7_billing_dispute(analysis: dict, msg_body: str,
                            _history: dict | None) -> tuple[bool, str]:
    """ESC-007: Billing dispute with amount → billing."""
    lower = msg_body.lower()
    has_dispute = any(kw in lower for kw in BILLING_DISPUTE_KEYWORDS)
    has_amount = bool(DOLLAR_PATTERN.search(msg_body))
    if has_dispute and has_amount:
        return True, "Billing dispute with specific amount"
    # Also trigger on billing_inquiry + very negative
    if (analysis.get("intent") == "billing_inquiry"
            and any(kw in lower for kw in BILLING_DISPUTE_KEYWORDS)):
        return True, "Billing dispute detected"
    return False, ""


# Rule table: (rule_id, function, risk_level, routing_team)
MANDATORY_RULES = [
    ("ESC-001", _rule_1_cancellation, "high", "retention"),
    ("ESC-002", _rule_2_critical_urgency, "critical", "customer_success"),
    ("ESC-003", _rule_3_very_negative_repeat, "high", "customer_success"),
    ("ESC-004", _rule_4_legal, "critical", "management"),
    ("ESC-005", _rule_5_safety, "critical", "management"),
    ("ESC-006", _rule_6_human_request, "medium", "general_support"),
    ("ESC-007", _rule_7_billing_dispute, "high", "billing"),
]

# ---------------------------------------------------------------------------
# Intent → team routing (for non-mandatory escalations)
# ---------------------------------------------------------------------------

INTENT_TEAM_MAP = {
    "billing_inquiry": "billing",
    "bug_report": "technical",
    "cancellation": "retention",
    "account_issue": "technical",
    "complaint": "customer_success",
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def decide_escalation(analysis: dict, history: dict | None,
                      ticket: dict) -> dict:
    """Evaluate whether the interaction should be escalated.

    Args:
        analysis: dict from AnalysisResult.to_dict()
        history:  dict from get_history() or None (first-time customer)
        ticket:   dict from Ticket.to_dict()

    Returns:
        Escalation decision dict with:
          should_escalate, reason, risk_level, routing_team,
          mandatory_rule_triggered, confidence_below_threshold,
          customer_health_flags
    """
    # Extract message body from ticket for keyword checks
    msg_body = ""
    msg_data = ticket.get("message", {})
    if isinstance(msg_data, dict):
        msg_body = msg_data.get("body", "")
    elif isinstance(msg_data, str):
        msg_body = msg_data

    # --- Tier 1: Mandatory rules (short-circuit on first match) ---
    for rule_id, rule_fn, risk_level, team in MANDATORY_RULES:
        matched, detail = rule_fn(analysis, msg_body, history)
        if matched:
            return _build_decision(
                should_escalate=True,
                reason=detail,
                risk_level=risk_level,
                routing_team=team,
                mandatory_rule_triggered=rule_id,
                confidence_below_threshold=False,
                customer_health_flags=[],
            )

    # --- Tier 2: Confidence threshold ---
    confidence = analysis.get("confidence", 0.0)
    if confidence < 0.6:
        intent = analysis.get("intent", "")
        team = INTENT_TEAM_MAP.get(intent, "general_support")
        return _build_decision(
            should_escalate=True,
            reason="low_confidence",
            risk_level="medium",
            routing_team=team,
            mandatory_rule_triggered=None,
            confidence_below_threshold=True,
            customer_health_flags=[],
        )

    # --- Tier 3: Customer health signals ---
    health_flags = _check_health_signals(history)
    if len(health_flags) >= 2:
        return _build_decision(
            should_escalate=True,
            reason="customer_health",
            risk_level="high",
            routing_team="customer_success",
            mandatory_rule_triggered=None,
            confidence_below_threshold=False,
            customer_health_flags=health_flags,
        )

    # --- No escalation needed ---
    return _build_decision(
        should_escalate=False,
        reason="ai_can_handle",
        risk_level="low",
        routing_team=None,
        mandatory_rule_triggered=None,
        confidence_below_threshold=False,
        customer_health_flags=health_flags,
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _check_health_signals(history: dict | None) -> list[str]:
    """Evaluate customer health signals from history. Returns flag list."""
    if not history:
        return []

    flags = []
    hs = history.get("health_signals", {})

    # 3+ open tickets
    if hs.get("open_ticket_count", 0) >= 3:
        flags.append("high_open_tickets")

    # Declining sentiment trend
    if hs.get("sentiment_trend") == "declining":
        flags.append("declining_sentiment")

    # Prior escalation
    if hs.get("escalation_count", 0) >= 1:
        flags.append("recent_escalation")

    # VIP customer
    if hs.get("vip", False):
        flags.append("vip_customer")

    return flags


def _build_decision(
    should_escalate: bool,
    reason: str,
    risk_level: str,
    routing_team: str | None,
    mandatory_rule_triggered: str | None,
    confidence_below_threshold: bool,
    customer_health_flags: list[str],
) -> dict:
    """Build the standard escalation decision dict."""
    return {
        "should_escalate": should_escalate,
        "reason": reason,
        "risk_level": risk_level,
        "routing_team": routing_team,
        "mandatory_rule_triggered": mandatory_rule_triggered,
        "confidence_below_threshold": confidence_below_threshold,
        "customer_health_flags": customer_health_flags,
    }
