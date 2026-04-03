"""Message model — input to the pipeline."""

VALID_CHANNELS = ("email", "whatsapp", "web_form")


class Message:
    """Represents a customer message from any channel."""

    def __init__(
        self,
        customer_id: str,
        channel: str,
        body: str,
        timestamp: str,
        subject: str = None,
        thread_id: str = None,
        has_attachments: bool = False,
        metadata: dict = None,
    ):
        if channel not in VALID_CHANNELS:
            raise ValueError(
                f"Invalid channel '{channel}'. Must be one of {VALID_CHANNELS}"
            )
        self.customer_id = customer_id
        self.channel = channel
        self.body = body
        self.subject = subject
        self.timestamp = timestamp
        self.thread_id = thread_id
        self.has_attachments = has_attachments
        self.metadata = metadata or {}

    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        """Create a Message from a dictionary."""
        return cls(
            customer_id=data["customer_id"],
            channel=data["channel"],
            body=data["body"],
            timestamp=data["timestamp"],
            subject=data.get("subject"),
            thread_id=data.get("thread_id"),
            has_attachments=data.get("has_attachments", False),
            metadata=data.get("metadata", {}),
        )

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "customer_id": self.customer_id,
            "channel": self.channel,
            "body": self.body,
            "subject": self.subject,
            "timestamp": self.timestamp,
            "thread_id": self.thread_id,
            "has_attachments": self.has_attachments,
            "metadata": self.metadata,
        }
