"""AnalysisResult model — output of the analyze_message skill."""

VALID_INTENTS = (
    "question",
    "bug_report",
    "feature_request",
    "billing_inquiry",
    "account_issue",
    "complaint",
    "praise",
    "cancellation",
    "general_inquiry",
    "empty_message",
)

VALID_SENTIMENT_LABELS = (
    "very_negative",
    "negative",
    "neutral",
    "positive",
    "very_positive",
)

VALID_URGENCY_LEVELS = ("critical", "high", "medium", "low")


class AnalysisResult:
    """Structured result of message analysis."""

    def __init__(
        self,
        intent: str,
        sentiment: float,
        sentiment_label: str,
        urgency: str,
        confidence: float,
        entities: list,
        language: str,
        channel_flags: dict = None,
    ):
        if intent not in VALID_INTENTS:
            raise ValueError(
                f"Invalid intent '{intent}'. Must be one of {VALID_INTENTS}"
            )
        if sentiment_label not in VALID_SENTIMENT_LABELS:
            raise ValueError(
                f"Invalid sentiment_label '{sentiment_label}'. "
                f"Must be one of {VALID_SENTIMENT_LABELS}"
            )
        if urgency not in VALID_URGENCY_LEVELS:
            raise ValueError(
                f"Invalid urgency '{urgency}'. "
                f"Must be one of {VALID_URGENCY_LEVELS}"
            )
        if not -2.0 <= sentiment <= 2.0:
            raise ValueError(
                f"Sentiment {sentiment} out of range. Must be -2.0 to 2.0"
            )
        if not 0.0 <= confidence <= 1.0:
            raise ValueError(
                f"Confidence {confidence} out of range. Must be 0.0 to 1.0"
            )

        self.intent = intent
        self.sentiment = sentiment
        self.sentiment_label = sentiment_label
        self.urgency = urgency
        self.confidence = confidence
        self.entities = entities
        self.language = language
        self.channel_flags = channel_flags or {}

    @classmethod
    def from_dict(cls, data: dict) -> "AnalysisResult":
        """Create an AnalysisResult from a dictionary."""
        return cls(
            intent=data["intent"],
            sentiment=data["sentiment"],
            sentiment_label=data["sentiment_label"],
            urgency=data["urgency"],
            confidence=data["confidence"],
            entities=data.get("entities", []),
            language=data.get("language", "en"),
            channel_flags=data.get("channel_flags", {}),
        )

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "intent": self.intent,
            "sentiment": self.sentiment,
            "sentiment_label": self.sentiment_label,
            "urgency": self.urgency,
            "confidence": self.confidence,
            "entities": self.entities,
            "language": self.language,
            "channel_flags": self.channel_flags,
        }
