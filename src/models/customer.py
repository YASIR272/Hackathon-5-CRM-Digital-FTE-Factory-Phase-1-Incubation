"""Customer model — customer profile persisted in data/customers/."""

from datetime import datetime, timezone

VALID_CHANNELS = ("email", "whatsapp", "web_form")


class Customer:
    """Customer profile with contact history and health signals."""

    def __init__(
        self,
        id: str,
        name: str,
        first_contact: str,
        last_contact: str,
        total_interactions: int,
        open_tickets: list,
        sentiment_trend: list,
        email: str = None,
        phone: str = None,
        preferred_channel: str = None,
        language: str = "en",
        vip: bool = False,
        tags: list = None,
        notes: list = None,
    ):
        if preferred_channel and preferred_channel not in VALID_CHANNELS:
            raise ValueError(f"Invalid channel '{preferred_channel}'")

        self.id = id
        self.name = name
        self.email = email
        self.phone = phone
        self.preferred_channel = preferred_channel
        self.language = language
        self.vip = vip
        self.tags = tags or []
        self.first_contact = first_contact
        self.last_contact = last_contact
        self.total_interactions = total_interactions
        self.open_tickets = open_tickets
        self.sentiment_trend = sentiment_trend
        self.notes = notes or []

    @classmethod
    def new_customer(cls, customer_id: str, name: str,
                     channel: str) -> "Customer":
        """Create a profile for a first-time customer."""
        now = datetime.now(timezone.utc).isoformat()
        return cls(
            id=customer_id,
            name=name,
            first_contact=now,
            last_contact=now,
            total_interactions=0,
            open_tickets=[],
            sentiment_trend=[],
            preferred_channel=channel,
        )

    @classmethod
    def from_dict(cls, data: dict) -> "Customer":
        """Create a Customer from a dictionary."""
        return cls(
            id=data["id"],
            name=data["name"],
            first_contact=data["first_contact"],
            last_contact=data["last_contact"],
            total_interactions=data["total_interactions"],
            open_tickets=data.get("open_tickets", []),
            sentiment_trend=data.get("sentiment_trend", []),
            email=data.get("email"),
            phone=data.get("phone"),
            preferred_channel=data.get("preferred_channel"),
            language=data.get("language", "en"),
            vip=data.get("vip", False),
            tags=data.get("tags", []),
            notes=data.get("notes", []),
        )

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "preferred_channel": self.preferred_channel,
            "language": self.language,
            "vip": self.vip,
            "tags": self.tags,
            "first_contact": self.first_contact,
            "last_contact": self.last_contact,
            "total_interactions": self.total_interactions,
            "open_tickets": self.open_tickets,
            "sentiment_trend": self.sentiment_trend,
            "notes": self.notes,
        }
