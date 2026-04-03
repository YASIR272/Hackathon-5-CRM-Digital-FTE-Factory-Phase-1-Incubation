"""Skill 8 — update_memory: cross-channel customer memory management.

Maintains persistent memory for each customer with two tiers:
  Short-term: last 10 interactions (full detail, rolling window)
  Long-term:  aggregated summary (topics, issues, sentiment, entities)

Also maintains a customer profile derived from interaction patterns
(preferred channels, tone preference, engagement level, concerns).

Storage: data/memory/{customer_id}_memory.json

Memory structure:
    customer_id         — owner identifier
    created_at          — ISO timestamp of first interaction
    last_updated        — ISO timestamp of most recent update
    interaction_count   — total interactions across all channels
    recent_interactions — list of last 10 interaction records
    long_term_summary   — aggregated intelligence
        main_topics         — list of discussed topics (pruned at 50)
        open_issues         — list of {issue, channel, ticket_id, created_at}
        resolved_issues     — list of {issue, resolved_at}
        sentiment_trend     — list of last 20 {timestamp, score, channel}
        overall_sentiment   — weighted average of last 10 scores
        key_entities        — dict of entity → frequency count
        summary_text        — 2-3 sentence natural language summary
    customer_profile    — behavioral patterns
        preferred_channels  — list of channels used, most-used first
        tone_preference     — "professional" | "casual" | "neutral"
        engagement_level    — "high" | "medium" | "low"
        common_concerns     — list of recurring topic categories
        communication_style — "supportive" | "collaborative" | "neutral"
        channels_used       — dict of channel → interaction count

Input:  interaction_data dict (see docstring for shape)
Output: dict with customer_id, status, interaction_count, memory_path
"""

import json
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MEMORY_DIR = Path("data") / "memory"

VALID_CHANNELS = ("email", "whatsapp", "web_form")

MAX_RECENT_INTERACTIONS = 10
MAX_SENTIMENT_TREND = 20
MAX_TOPICS = 50
MAX_COMMON_CONCERNS = 30

# Jaccard similarity threshold for duplicate issue detection
ISSUE_SIMILARITY_THRESHOLD = 0.6


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def update_memory(interaction_data: dict) -> dict:
    """Update or create memory for a customer based on a new interaction.

    Args:
        interaction_data: dict with:
            customer_id      (str):  e.g. "cust-repeat-001" — REQUIRED
            channel          (str):  "email"|"whatsapp"|"web_form" — REQUIRED
            inbound_message  (str):  customer message text — REQUIRED
            outbound_response(str):  generated response text — REQUIRED
            conversation_id  (str):  conversation thread ID (optional)
            ticket_id        (str):  associated ticket ID (optional)
            sentiment_score  (float): -2.0 to 2.0 (optional, default 0.0)
            topics_discussed (list[str]): from analysis (optional)
            entities         (list[str]): extracted entities (optional)
            intent           (str):  classified intent (optional)
            response_type    (str):  e.g. "full_resolution" (optional)
            resolved         (bool): whether the issue was resolved (optional)

    Returns:
        dict with:
            customer_id       — the customer
            status            — "success" or "failed"
            interaction_count — total interactions after this update
            memory_path       — path to the memory file
    """
    _validate_input(interaction_data)

    customer_id = interaction_data["customer_id"]

    # Load existing memory or create fresh structure
    memory = _load_memory(customer_id)

    now = datetime.now(timezone.utc)

    # Build the interaction record
    interaction = _build_interaction_record(interaction_data, now)

    # --- Update short-term memory (last 10) --------------------------------
    memory["recent_interactions"].append(interaction)
    if len(memory["recent_interactions"]) > MAX_RECENT_INTERACTIONS:
        memory["recent_interactions"] = memory["recent_interactions"][
            -MAX_RECENT_INTERACTIONS:
        ]

    # --- Increment total interaction count ---------------------------------
    memory["interaction_count"] += 1

    # --- Update long-term summary ------------------------------------------
    _update_long_term_summary(memory, interaction)

    # --- Update customer profile -------------------------------------------
    _update_customer_profile(memory, interaction)

    # --- Update timestamp --------------------------------------------------
    memory["last_updated"] = now.isoformat()

    # --- Persist ------------------------------------------------------------
    memory_path = _save_memory(customer_id, memory)

    return {
        "customer_id":       customer_id,
        "status":            "success" if memory_path else "failed",
        "interaction_count": memory["interaction_count"],
        "memory_path":       str(memory_path) if memory_path else "",
    }


def get_customer_memory(customer_id: str) -> dict | None:
    """Retrieve a customer's full memory structure.

    Args:
        customer_id: the customer identifier

    Returns:
        Memory dict or None if no memory exists for this customer.
    """
    if not isinstance(customer_id, str) or not customer_id:
        raise ValueError("customer_id must be a non-empty string")

    memory_file = MEMORY_DIR / f"{customer_id}_memory.json"
    if not memory_file.is_file():
        return None

    try:
        return json.loads(memory_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def _validate_input(interaction_data: dict) -> None:
    """Validate input. Raises ValueError on problems."""
    if not isinstance(interaction_data, dict):
        raise ValueError("interaction_data must be a dictionary")

    # Required fields
    for field in ("customer_id", "channel", "inbound_message", "outbound_response"):
        if field not in interaction_data:
            raise ValueError(f"Missing required field: '{field}'")

    # Type checks
    if not isinstance(interaction_data["customer_id"], str):
        raise ValueError("customer_id must be a string")
    if not interaction_data["customer_id"]:
        raise ValueError("customer_id must not be empty")

    # Channel validation
    channel = interaction_data["channel"]
    if channel not in VALID_CHANNELS:
        raise ValueError(
            f"Invalid channel '{channel}'. Must be one of {VALID_CHANNELS}"
        )

    # Sentiment score range (-2.0 to 2.0, matching analyze_message output)
    if "sentiment_score" in interaction_data:
        score = interaction_data["sentiment_score"]
        if not isinstance(score, (int, float)):
            raise ValueError("sentiment_score must be a number")

    # Topics and entities should be lists
    if "topics_discussed" in interaction_data:
        if not isinstance(interaction_data["topics_discussed"], list):
            raise ValueError("topics_discussed must be a list")
    if "entities" in interaction_data:
        if not isinstance(interaction_data["entities"], list):
            raise ValueError("entities must be a list")


# ---------------------------------------------------------------------------
# Memory loading and saving
# ---------------------------------------------------------------------------

def _load_memory(customer_id: str) -> dict:
    """Load memory from disk or create a fresh structure."""
    memory_file = MEMORY_DIR / f"{customer_id}_memory.json"

    if memory_file.is_file():
        try:
            data = json.loads(memory_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return _ensure_structure(data, customer_id)
        except (json.JSONDecodeError, OSError):
            pass

    return _new_memory(customer_id)


def _save_memory(customer_id: str, memory: dict) -> Path | None:
    """Persist memory to disk. Returns path on success, None on failure."""
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    memory_file = MEMORY_DIR / f"{customer_id}_memory.json"

    try:
        memory_file.write_text(
            json.dumps(memory, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return memory_file
    except OSError:
        return None


def _new_memory(customer_id: str) -> dict:
    """Create a fresh memory structure for a new customer."""
    now = datetime.now(timezone.utc).isoformat()
    return {
        "customer_id":         customer_id,
        "created_at":          now,
        "last_updated":        now,
        "interaction_count":   0,
        "recent_interactions": [],
        "long_term_summary": {
            "main_topics":      [],
            "open_issues":      [],
            "resolved_issues":  [],
            "sentiment_trend":  [],
            "overall_sentiment": 0.0,
            "key_entities":     {},
            "summary_text":     "",
        },
        "customer_profile": {
            "preferred_channels":  [],
            "tone_preference":     "neutral",
            "engagement_level":    "medium",
            "common_concerns":     [],
            "communication_style": "neutral",
            "channels_used":       {},
        },
    }


def _ensure_structure(data: dict, customer_id: str) -> dict:
    """Ensure a loaded memory dict has all required keys (forward-compat)."""
    defaults = _new_memory(customer_id)

    # Top-level keys
    for key in ("interaction_count", "recent_interactions",
                "long_term_summary", "customer_profile"):
        if key not in data:
            data[key] = defaults[key]

    # Nested keys in long_term_summary
    lts = data.get("long_term_summary", {})
    for key in ("main_topics", "open_issues", "resolved_issues",
                "sentiment_trend", "overall_sentiment", "key_entities",
                "summary_text"):
        if key not in lts:
            lts[key] = defaults["long_term_summary"][key]
    data["long_term_summary"] = lts

    # Nested keys in customer_profile
    cp = data.get("customer_profile", {})
    for key in ("preferred_channels", "tone_preference", "engagement_level",
                "common_concerns", "communication_style", "channels_used"):
        if key not in cp:
            cp[key] = defaults["customer_profile"][key]
    data["customer_profile"] = cp

    return data


# ---------------------------------------------------------------------------
# Interaction record builder
# ---------------------------------------------------------------------------

def _build_interaction_record(interaction_data: dict,
                              now: datetime) -> dict:
    """Build a compact interaction record for short-term storage."""
    return {
        "timestamp":         now.isoformat(),
        "conversation_id":   interaction_data.get("conversation_id", ""),
        "channel":           interaction_data["channel"],
        "ticket_id":         interaction_data.get("ticket_id", ""),
        "inbound_message":   interaction_data["inbound_message"],
        "outbound_response": interaction_data["outbound_response"],
        "sentiment_score":   interaction_data.get("sentiment_score", 0.0),
        "topics_discussed":  interaction_data.get("topics_discussed", []),
        "entities":          interaction_data.get("entities", []),
        "intent":            interaction_data.get("intent", ""),
        "response_type":     interaction_data.get("response_type", ""),
        "resolved":          interaction_data.get("resolved", False),
    }


# ---------------------------------------------------------------------------
# Long-term summary updates
# ---------------------------------------------------------------------------

def _update_long_term_summary(memory: dict, interaction: dict) -> None:
    """Update aggregated long-term intelligence from a new interaction."""
    summary = memory["long_term_summary"]

    # --- Topics (pruned at MAX_TOPICS) ------------------------------------
    for topic in interaction.get("topics_discussed", []):
        if topic and topic not in summary["main_topics"]:
            summary["main_topics"].append(topic)
    if len(summary["main_topics"]) > MAX_TOPICS:
        summary["main_topics"] = summary["main_topics"][-MAX_TOPICS:]

    # --- Open / resolved issues -------------------------------------------
    _update_issues(summary, interaction)

    # --- Sentiment trend (last 20) ----------------------------------------
    summary["sentiment_trend"].append({
        "timestamp":       interaction["timestamp"],
        "sentiment_score": interaction["sentiment_score"],
        "channel":         interaction["channel"],
    })
    if len(summary["sentiment_trend"]) > MAX_SENTIMENT_TREND:
        summary["sentiment_trend"] = summary["sentiment_trend"][
            -MAX_SENTIMENT_TREND:
        ]

    # --- Overall sentiment (weighted average of last 10) ------------------
    recent_scores = [
        entry["sentiment_score"]
        for entry in summary["sentiment_trend"][-10:]
    ]
    if recent_scores:
        # More recent scores get higher weight
        weights = list(range(1, len(recent_scores) + 1))
        total_weight = sum(weights)
        weighted_sum = sum(s * w for s, w in zip(recent_scores, weights))
        summary["overall_sentiment"] = round(weighted_sum / total_weight, 2)

    # --- Key entities (frequency count) -----------------------------------
    for entity in interaction.get("entities", []):
        if entity:
            summary["key_entities"][entity] = (
                summary["key_entities"].get(entity, 0) + 1
            )

    # --- Regenerate summary text ------------------------------------------
    summary["summary_text"] = _generate_summary_text(memory)


def _update_issues(summary: dict, interaction: dict) -> None:
    """Track open and resolved issues with smart duplicate detection."""
    # If this interaction resolved an issue, move matching open issues
    if interaction.get("resolved", False):
        resolved_at = interaction["timestamp"]
        ticket_id = interaction.get("ticket_id", "")
        intent = interaction.get("intent", "")

        # Find and move matching open issues to resolved
        remaining_open = []
        for issue in summary["open_issues"]:
            if (ticket_id and issue.get("ticket_id") == ticket_id) or \
               (intent and intent in issue.get("issue", "")):
                summary["resolved_issues"].append({
                    "issue":       issue["issue"],
                    "resolved_at": resolved_at,
                })
            else:
                remaining_open.append(issue)
        summary["open_issues"] = remaining_open

    # If negative sentiment, track as potential open issue
    sentiment = interaction.get("sentiment_score", 0.0)
    if sentiment < -0.5:
        intent = interaction.get("intent", "general_inquiry")
        ticket_id = interaction.get("ticket_id", "")
        issue_label = f"{intent}: {interaction['inbound_message'][:80]}"

        # Smart duplicate detection
        if not _is_duplicate_issue(issue_label, summary["open_issues"]):
            summary["open_issues"].append({
                "issue":      issue_label,
                "channel":    interaction["channel"],
                "ticket_id":  ticket_id,
                "created_at": interaction["timestamp"],
            })


def _is_duplicate_issue(new_label: str, existing_issues: list[dict]) -> bool:
    """Check if a new issue duplicates an existing one using Jaccard similarity."""
    new_words = set(new_label.lower().split())
    if not new_words:
        return False

    for existing in existing_issues:
        existing_label = existing.get("issue", "")
        existing_words = set(existing_label.lower().split())
        if not existing_words:
            continue

        # Exact substring match
        if new_label.lower() in existing_label.lower():
            return True
        if existing_label.lower() in new_label.lower():
            return True

        # Jaccard similarity
        intersection = new_words & existing_words
        union = new_words | existing_words
        if union and len(intersection) / len(union) >= ISSUE_SIMILARITY_THRESHOLD:
            return True

    return False


# ---------------------------------------------------------------------------
# Customer profile updates
# ---------------------------------------------------------------------------

def _update_customer_profile(memory: dict, interaction: dict) -> None:
    """Update behavioral profile from interaction patterns."""
    profile = memory["customer_profile"]
    channel = interaction["channel"]

    # --- Channel usage tracking -------------------------------------------
    channels_used = profile.get("channels_used", {})
    channels_used[channel] = channels_used.get(channel, 0) + 1
    profile["channels_used"] = channels_used

    # --- Preferred channels (sorted by usage, most-used first) ------------
    profile["preferred_channels"] = sorted(
        channels_used.keys(),
        key=lambda ch: channels_used[ch],
        reverse=True,
    )

    # --- Tone preference (based on most-used channel) ---------------------
    if profile["preferred_channels"]:
        top_channel = profile["preferred_channels"][0]
        if top_channel == "whatsapp":
            profile["tone_preference"] = "casual"
        elif top_channel == "email":
            profile["tone_preference"] = "professional"
        else:
            profile["tone_preference"] = "neutral"

    # --- Engagement level (from recent sentiment) -------------------------
    sentiment_trend = memory["long_term_summary"]["sentiment_trend"]
    if sentiment_trend:
        recent = [e["sentiment_score"] for e in sentiment_trend[-5:]]
        avg = sum(recent) / len(recent)
        if avg >= 0.5:
            profile["engagement_level"] = "high"
        elif avg >= -0.5:
            profile["engagement_level"] = "medium"
        else:
            profile["engagement_level"] = "low"

    # --- Communication style (derived from engagement) --------------------
    level = profile["engagement_level"]
    if level == "low":
        profile["communication_style"] = "supportive"
    elif level == "high":
        profile["communication_style"] = "collaborative"
    else:
        profile["communication_style"] = "neutral"

    # --- Common concerns (from topics, pruned at MAX_COMMON_CONCERNS) -----
    for topic in interaction.get("topics_discussed", []):
        if topic and topic not in profile["common_concerns"]:
            profile["common_concerns"].append(topic)
    if len(profile["common_concerns"]) > MAX_COMMON_CONCERNS:
        profile["common_concerns"] = profile["common_concerns"][
            -MAX_COMMON_CONCERNS:
        ]


# ---------------------------------------------------------------------------
# Summary text generation
# ---------------------------------------------------------------------------

def _generate_summary_text(memory: dict) -> str:
    """Generate a 2-3 sentence natural language summary of customer state."""
    parts: list[str] = []
    count = memory.get("interaction_count", 0)
    summary = memory["long_term_summary"]
    profile = memory["customer_profile"]

    # Sentence 1: interaction count and channels
    channels = profile.get("preferred_channels", [])
    if channels:
        ch_str = ", ".join(channels[:3])
        parts.append(
            f"Customer has had {count} interaction(s) via {ch_str}."
        )
    else:
        parts.append(f"Customer has had {count} interaction(s).")

    # Sentence 2: sentiment and engagement
    overall = summary.get("overall_sentiment", 0.0)
    level = profile.get("engagement_level", "medium")
    if overall >= 0.5:
        parts.append(f"Overall sentiment is positive (engagement: {level}).")
    elif overall <= -0.5:
        parts.append(f"Overall sentiment is negative (engagement: {level}).")
    else:
        parts.append(f"Overall sentiment is neutral (engagement: {level}).")

    # Sentence 3: open issues
    open_count = len(summary.get("open_issues", []))
    if open_count > 0:
        parts.append(f"Has {open_count} open issue(s) requiring attention.")

    return " ".join(parts)
