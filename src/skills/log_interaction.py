"""Skill 7 — log_interaction: structured interaction logging.

Persists a complete audit record of each pipeline execution as JSON.
Uses the InteractionLog model and computes the pipeline outcome from
the individual stage results.

Storage layout (append-only, one file per interaction):
    data/logs/interactions/YYYY-MM-DD/{interaction_id}.json
    data/logs/interactions/YYYY-MM-DD/summary.json   (daily counters)
    data/logs/errors/{interaction_id}.json            (on failure only)

Outcome classification:
    ai_resolved  — no escalation + response generated successfully
    escalated    — escalation triggered (decide_escalation.should_escalate)
    partial      — some stages failed but ticket was created
    failed       — ticket creation failed (critical)

Input:  stage_results dict (see docstring for shape)
Output: dict with log_id, outcome, path, summary_updated, error_logged
"""

import json
import os
import random
import string
from datetime import datetime, timezone

from src.models.interaction_log import (
    InteractionLog,
    STAGE_NAMES,
    VALID_OUTCOMES,
    make_stage_result,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

INTERACTIONS_DIR = os.path.join("data", "logs", "interactions")
ERRORS_DIR = os.path.join("data", "logs", "errors")

VALID_CHANNELS = ("email", "whatsapp", "web_form")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def log_interaction(stage_results: dict) -> dict:
    """Log a pipeline execution and persist to disk.

    Args:
        stage_results: dict with the following shape:
            customer_id  (str):  e.g. "cust-repeat-001"
            channel      (str):  "email" | "whatsapp" | "web_form"
            ticket_id    (str):  e.g. "TICKET-20260328-143022-A7K2"
            stages       (dict): keyed by stage name, each value is a
                                 stage-result dict with:
                                   status        — "success" | "failed" | "skipped"
                                   duration_ms   — int
                                   output_summary — str (brief description)
            escalation   (dict): the escalation decision dict (optional)
            errors       (list[str]): any error messages collected (optional)

    Returns:
        dict with:
            log_id          — unique interaction log ID
            outcome         — one of VALID_OUTCOMES
            timestamp       — ISO-8601 timestamp
            path            — filesystem path of the persisted log
            summary_updated — True if daily summary was updated
            error_logged    — True if an error log was also written
    """
    _validate_input(stage_results)

    now = datetime.now(timezone.utc)
    log_id = _generate_log_id(now)

    # --- Compute totals from stage results ----------------------------------
    stages = stage_results.get("stages", {})
    total_duration_ms = _compute_total_duration(stages)

    # --- Classify outcome ---------------------------------------------------
    escalation = stage_results.get("escalation", {})
    outcome = _classify_outcome(stages, escalation)

    # --- Collect errors -----------------------------------------------------
    errors = list(stage_results.get("errors", []))
    for stage_name, stage_data in stages.items():
        if stage_data.get("status") == "failed":
            summary = stage_data.get("output_summary", "")
            errors.append(f"Stage '{stage_name}' failed: {summary}")

    # --- Build InteractionLog model -----------------------------------------
    log = InteractionLog(
        id=log_id,
        timestamp=now.isoformat(),
        customer_id=stage_results.get("customer_id", "unknown"),
        channel=stage_results.get("channel", "email"),
        ticket_id=stage_results.get("ticket_id", ""),
        stages=_normalize_stages(stages),
        outcome=outcome,
        total_duration_ms=total_duration_ms,
        errors=errors,
    )
    log_dict = log.to_dict()

    # --- Persist interaction log --------------------------------------------
    date_str = now.strftime("%Y-%m-%d")
    log_path = _persist_interaction(log_dict, date_str)

    # --- Update daily summary -----------------------------------------------
    summary_ok = _update_daily_summary(date_str, outcome, total_duration_ms)

    # --- Write error log if any failures ------------------------------------
    error_logged = False
    if errors:
        error_logged = _persist_error_log(log_id, date_str, errors, log_dict)

    return {
        "log_id":          log_id,
        "outcome":         outcome,
        "timestamp":       log.timestamp,
        "path":            log_path,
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
        list of InteractionLog dicts, newest first.
    """
    results = []

    if not os.path.isdir(INTERACTIONS_DIR):
        return results

    for date_dir in sorted(os.listdir(INTERACTIONS_DIR)):
        date_path = os.path.join(INTERACTIONS_DIR, date_dir)
        if not os.path.isdir(date_path):
            continue

        # Apply date range filter on directory name
        if date_from and date_dir < date_from:
            continue
        if date_to and date_dir > date_to:
            continue

        for filename in sorted(os.listdir(date_path)):
            if filename == "summary.json" or not filename.endswith(".json"):
                continue

            filepath = os.path.join(date_path, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    log_dict = json.load(f)
            except (json.JSONDecodeError, OSError):
                continue

            if log_dict.get("customer_id") == customer_id:
                results.append(log_dict)

    # Newest first
    results.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return results


def get_logs_by_date(date_str: str) -> list[dict]:
    """Retrieve all interaction logs for a specific date.

    Args:
        date_str: date in "YYYY-MM-DD" format

    Returns:
        list of InteractionLog dicts, newest first.
    """
    results = []
    date_path = os.path.join(INTERACTIONS_DIR, date_str)

    if not os.path.isdir(date_path):
        return results

    for filename in sorted(os.listdir(date_path)):
        if filename == "summary.json" or not filename.endswith(".json"):
            continue

        filepath = os.path.join(date_path, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                results.append(json.load(f))
        except (json.JSONDecodeError, OSError):
            continue

    results.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return results


def get_daily_summary(date_str: str) -> dict | None:
    """Retrieve the daily summary for a specific date.

    Args:
        date_str: date in "YYYY-MM-DD" format

    Returns:
        Summary dict or None if not found.
    """
    summary_path = os.path.join(INTERACTIONS_DIR, date_str, "summary.json")
    if not os.path.isfile(summary_path):
        return None

    try:
        with open(summary_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def _validate_input(stage_results: dict) -> None:
    """Validate the stage_results input dict."""
    if not isinstance(stage_results, dict):
        raise ValueError("stage_results must be a dictionary")

    channel = stage_results.get("channel")
    if channel and channel not in VALID_CHANNELS:
        raise ValueError(
            f"Invalid channel '{channel}'. Must be one of {VALID_CHANNELS}"
        )

    stages = stage_results.get("stages")
    if stages is not None and not isinstance(stages, dict):
        raise ValueError("stages must be a dictionary")


# ---------------------------------------------------------------------------
# ID generation
# ---------------------------------------------------------------------------

def _generate_log_id(now: datetime) -> str:
    """Generate a unique log ID: LOG-YYYYMMDD-HHMMSS-XXX.

    The 3-character suffix provides collision resistance for
    interactions logged in the same second.
    """
    date_part = now.strftime("%Y%m%d")
    time_part = now.strftime("%H%M%S")
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=3))
    return f"LOG-{date_part}-{time_part}-{suffix}"


# ---------------------------------------------------------------------------
# Outcome classification
# ---------------------------------------------------------------------------

def _classify_outcome(stages: dict, escalation: dict) -> str:
    """Classify the pipeline outcome from stage results and escalation.

    Priority order:
        1. failed       — create_ticket failed
        2. escalated    — escalation was triggered
        3. partial      — any stage failed (but ticket exists)
        4. ai_resolved  — everything worked, no escalation
    """
    # Check for critical failure (ticket creation)
    ticket_stage = stages.get("create_ticket", {})
    if ticket_stage.get("status") == "failed":
        return "failed"

    # Check for escalation
    if escalation.get("should_escalate"):
        return "escalated"

    # Check for any stage failures
    for stage_data in stages.values():
        if stage_data.get("status") == "failed":
            return "partial"

    return "ai_resolved"


# ---------------------------------------------------------------------------
# Stage normalization
# ---------------------------------------------------------------------------

def _normalize_stages(stages: dict) -> dict:
    """Ensure all 8 pipeline stages are present in the stages dict.

    Missing stages are filled with status="skipped".
    """
    normalized = {}
    for stage_name in STAGE_NAMES:
        if stage_name in stages:
            normalized[stage_name] = stages[stage_name]
        else:
            normalized[stage_name] = make_stage_result(
                status="skipped", duration_ms=0,
                output_summary="Stage not executed",
            )
    return normalized


# ---------------------------------------------------------------------------
# Duration computation
# ---------------------------------------------------------------------------

def _compute_total_duration(stages: dict) -> int:
    """Sum duration_ms across all stages."""
    total = 0
    for stage_data in stages.values():
        total += stage_data.get("duration_ms", 0)
    return total


# ---------------------------------------------------------------------------
# Persistence — interaction log
# ---------------------------------------------------------------------------

def _persist_interaction(log_dict: dict, date_str: str) -> str:
    """Write a single interaction log to its date directory.

    Path: data/logs/interactions/YYYY-MM-DD/{log_id}.json
    Creates the date directory if it doesn't exist.
    Returns the absolute path written.
    """
    date_dir = os.path.join(INTERACTIONS_DIR, date_str)
    os.makedirs(date_dir, exist_ok=True)

    log_id = log_dict["id"]
    filepath = os.path.join(date_dir, f"{log_id}.json")

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(log_dict, f, indent=2, ensure_ascii=False)

    return filepath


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
    """Increment counters in the daily summary.json.

    Creates the file with default counters if it doesn't exist.
    Returns True on success, False on error.
    """
    date_dir = os.path.join(INTERACTIONS_DIR, date_str)
    os.makedirs(date_dir, exist_ok=True)
    summary_path = os.path.join(date_dir, "summary.json")

    try:
        # Load existing or create new
        if os.path.isfile(summary_path):
            with open(summary_path, "r", encoding="utf-8") as f:
                summary = json.load(f)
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
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

        return True

    except (OSError, json.JSONDecodeError):
        return False


# ---------------------------------------------------------------------------
# Persistence — error log
# ---------------------------------------------------------------------------

def _persist_error_log(log_id: str, date_str: str,
                       errors: list[str], log_dict: dict) -> bool:
    """Write an error log to data/logs/errors/{log_id}.json.

    Returns True on success, False on error.
    """
    os.makedirs(ERRORS_DIR, exist_ok=True)

    error_record = {
        "log_id": log_id,
        "date": date_str,
        "timestamp": log_dict.get("timestamp", ""),
        "customer_id": log_dict.get("customer_id", ""),
        "ticket_id": log_dict.get("ticket_id", ""),
        "outcome": log_dict.get("outcome", ""),
        "errors": errors,
    }

    filepath = os.path.join(ERRORS_DIR, f"{log_id}.json")
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(error_record, f, indent=2, ensure_ascii=False)
        return True
    except OSError:
        return False
