"""Pipeline Orchestrator — end-to-end customer message processing.

Ties all 8 skills together into a single pipeline that processes an
inbound customer message and produces a channel-appropriate response.

Pipeline stages (in order):
    1. analyze_message    — classify intent, sentiment, urgency, entities
    2. create_ticket      — create and persist a support ticket
    3. get_history        — retrieve customer history and health signals
    4. search_kb          — find relevant knowledge base articles
    5. decide_escalation  — evaluate whether to escalate to a human
    6. generate_response  — build channel-appropriate response text
    7. update_memory      — update customer memory with this interaction
    8. log_interaction    — persist a structured audit log

Each stage is wrapped in error handling so a failure in one non-critical
stage does not prevent the pipeline from completing. Only ticket creation
failure (stage 2) is treated as a critical failure that aborts the run.

Input:  raw_message dict with customer_id, channel, body, and optional
        fields (subject, timestamp, thread_id, etc.)
Output: rich result dict with success, response_text, ticket_id,
        escalation info, stage results, timing, etc.
"""

import time
from datetime import datetime, timezone

# Skills 1-5 (canonical implementations in src/skills/)
from src.skills.analyze_message import analyze_message
from src.skills.create_ticket import create_ticket
from src.skills.get_history import get_history
from src.skills.search_kb import search_kb
from src.skills.decide_escalation import decide_escalation

# Skills 6-8 (agent implementations in src/agent/skills/)
from src.agent.skills.generate_response import generate_response
from src.agent.skills.log_interaction import log_interaction
from src.agent.skills.update_memory import update_memory, get_customer_memory


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

VALID_CHANNELS = ("email", "whatsapp", "web_form")

PIPELINE_VERSION = "incubation-1.0"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def process_customer_message(raw_message: dict) -> dict:
    """Process a customer message through the full 8-stage pipeline.

    Args:
        raw_message: dict with:
            customer_id (str):  e.g. "cust-repeat-001" — REQUIRED
            channel     (str):  "email"|"whatsapp"|"web_form" — REQUIRED
            body        (str):  message text — REQUIRED
            subject     (str):  email/web_form subject (optional)
            timestamp   (str):  ISO-8601 timestamp (optional)
            thread_id   (str):  conversation thread ID (optional)
            metadata    (dict): extra channel-specific data (optional)

    Returns:
        dict with:
            success            — True if pipeline completed
            response_text      — the generated customer response
            ticket_id          — created ticket ID
            channel            — channel used
            customer_id        — customer identifier
            escalation_decision — whether escalation was triggered
            escalation_reason  — reason for escalation (if any)
            routing_team       — team to route to (if escalated)
            response_type      — type of response generated
            outcome            — "ai_resolved"|"escalated"|"partial"|"failed"
            stages             — dict of stage results with timing
            total_duration_ms  — total pipeline duration
            memory_updated     — whether memory was updated
            log_id             — interaction log ID
            pipeline_version   — pipeline version string
            errors             — list of non-critical error messages
            timestamp          — ISO-8601 timestamp of processing
    """
    pipeline_start = time.perf_counter()
    now = datetime.now(timezone.utc)

    # Validate input
    errors = _validate_raw_message(raw_message)
    if errors:
        return _failed_result(raw_message, errors, pipeline_start, now)

    customer_id = raw_message["customer_id"]
    channel = raw_message["channel"]
    body = raw_message["body"]

    # Initialize stage tracking
    stages: dict[str, dict] = {}
    collected_errors: list[str] = []

    # ==================================================================
    # Stage 1: Analyze message
    # ==================================================================
    analysis, stages["analyze_message"] = _run_stage(
        lambda: analyze_message(raw_message),
    )
    if analysis is None:
        analysis = _fallback_analysis()
        collected_errors.append("analyze_message failed; using fallback")

    # ==================================================================
    # Stage 2: Create ticket (CRITICAL — abort on failure)
    # ==================================================================
    ticket, stages["create_ticket"] = _run_stage(
        lambda: create_ticket(raw_message, analysis),
    )
    if ticket is None:
        collected_errors.append("create_ticket failed — pipeline aborted")
        return _build_result(
            success=False,
            raw_message=raw_message,
            response_text="",
            ticket_id="",
            analysis=analysis,
            escalation={},
            response_result={},
            log_result={},
            memory_result={},
            stages=stages,
            collected_errors=collected_errors,
            pipeline_start=pipeline_start,
            now=now,
        )

    ticket_id = ticket.get("id", "")

    # ==================================================================
    # Stage 3: Get customer history + memory
    # ==================================================================
    history, stages["get_history"] = _run_stage(
        lambda: get_history(customer_id),
    )
    # history can be None for first-time customers — that is normal

    # Load customer memory (cross-channel continuity) — tracked via
    # _run_stage so failures are visible, not silently swallowed
    customer_memory, memory_load_info = _run_stage(
        lambda: get_customer_memory(customer_id),
    )
    if memory_load_info["status"] == "failed":
        collected_errors.append(
            f"get_customer_memory failed: {memory_load_info.get('error', '')}"
        )
    # customer_memory can be None for new customers — that is normal

    # Build customer_info for downstream stages
    customer_info = _extract_customer_info(history, customer_memory,
                                           customer_id)

    # ==================================================================
    # Stage 4: Search knowledge base
    # ==================================================================
    kb_results, stages["search_kb"] = _run_stage(
        lambda: search_kb(analysis),
    )
    if kb_results is None:
        kb_results = []
        collected_errors.append("search_kb failed; proceeding without KB")

    # ==================================================================
    # Stage 5: Decide escalation
    # ==================================================================
    escalation, stages["decide_escalation"] = _run_stage(
        lambda: decide_escalation(analysis, history, ticket),
    )
    if escalation is None:
        escalation = _fallback_escalation()
        collected_errors.append(
            "decide_escalation failed; defaulting to no escalation"
        )

    # ==================================================================
    # Stage 6: Generate response
    # ==================================================================
    response_input = {
        "channel":          channel,
        "analysis_result":  analysis,
        "ticket_info":      ticket,
        "customer_info":    customer_info,
        "kb_results":       kb_results,
        "escalation":       escalation,
        "customer_history": history,
    }
    response_result, stages["generate_response"] = _run_stage(
        lambda: generate_response(response_input),
    )
    if response_result is None:
        response_result = {"response_text": "", "response_type": ""}
        collected_errors.append("generate_response failed")

    response_text = response_result.get("response_text", "")

    # ==================================================================
    # Stage 7: Update memory
    # ==================================================================
    topics = _derive_topics(analysis)
    entities = analysis.get("entities", [])

    memory_input = {
        "customer_id":      customer_id,
        "channel":          channel,
        "inbound_message":  body,
        "outbound_response": response_text,
        "sentiment_score":  analysis.get("sentiment", 0.0),
        "topics_discussed": topics,
        "entities":         entities,
        "intent":           analysis.get("intent", ""),
        "ticket_id":        ticket_id,
        "response_type":    response_result.get("response_type", ""),
        "resolved":         (
            response_result.get("response_type") == "full_resolution"
            and not escalation.get("should_escalate", False)
        ),
    }
    memory_result, stages["update_memory"] = _run_stage(
        lambda: update_memory(memory_input),
    )
    if memory_result is None:
        memory_result = {"status": "failed"}
        collected_errors.append("update_memory failed")

    # ==================================================================
    # Stage 8: Log interaction
    # ==================================================================
    log_input = {
        "customer_id":        customer_id,
        "ticket_id":          ticket_id,
        "channel":            channel,
        "inbound_message":    body,
        "outbound_response":  response_text,
        "sentiment_score":    analysis.get("sentiment", 0.0),
        "escalation_decision": escalation.get("should_escalate", False),
        "escalation_reason":  escalation.get("reason", ""),
        "response_time_ms":   _elapsed_ms(pipeline_start),
        "status":             _determine_status(escalation, response_text),
        "response_type":      response_result.get("response_type", ""),
        "intent":             analysis.get("intent", ""),
        "confidence":         analysis.get("confidence", 0.0),
    }
    log_result, stages["log_interaction"] = _run_stage(
        lambda: log_interaction(log_input),
    )
    if log_result is None:
        log_result = {"log_id": "", "outcome": "failed"}
        collected_errors.append("log_interaction failed")

    # ==================================================================
    # Build final result
    # ==================================================================
    return _build_result(
        success=True,
        raw_message=raw_message,
        response_text=response_text,
        ticket_id=ticket_id,
        analysis=analysis,
        escalation=escalation,
        response_result=response_result,
        log_result=log_result,
        memory_result=memory_result,
        stages=stages,
        collected_errors=collected_errors,
        pipeline_start=pipeline_start,
        now=now,
    )


# ---------------------------------------------------------------------------
# Backwards-compatible class wrapper
# ---------------------------------------------------------------------------

class PipelineOrchestrator:
    """Thin wrapper for callers that expect a class interface.

    Delegates entirely to the module-level process_customer_message().
    """

    def process_customer_message(self, raw_message: dict) -> dict:
        return process_customer_message(raw_message)


# ---------------------------------------------------------------------------
# Stage runner with timing and error capture
# ---------------------------------------------------------------------------

def _run_stage(fn) -> tuple:
    """Execute a pipeline stage, capturing timing and errors.

    Returns (result, stage_info) where result is the function return value
    (or None on failure) and stage_info is a dict with status, duration_ms,
    and error (if any).
    """
    start = time.perf_counter()
    try:
        result = fn()
        elapsed = _elapsed_ms(start)
        return result, {
            "status":      "success",
            "duration_ms": elapsed,
        }
    except Exception as e:
        elapsed = _elapsed_ms(start)
        return None, {
            "status":      "failed",
            "duration_ms": elapsed,
            "error":       f"{type(e).__name__}: {e}",
        }


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def _validate_raw_message(raw_message: dict) -> list[str]:
    """Validate the raw_message input. Returns a list of error strings."""
    errors: list[str] = []

    if not isinstance(raw_message, dict):
        return ["raw_message must be a dictionary"]

    if "customer_id" not in raw_message:
        errors.append("Missing required field: 'customer_id'")
    elif not isinstance(raw_message["customer_id"], str):
        errors.append("customer_id must be a string")
    elif not raw_message["customer_id"]:
        errors.append("customer_id must not be empty")

    if "channel" not in raw_message:
        errors.append("Missing required field: 'channel'")
    elif raw_message["channel"] not in VALID_CHANNELS:
        errors.append(
            f"Invalid channel '{raw_message['channel']}'. "
            f"Must be one of {VALID_CHANNELS}"
        )

    if "body" not in raw_message:
        errors.append("Missing required field: 'body'")
    elif not isinstance(raw_message["body"], str):
        errors.append("body must be a string")

    return errors


# ---------------------------------------------------------------------------
# Topic derivation from analysis
# ---------------------------------------------------------------------------

# Map intent names to human-readable topic labels for memory storage.
# Entities (product names, features) are appended as additional topics.
_INTENT_TO_TOPIC = {
    "question":        "general_question",
    "bug_report":      "bug_report",
    "feature_request": "feature_request",
    "billing_inquiry": "billing",
    "account_issue":   "account_access",
    "complaint":       "complaint",
    "praise":          "positive_feedback",
    "cancellation":    "cancellation",
    "general_inquiry": "general_inquiry",
    "empty_message":   "empty_message",
}


def _derive_topics(analysis: dict) -> list[str]:
    """Derive semantic topics from the analysis result.

    Produces a list like ["account_access", "password", "login"] where
    the first element is the intent-derived topic category and subsequent
    elements are product/feature entities mentioned in the message.

    This ensures memory.long_term_summary.main_topics contains meaningful
    topic labels rather than raw entity strings alone.
    """
    topics: list[str] = []

    # Primary topic from intent classification
    intent = analysis.get("intent", "")
    topic_label = _INTENT_TO_TOPIC.get(intent)
    if topic_label:
        topics.append(topic_label)
    elif intent:
        # Unknown intent — use as-is (e.g. future intents)
        topics.append(intent)

    # Secondary topics from entities (product/feature mentions)
    for entity in analysis.get("entities", []):
        # Skip error codes (e.g. "error:ERR-SYNC-001") — they're
        # ticket-specific, not meaningful as long-term topics
        if entity.startswith("error:"):
            continue
        if entity and entity not in topics:
            topics.append(entity)

    return topics


# ---------------------------------------------------------------------------
# Fallbacks for non-critical stage failures
# ---------------------------------------------------------------------------

def _fallback_analysis() -> dict:
    """Minimal analysis dict when analyze_message fails."""
    return {
        "intent":          "general_inquiry",
        "sentiment":       0.0,
        "sentiment_label": "neutral",
        "urgency":         "medium",
        "confidence":      0.3,
        "entities":        [],
        "language":        "en",
        "channel_flags":   {},
    }


def _fallback_escalation() -> dict:
    """Safe-default escalation dict when decide_escalation fails."""
    return {
        "should_escalate":            False,
        "reason":                     "ai_can_handle",
        "risk_level":                 "low",
        "routing_team":               None,
        "mandatory_rule_triggered":   None,
        "confidence_below_threshold": False,
        "customer_health_flags":      [],
    }


# ---------------------------------------------------------------------------
# Helper: extract customer info for generate_response
# ---------------------------------------------------------------------------

def _extract_customer_info(history: dict | None,
                           memory: dict | None,
                           customer_id: str) -> dict:
    """Build a customer_info dict from history and memory."""
    info = {"customer_id": customer_id, "name": "Customer"}

    if history and "profile" in history:
        profile = history["profile"]
        info["name"] = profile.get("name", "Customer")
        info["email"] = profile.get("email", "")
        info["vip"] = profile.get("vip", False)
        info["preferred_channel"] = profile.get("preferred_channel", "")
        info["total_interactions"] = profile.get("total_interactions", 0)

    if memory and "customer_profile" in memory:
        mp = memory["customer_profile"]
        info["tone_preference"] = mp.get("tone_preference", "neutral")
        info["engagement_level"] = mp.get("engagement_level", "medium")

    return info


# ---------------------------------------------------------------------------
# Helper: determine interaction status
# ---------------------------------------------------------------------------

def _determine_status(escalation: dict, response_text: str) -> str:
    """Determine the interaction status for logging."""
    if escalation.get("should_escalate"):
        return "escalated"
    if not response_text:
        return "failed"
    return "success"


# ---------------------------------------------------------------------------
# Helper: build final result dict
# ---------------------------------------------------------------------------

def _build_result(
    success: bool,
    raw_message: dict,
    response_text: str,
    ticket_id: str,
    analysis: dict,
    escalation: dict,
    response_result: dict,
    log_result: dict,
    memory_result: dict,
    stages: dict,
    collected_errors: list[str],
    pipeline_start: float,
    now: datetime,
) -> dict:
    """Assemble the final pipeline result dict."""
    total_ms = _elapsed_ms(pipeline_start)

    # Classify overall outcome
    if not success or not ticket_id:
        outcome = "failed"
    elif escalation.get("should_escalate"):
        outcome = "escalated"
    elif not response_text:
        outcome = "partial"
    else:
        outcome = "ai_resolved"

    return {
        "success":             success,
        "response_text":       response_text,
        "ticket_id":           ticket_id,
        "channel":             raw_message.get("channel", ""),
        "customer_id":         raw_message.get("customer_id", ""),
        "escalation_decision": escalation.get("should_escalate", False),
        "escalation_reason":   escalation.get("reason", ""),
        "routing_team":        escalation.get("routing_team"),
        "response_type":       response_result.get("response_type", ""),
        "outcome":             outcome,
        "stages":              stages,
        "total_duration_ms":   total_ms,
        "memory_updated":      memory_result.get("status") == "success",
        "log_id":              log_result.get("log_id", ""),
        "pipeline_version":    PIPELINE_VERSION,
        "errors":              collected_errors,
        "timestamp":           now.isoformat(),
    }


def _failed_result(
    raw_message: dict,
    errors: list[str],
    pipeline_start: float,
    now: datetime,
) -> dict:
    """Shortcut for validation-failure results."""
    return _build_result(
        success=False,
        raw_message=raw_message if isinstance(raw_message, dict) else {},
        response_text="",
        ticket_id="",
        analysis={},
        escalation={},
        response_result={},
        log_result={},
        memory_result={},
        stages={},
        collected_errors=errors,
        pipeline_start=pipeline_start,
        now=now,
    )


# ---------------------------------------------------------------------------
# Timing utility
# ---------------------------------------------------------------------------

def _elapsed_ms(start: float) -> int:
    """Milliseconds elapsed since start (perf_counter)."""
    return int((time.perf_counter() - start) * 1000)
