"""Skill 7 — log_interaction: structured interaction logging.

Persists a complete audit record of each customer interaction as JSON.
Computes the pipeline outcome from the escalation decision and status,
generates a unique log ID, and appends to a date-organized daily log file.

Storage layout (append-only daily files):
    data/logs/interactions/interactions_YYYY-MM-DD.json  (array of log entries)
    data/logs/interactions/summary_YYYY-MM-DD.json       (daily counters)
    data/logs/errors/LOG-XXXXXXXX-XXXXXX-xxx.json        (on failure only)

Outcome classification:
    ai_resolved  — no escalation, response generated successfully
    escalated    — escalation was triggered
    partial      — response generated but with issues
    failed       — critical failure (missing ticket, missing response)

Log ID format: LOG-YYYYMMDD-HHMMSS-xxx  (3-char alphanumeric suffix)

Input:  interaction data dict (see docstring for shape)
Output: dict with log_id, outcome, timestamp, path, summary_updated,
        error_logged
"""

import json
import random
import string
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LOGS_DIR = Path("data") / "logs" / "interactions"
ERRORS_DIR = Path("data") / "logs" / "errors"

VALID_CHANNELS = ("email", "whatsapp", "web_form")
VALID_STATUSES = ("success", "failed", "escalated", "partial")
VALID_OUTCOMES = ("ai_resolved", "escalated", "partial", "failed")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def log_interaction(input_data: dict) -> dict:
    """Log a customer interaction and persist to disk.

    Args:
        input_data: dict with the following keys:
            customer_id        (str):  e.g. "cust-repeat-001"
            ticket_id          (str):  e.g. "TICKET-20260329-120000-AB12"
            channel            (str):  "email" | "whatsapp" | "web_form"
            inbound_message    (str):  original customer message text
            outbound_response  (str):  generated response text
            sentiment_score    (float): sentiment from analysis (-2.0 to 2.0)
            escalation_decision (bool): whether escalation was triggered
            escalation_reason  (str):  reason for escalation (if applicable)
            response_time_ms   (int):  time taken to generate response
            status             (str):  "success" | "failed" | "escalated"
            response_type      (str):  e.g. "full_resolution", "escalation_acknowledgment"
            intent             (str):  classified intent (optional)
            confidence         (float): analysis confidence (optional)

    Returns:
        dict with:
            log_id          — unique interaction log ID
            outcome         — one of VALID_OUTCOMES
            timestamp       — ISO-8601 timestamp
            path            — filesystem path of the daily log file
            summary_updated — True if daily summary was updated
            error_logged    — True if an error log was also written
    """
    _validate_input(input_data)

    now = datetime.now(timezone.utc)
    log_id = _generate_log_id(now)

    # --- Extract fields with safe defaults ------------------------------------
    customer_id       = input_data.get("customer_id", "unknown")
    ticket_id         = input_data.get("ticket_id", "")
    channel           = input_data.get("channel", "email")
    inbound_message   = input_data.get("inbound_message", "")
    outbound_response = input_data.get("outbound_response", "")
    sentiment_score   = input_data.get("sentiment_score", 0.0)
    escalation_decision = input_data.get("escalation_decision", False)
    escalation_reason = input_data.get("escalation_reason", "")
    response_time_ms  = input_data.get("response_time_ms", 0)
    status            = input_data.get("status", "success")
    response_type     = input_data.get("response_type", "")
    intent            = input_data.get("intent", "")
    confidence        = input_data.get("confidence", 0.0)

    # --- Classify outcome -----------------------------------------------------
    outcome = _classify_outcome(status, escalation_decision, ticket_id,
                                outbound_response)

    # --- Build the log entry --------------------------------------------------
    log_entry = {
        "log_id":              log_id,
        "timestamp":           now.isoformat(),
        "customer_id":         customer_id,
        "ticket_id":           ticket_id,
        "channel":             channel,
        "inbound_message":     inbound_message,
        "outbound_response":   outbound_response,
        "sentiment_score":     sentiment_score,
        "escalation_decision": escalation_decision,
        "escalation_reason":   escalation_reason,
        "response_time_ms":    response_time_ms,
        "status":              status,
        "outcome":             outcome,
        "response_type":       response_type,
        "intent":              intent,
        "confidence":          confidence,
    }

    # --- Persist to daily log file --------------------------------------------
    date_str = now.strftime("%Y-%m-%d")
    log_path = _persist_log_entry(log_entry, date_str)

    # --- Update daily summary -------------------------------------------------
    summary_ok = _update_daily_summary(date_str, outcome, response_time_ms)

    # --- Write error log if outcome indicates failure -------------------------
    error_logged = False
    if outcome in ("failed", "partial"):
        error_logged = _persist_error_log(log_entry, date_str)

    return {
        "log_id":          log_id,
        "outcome":         outcome,
        "timestamp":       log_entry["timestamp"],
        "path":            str(log_path),
        "summary_updated": summary_ok,
        "error_logged":    error_logged,
    }


# ---------------------------------------------------------------------------
# Retrieval helpers (read-only)
# ---------------------------------------------------------------------------

def get_logs_by_customer(customer_id: str,
                         date_from: str | None = None,
                         date_to: str | None = None) -> list[dict]:
    """Retrieve all interaction logs for a customer, optionally filtered by date.

    Args:
        customer_id: customer identifier to match
        date_from:   inclusive start date "YYYY-MM-DD" (optional)
        date_to:     inclusive end date "YYYY-MM-DD" (optional)

    Returns:
        list of log entry dicts, newest first.
    """
    if not isinstance(customer_id, str) or not customer_id:
        raise ValueError("customer_id must be a non-empty string")

    results: list[dict] = []

    if not LOGS_DIR.is_dir():
        return results

    for log_file in sorted(LOGS_DIR.glob("interactions_*.json")):
        # Extract date from filename: interactions_YYYY-MM-DD.json
        date_str = log_file.stem.replace("interactions_", "")

        # Apply date range filter on filename
        if date_from and date_str < date_from:
            continue
        if date_to and date_str > date_to:
            continue

        entries = _read_daily_log(log_file)
        for entry in entries:
            if entry.get("customer_id") == customer_id:
                results.append(entry)

    # Newest first
    results.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return results


def get_logs_by_date(date_str: str) -> list[dict]:
    """Retrieve all interaction logs for a specific date.

    Args:
        date_str: date in "YYYY-MM-DD" format

    Returns:
        list of log entry dicts, newest first.
    """
    log_file = LOGS_DIR / f"interactions_{date_str}.json"
    results = _read_daily_log(log_file)
    results.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return results


def get_daily_summary(date_str: str) -> dict | None:
    """Retrieve the daily summary for a specific date.

    Args:
        date_str: date in "YYYY-MM-DD" format

    Returns:
        Summary dict or None if not found.
    """
    summary_path = LOGS_DIR / f"summary_{date_str}.json"
    if not summary_path.is_file():
        return None
    try:
        return json.loads(summary_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def _validate_input(input_data: dict) -> None:
    """Validate the input_data dict. Raises ValueError on problems."""
    if not isinstance(input_data, dict):
        raise ValueError("input_data must be a dictionary")

    # Channel validation
    channel = input_data.get("channel")
    if channel is not None and channel not in VALID_CHANNELS:
        raise ValueError(
            f"Invalid channel '{channel}'. Must be one of {VALID_CHANNELS}"
        )

    # Type checks for critical fields
    if "customer_id" in input_data and not isinstance(input_data["customer_id"], str):
        raise ValueError("customer_id must be a string")

    if "sentiment_score" in input_data:
        score = input_data["sentiment_score"]
        if not isinstance(score, (int, float)):
            raise ValueError("sentiment_score must be a number")

    if "response_time_ms" in input_data:
        rt = input_data["response_time_ms"]
        if not isinstance(rt, (int, float)):
            raise ValueError("response_time_ms must be a number")

    if "escalation_decision" in input_data:
        if not isinstance(input_data["escalation_decision"], bool):
            raise ValueError("escalation_decision must be a boolean")


# ---------------------------------------------------------------------------
# ID generation
# ---------------------------------------------------------------------------

def _generate_log_id(now: datetime) -> str:
    """Generate a unique log ID: LOG-YYYYMMDD-HHMMSS-xxx.

    The 3-character alphanumeric suffix provides collision resistance
    for interactions logged in the same second.
    """
    date_part = now.strftime("%Y%m%d")
    time_part = now.strftime("%H%M%S")
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=3))
    return f"LOG-{date_part}-{time_part}-{suffix}"


# ---------------------------------------------------------------------------
# Outcome classification
# ---------------------------------------------------------------------------

def _classify_outcome(status: str, escalation_decision: bool,
                      ticket_id: str, outbound_response: str) -> str:
    """Classify the interaction outcome.

    Priority order:
        1. failed    — no ticket or explicit failure status
        2. escalated — escalation was triggered
        3. partial   — response generated but status not fully successful
        4. ai_resolved — everything worked, no escalation
    """
    if status == "failed" or not ticket_id:
        return "failed"

    if escalation_decision or status == "escalated":
        return "escalated"

    if not outbound_response:
        return "partial"

    return "ai_resolved"


# ---------------------------------------------------------------------------
# Persistence — daily interaction log (append-only)
# ---------------------------------------------------------------------------

def _persist_log_entry(log_entry: dict, date_str: str) -> Path:
    """Append a log entry to the daily interactions file.

    Path: data/logs/interactions/interactions_YYYY-MM-DD.json
    Creates the directory and file if they don't exist.
    Returns the path of the daily log file.
    """
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOGS_DIR / f"interactions_{date_str}.json"

    # Load existing entries or start fresh
    existing = _read_daily_log(log_file)

    # Append the new entry
    existing.append(log_entry)

    # Write back atomically
    log_file.write_text(
        json.dumps(existing, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    return log_file


def _read_daily_log(log_file: Path) -> list[dict]:
    """Read the daily log file. Returns empty list if missing or corrupt."""
    if not log_file.is_file():
        return []
    try:
        data = json.loads(log_file.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
        return []
    except (json.JSONDecodeError, OSError):
        return []


# ---------------------------------------------------------------------------
# Persistence — daily summary
# ---------------------------------------------------------------------------

_EMPTY_SUMMARY = {
    "date": "",
    "total_interactions": 0,
    "outcomes": {
        "ai_resolved": 0,
        "escalated": 0,
        "partial": 0,
        "failed": 0,
    },
    "total_duration_ms": 0,
    "avg_duration_ms": 0,
}


def _update_daily_summary(date_str: str, outcome: str,
                          duration_ms: int) -> bool:
    """Increment counters in the daily summary file.

    Path: data/logs/interactions/summary_YYYY-MM-DD.json
    Creates the file with default counters if it doesn't exist.
    Returns True on success, False on error.
    """
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    summary_path = LOGS_DIR / f"summary_{date_str}.json"

    try:
        # Load existing or create new
        if summary_path.is_file():
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
        else:
            summary = {**_EMPTY_SUMMARY, "date": date_str}

        # Increment counters
        summary["total_interactions"] += 1
        summary["outcomes"][outcome] = summary["outcomes"].get(outcome, 0) + 1
        summary["total_duration_ms"] += duration_ms

        # Recompute average
        total = summary["total_interactions"]
        if total > 0:
            summary["avg_duration_ms"] = round(
                summary["total_duration_ms"] / total
            )

        # Write back
        summary_path.write_text(
            json.dumps(summary, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return True

    except (OSError, json.JSONDecodeError):
        return False


# ---------------------------------------------------------------------------
# Persistence — error log
# ---------------------------------------------------------------------------

def _persist_error_log(log_entry: dict, date_str: str) -> bool:
    """Write an error log to data/logs/errors/{log_id}.json.

    Returns True on success, False on error.
    """
    ERRORS_DIR.mkdir(parents=True, exist_ok=True)

    error_record = {
        "log_id":      log_entry["log_id"],
        "date":        date_str,
        "timestamp":   log_entry.get("timestamp", ""),
        "customer_id": log_entry.get("customer_id", ""),
        "ticket_id":   log_entry.get("ticket_id", ""),
        "outcome":     log_entry.get("outcome", ""),
        "status":      log_entry.get("status", ""),
        "channel":     log_entry.get("channel", ""),
    }

    filepath = ERRORS_DIR / f"{log_entry['log_id']}.json"
    try:
        filepath.write_text(
            json.dumps(error_record, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return True
    except OSError:
        return False
