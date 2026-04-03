"""Skill 2 — create_ticket: create and persist a support ticket.

Every customer interaction MUST generate a ticket before any response is
sent.  This skill runs immediately after analyze_message and persists the
ticket as JSON in data/tickets/{ticket_id}.json.

Input:  message dict, analysis dict
Output: ticket dict (compatible with Ticket.from_dict())
"""

import json
import os
from datetime import datetime, timezone

from src.models.ticket import Ticket

# ---------------------------------------------------------------------------
# Intent → category mapping (from agent skill definition)
# ---------------------------------------------------------------------------

INTENT_TO_CATEGORY = {
    "question": "support/how-to",
    "bug_report": "support/bug",
    "feature_request": "product/feature",
    "billing_inquiry": "billing/inquiry",
    "account_issue": "support/account",
    "complaint": "support/complaint",
    "praise": "feedback/positive",
    "cancellation": "retention/cancellation",
    "general_inquiry": "support/general",
    "empty_message": "support/general",
}

TICKETS_DIR = os.path.join("data", "tickets")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_ticket(message: dict, analysis: dict) -> dict:
    """Create a support ticket, persist it to disk, and return its dict.

    Args:
        message:  dict matching Message.to_dict() schema
        analysis: dict matching AnalysisResult.to_dict() schema

    Returns:
        dict matching Ticket.to_dict() schema (with audit trail entry)

    Raises:
        RuntimeError: if ticket ID generation fails after retries
        OSError: if the ticket file cannot be written
    """
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    # --- Generate unique ticket ID with filesystem collision check ---
    ticket_id = _generate_unique_id(max_retries=3)

    # --- Map analysis fields to ticket fields ---
    urgency = analysis.get("urgency", "medium")
    intent = analysis.get("intent", "general_inquiry")

    priority = Ticket.priority_from_urgency(urgency)
    category = INTENT_TO_CATEGORY.get(intent, "support/general")

    # --- Build Ticket object ---
    ticket = Ticket(
        id=ticket_id,
        customer_id=message.get("customer_id", "unknown"),
        channel=message.get("channel", "email"),
        priority=priority,
        category=category,
        status="open",
        message=message,
        analysis=analysis,
        created_at=now_iso,
        updated_at=now_iso,
    )

    # Add initial audit trail entry
    ticket.add_audit_entry(
        action="ticket_created",
        actor="ai",
        details=f"Auto-created from {message.get('channel', 'unknown')} message",
    )

    # --- Persist to filesystem ---
    ticket_dict = ticket.to_dict()
    _persist_ticket(ticket_id, ticket_dict)

    return ticket_dict


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _generate_unique_id(max_retries: int = 3) -> str:
    """Generate a ticket ID that does not collide with existing files."""
    os.makedirs(TICKETS_DIR, exist_ok=True)

    for attempt in range(max_retries):
        ticket_id = Ticket.generate_id()
        filepath = os.path.join(TICKETS_DIR, f"{ticket_id}.json")
        if not os.path.exists(filepath):
            return ticket_id

    raise RuntimeError(
        f"Failed to generate unique ticket ID after {max_retries} attempts"
    )


def _persist_ticket(ticket_id: str, ticket_dict: dict) -> str:
    """Write ticket JSON to data/tickets/{ticket_id}.json.

    Returns the absolute path of the written file.
    """
    os.makedirs(TICKETS_DIR, exist_ok=True)
    filepath = os.path.join(TICKETS_DIR, f"{ticket_id}.json")

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(ticket_dict, f, indent=2, ensure_ascii=False)

    return os.path.abspath(filepath)
