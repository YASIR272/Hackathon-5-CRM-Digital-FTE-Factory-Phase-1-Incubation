"""InteractionLog model — audit record for each pipeline execution."""

VALID_CHANNELS = ("email", "whatsapp", "web_form")
VALID_OUTCOMES = ("ai_resolved", "escalated", "partial", "failed")
VALID_STAGE_STATUSES = ("success", "failed", "skipped")

PIPELINE_VERSION = "incubation-1.0"

STAGE_NAMES = (
    "analyze",
    "create_ticket",
    "get_history",
    "search_kb",
    "decide_escalation",
    "generate_response",
    "log_interaction",
    "update_memory",
)


def make_stage_result(status: str = "success", duration_ms: int = 0,
                      output_summary: str = "") -> dict:
    """Create a StageResult dict."""
    if status not in VALID_STAGE_STATUSES:
        raise ValueError(f"Invalid stage status '{status}'")
    return {
        "status": status,
        "duration_ms": duration_ms,
        "output_summary": output_summary,
    }


class InteractionLog:
    """Audit record for a single pipeline execution."""

    def __init__(
        self,
        id: str,
        timestamp: str,
        customer_id: str,
        channel: str,
        ticket_id: str,
        stages: dict,
        outcome: str,
        total_duration_ms: int,
        pipeline_version: str = PIPELINE_VERSION,
        errors: list = None,
    ):
        if channel not in VALID_CHANNELS:
            raise ValueError(f"Invalid channel '{channel}'")
        if outcome not in VALID_OUTCOMES:
            raise ValueError(f"Invalid outcome '{outcome}'")

        self.id = id
        self.timestamp = timestamp
        self.customer_id = customer_id
        self.channel = channel
        self.ticket_id = ticket_id
        self.pipeline_version = pipeline_version
        self.stages = stages
        self.outcome = outcome
        self.total_duration_ms = total_duration_ms
        self.errors = errors or []

    @classmethod
    def from_dict(cls, data: dict) -> "InteractionLog":
        """Create an InteractionLog from a dictionary."""
        return cls(
            id=data["id"],
            timestamp=data["timestamp"],
            customer_id=data["customer_id"],
            channel=data["channel"],
            ticket_id=data["ticket_id"],
            stages=data.get("stages", {}),
            outcome=data["outcome"],
            total_duration_ms=data.get("total_duration_ms", 0),
            pipeline_version=data.get("pipeline_version", PIPELINE_VERSION),
            errors=data.get("errors", []),
        )

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "customer_id": self.customer_id,
            "channel": self.channel,
            "ticket_id": self.ticket_id,
            "pipeline_version": self.pipeline_version,
            "stages": self.stages,
            "outcome": self.outcome,
            "total_duration_ms": self.total_duration_ms,
            "errors": self.errors,
        }
