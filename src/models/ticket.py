"""Ticket model — created for every customer interaction."""

import random
import string
from datetime import datetime, timezone

VALID_CHANNELS = ("email", "whatsapp", "web_form")
VALID_PRIORITIES = ("P1", "P2", "P3", "P4")
VALID_STATUSES = ("open", "escalated", "resolved", "closed")

URGENCY_TO_PRIORITY = {
    "critical": "P1",
    "high": "P2",
    "medium": "P3",
    "low": "P4",
}


class Ticket:
    """Support ticket created for every customer interaction."""

    def __init__(
        self,
        id: str,
        customer_id: str,
        channel: str,
        priority: str,
        category: str,
        status: str,
        message: dict,
        analysis: dict,
        created_at: str,
        updated_at: str,
        audit_trail: list = None,
        escalation: dict = None,
        response: str = None,
    ):
        if channel not in VALID_CHANNELS:
            raise ValueError(f"Invalid channel '{channel}'")
        if priority not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority '{priority}'")
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{status}'")

        self.id = id
        self.customer_id = customer_id
        self.channel = channel
        self.priority = priority
        self.category = category
        self.status = status
        self.message = message
        self.analysis = analysis
        self.escalation = escalation
        self.response = response
        self.created_at = created_at
        self.updated_at = updated_at
        self.audit_trail = audit_trail or []

    @staticmethod
    def generate_id(max_retries: int = 3) -> str:
        """Generate a unique ticket ID: TICKET-YYYYMMDD-HHmmss-XXXX.

        Retries with a new random suffix on collision (up to max_retries).
        """
        now = datetime.now(timezone.utc)
        date_part = now.strftime("%Y%m%d")
        time_part = now.strftime("%H%M%S")
        for _ in range(max_retries):
            suffix = "".join(
                random.choices(string.ascii_uppercase + string.digits, k=4)
            )
            ticket_id = f"TICKET-{date_part}-{time_part}-{suffix}"
            return ticket_id
        raise RuntimeError("Failed to generate unique ticket ID")

    @staticmethod
    def priority_from_urgency(urgency: str) -> str:
        """Map urgency level to ticket priority."""
        return URGENCY_TO_PRIORITY.get(urgency, "P3")

    @classmethod
    def from_dict(cls, data: dict) -> "Ticket":
        """Create a Ticket from a dictionary."""
        return cls(
            id=data["id"],
            customer_id=data["customer_id"],
            channel=data["channel"],
            priority=data["priority"],
            category=data["category"],
            status=data["status"],
            message=data["message"],
            analysis=data["analysis"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            audit_trail=data.get("audit_trail", []),
            escalation=data.get("escalation"),
            response=data.get("response"),
        )

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "channel": self.channel,
            "priority": self.priority,
            "category": self.category,
            "status": self.status,
            "message": self.message,
            "analysis": self.analysis,
            "escalation": self.escalation,
            "response": self.response,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "audit_trail": self.audit_trail,
        }

    def add_audit_entry(self, action: str, actor: str = "ai",
                        details: str = None):
        """Append an entry to the audit trail."""
        entry = {
            "action": action,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "actor": actor,
        }
        if details:
            entry["details"] = details
        self.audit_trail.append(entry)
