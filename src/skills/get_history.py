"""Skill 3 — get_history: retrieve customer history and health signals.

Loads the customer profile, scans for prior tickets, loads conversation
memory, computes health signals, and generates a context summary for
downstream skills.

Input:  customer_id (str)
Output: history dict | None  (None for first-time / unknown customers)
"""

import json
import os
from datetime import datetime, timezone

from src.models.customer import Customer

CUSTOMERS_DIR = os.path.join("data", "customers")
TICKETS_DIR = os.path.join("data", "tickets")
CONVERSATIONS_DIR = os.path.join("data", "conversations")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_history(customer_id: str) -> dict | None:
    """Retrieve customer history and health signals.

    Args:
        customer_id: unique customer identifier

    Returns:
        dict with profile, tickets, health_signals, context_summary
        None if the customer has no profile on file (first-time customer)
    """
    # Step 1 — Load customer profile
    profile = _load_customer_profile(customer_id)
    if profile is None:
        return None

    customer = Customer.from_dict(profile)

    # Step 2 — Retrieve tickets for this customer
    tickets = _find_customer_tickets(customer_id)

    # Step 3 — Load conversation memory
    conversation_summary = _load_conversation_summary(customer_id)

    # Step 4 — Compute health signals
    health_signals = _compute_health_signals(customer, tickets)

    # Step 5 — Build context summary
    context_summary = _build_context_summary(customer, tickets, health_signals)

    # Build open tickets list: prefer scanned ticket dicts, fall back to
    # profile ticket IDs (which may not have corresponding files yet).
    open_from_scan = [
        t for t in tickets if t.get("status") in ("open", "escalated")
    ]
    scanned_ids = {t["id"] for t in open_from_scan}
    profile_only = [
        {"id": tid, "status": "open"}
        for tid in (customer.open_tickets or [])
        if tid not in scanned_ids
    ]

    return {
        "customer_id": customer_id,
        "profile": {
            "name": customer.name,
            "email": customer.email,
            "preferred_channel": customer.preferred_channel,
            "language": customer.language,
            "vip": customer.vip,
            "tags": customer.tags,
            "total_interactions": customer.total_interactions,
        },
        "open_tickets": open_from_scan + profile_only,
        "recent_tickets": tickets[:5],
        "conversation_summary": conversation_summary,
        "health_signals": health_signals,
        "context_summary": context_summary,
    }


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _load_customer_profile(customer_id: str) -> dict | None:
    """Load customer JSON from data/customers/. Returns None if not found."""
    filepath = os.path.join(CUSTOMERS_DIR, f"{customer_id}.json")
    if not os.path.exists(filepath):
        return None
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def _find_customer_tickets(customer_id: str) -> list[dict]:
    """Scan data/tickets/ for all tickets belonging to customer_id.

    Reads every JSON file in the tickets directory and filters by
    customer_id field. Returns list sorted by created_at descending.
    """
    tickets = []

    if not os.path.isdir(TICKETS_DIR):
        return tickets

    for filename in os.listdir(TICKETS_DIR):
        if not filename.endswith(".json"):
            continue
        filepath = os.path.join(TICKETS_DIR, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Handle both single ticket files and arrays (sample-tickets.json)
            if isinstance(data, list):
                for item in data:
                    if item.get("customer_id") == customer_id:
                        tickets.append(item)
            elif isinstance(data, dict):
                if data.get("customer_id") == customer_id:
                    tickets.append(data)
        except (json.JSONDecodeError, OSError):
            continue

    # Sort by created_at descending (most recent first)
    tickets.sort(key=lambda t: t.get("created_at", ""), reverse=True)
    return tickets


def _load_conversation_summary(customer_id: str) -> dict | None:
    """Load conversation memory from data/conversations/{id}/summary.json."""
    filepath = os.path.join(CONVERSATIONS_DIR, customer_id, "summary.json")
    if not os.path.exists(filepath):
        return None
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def _compute_health_signals(customer: Customer,
                            tickets: list[dict]) -> dict:
    """Derive health signals from the customer profile and ticket history."""
    # Open ticket count: use the larger of profile data vs scanned tickets
    open_from_scan = [
        t for t in tickets if t.get("status") in ("open", "escalated")
    ]
    open_from_profile = customer.open_tickets or []
    open_ticket_count = max(len(open_from_scan), len(open_from_profile))

    # Escalation history count
    escalation_count = sum(
        1 for t in tickets
        if t.get("escalation") and t["escalation"].get("should_escalate")
    )

    # Sentiment trend direction
    trend = customer.sentiment_trend
    sentiment_trend = _sentiment_trend_direction(trend)

    # Last contact date
    last_contact = customer.last_contact

    # Repeat contact flag (3+ interactions)
    is_repeat_contact = customer.total_interactions >= 3

    return {
        "open_ticket_count": open_ticket_count,
        "escalation_count": escalation_count,
        "sentiment_trend": sentiment_trend,
        "last_contact": last_contact,
        "is_repeat_contact": is_repeat_contact,
        "vip": customer.vip,
    }


def _sentiment_trend_direction(values: list) -> str:
    """Determine if sentiment is improving, declining, or stable."""
    if len(values) < 2:
        return "stable"

    # Compare average of first half vs second half
    mid = len(values) // 2
    first_half = values[:mid] if mid > 0 else values[:1]
    second_half = values[mid:]

    avg_first = sum(first_half) / len(first_half)
    avg_second = sum(second_half) / len(second_half)

    diff = avg_second - avg_first
    if diff > 0.3:
        return "improving"
    elif diff < -0.3:
        return "declining"
    return "stable"


def _build_context_summary(customer: Customer, tickets: list[dict],
                           health_signals: dict) -> str:
    """Generate a 2-3 sentence natural-language context summary."""
    parts = []

    # Sentence 1: Customer identity
    name = customer.name
    vip_tag = " (VIP)" if customer.vip else ""
    interactions = customer.total_interactions
    parts.append(
        f"Returning customer{vip_tag}: {name} with "
        f"{interactions} prior interaction(s)."
    )

    # Sentence 2: Open tickets and recent activity
    open_count = health_signals["open_ticket_count"]
    if open_count > 0:
        open_tickets = [
            t for t in tickets if t.get("status") in ("open", "escalated")
        ]
        latest = open_tickets[0] if open_tickets else None
        if latest:
            priority = latest.get("priority", "?")
            category = latest.get("category", "unknown")
            parts.append(
                f"Has {open_count} open ticket(s), most recent is "
                f"{priority} ({category})."
            )
        else:
            parts.append(f"Has {open_count} open ticket(s).")
    else:
        parts.append("No open tickets.")

    # Sentence 3: Sentiment trend
    trend = health_signals["sentiment_trend"]
    esc_count = health_signals["escalation_count"]
    if trend == "declining":
        parts.append("Sentiment has been declining over recent interactions.")
    elif trend == "improving":
        parts.append("Sentiment has been improving recently.")

    if esc_count > 0:
        parts.append(f"Escalated {esc_count} time(s) previously.")

    return " ".join(parts)
