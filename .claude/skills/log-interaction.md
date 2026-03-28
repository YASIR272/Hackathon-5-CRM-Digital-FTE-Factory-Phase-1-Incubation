---
name: log-interaction
description: >
  Logs a complete, structured record of the entire interaction pipeline for
  observability, debugging, and analytics. Captures timing, decisions, errors,
  and outcomes. This is the final skill in every pipeline run.
triggers:
  - At the very end of every interaction pipeline
  - After all other skills have completed (or failed)
  - Must run even if earlier skills encountered errors
tools:
  - filesystem
version: incubation-1.0
---

# Log Interaction

## Purpose
Create a comprehensive audit log of every interaction for debugging,
analytics, and continuous improvement. During Incubation Phase, these logs
are essential for understanding what the AI does well and where it fails.

## Inputs
| Field            | Type   | Required | Description                            |
|------------------|--------|----------|----------------------------------------|
| interaction_id   | string | yes      | Unique ID for this interaction         |
| customer_id      | string | yes      | Customer identifier                    |
| channel          | enum   | yes      | `email`, `whatsapp`, `web_form`        |
| pipeline_results | object | yes      | Outputs from all skills in the pipeline|
| errors           | list   | no       | Any errors encountered during pipeline |
| start_time       | string | yes      | Pipeline start timestamp (ISO 8601)    |
| end_time         | string | yes      | Pipeline end timestamp (ISO 8601)      |

## Log Storage (Incubation Phase)
```
data/logs/
  interactions/
    {YYYY-MM-DD}/
      {interaction_id}.json
  daily-summary/
    {YYYY-MM-DD}.json
  errors/
    {interaction_id}_error.json     # Only if errors occurred
```

## Step-by-Step Instructions

### Step 1 — Build the interaction log entry
```python
log_entry = {
    "interaction_id": str,
    "timestamp": str,               # ISO 8601
    "duration_ms": int,             # end_time - start_time
    "customer_id": str,
    "channel": str,

    # Pipeline stage results
    "stages": {
        "analyze": {
            "completed": bool,
            "duration_ms": int,
            "intent": str,
            "sentiment": str,
            "urgency": str,
            "confidence": float
        },
        "create_ticket": {
            "completed": bool,
            "duration_ms": int,
            "ticket_id": str
        },
        "search_kb": {
            "completed": bool,
            "duration_ms": int,
            "results_found": bool,
            "result_count": int,
            "top_relevance": float
        },
        "get_history": {
            "completed": bool,
            "duration_ms": int,
            "history_available": bool,
            "open_tickets": int
        },
        "decide_escalation": {
            "completed": bool,
            "duration_ms": int,
            "escalated": bool,
            "risk_score": int,
            "triggered_rules": list[str]
        },
        "generate_response": {
            "completed": bool,
            "duration_ms": int,
            "response_type": str,
            "word_count": int,
            "validation_passed": bool
        },
        "update_memory": {
            "completed": bool,
            "duration_ms": int,
            "memory_status": str
        }
    },

    # Overall outcome
    "outcome": {
        "resolution": str,         # "ai_resolved" | "escalated" | "partial" | "failed"
        "response_sent": bool,
        "ticket_created": bool,
        "memory_updated": bool,
        "human_needed": bool
    },

    # Errors (if any)
    "errors": [
        {
            "stage": str,
            "error_type": str,
            "message": str,
            "recoverable": bool
        }
    ],

    # Metadata
    "pipeline_version": "incubation-1.0",
    "total_stages": int,
    "stages_completed": int,
    "stages_failed": int
}
```

### Step 2 — Ensure log directories exist
Create the date-partitioned directory structure if missing.

### Step 3 — Write the interaction log
Save as `data/logs/interactions/{YYYY-MM-DD}/{interaction_id}.json`.

### Step 4 — Write error log (if applicable)
If any errors occurred:
- Save a separate error log at `data/logs/errors/{interaction_id}_error.json`.
- Include full error details, stack traces if available, and the stage
  that failed.

### Step 5 — Update daily summary
Load or create `data/logs/daily-summary/{YYYY-MM-DD}.json`:

```python
daily_summary = {
    "date": str,
    "total_interactions": int,
    "by_channel": {
        "email": int,
        "whatsapp": int,
        "web_form": int
    },
    "by_outcome": {
        "ai_resolved": int,
        "escalated": int,
        "partial": int,
        "failed": int
    },
    "by_intent": dict,             # Count per intent type
    "avg_duration_ms": float,
    "avg_confidence": float,
    "escalation_rate": float,      # Percentage escalated
    "error_count": int,
    "top_issues": list[str]        # Most common intents/topics
}
```

Update with data from this interaction.

### Step 6 — Console output (Incubation Phase)
During prototyping, also print a brief summary to console for
real-time monitoring:

```
[2026-03-27 14:30:22] INTERACTION COMPLETE
  ID:        {interaction_id}
  Customer:  {customer_id}
  Channel:   {channel}
  Intent:    {intent}
  Outcome:   {resolution}
  Duration:  {duration_ms}ms
  Escalated: {yes/no}
  Errors:    {count}
```

## Output Schema
```python
{
    "log_file": str,               # Path to interaction log
    "error_log_file": str | None,  # Path to error log (if any)
    "daily_summary_updated": bool,
    "interaction_id": str,
    "outcome": str,
    "duration_ms": int,
    "log_status": str              # "written" | "error"
}
```

## Safety Rules
- NEVER log raw customer passwords or full credit card numbers.
- Mask PII in log entries: show only last 4 chars of emails/phones.
- Log files should be append-only patterns — never delete or overwrite
  existing logs.
- If logging fails, do NOT block the pipeline — the response to the
  customer takes priority over logging.
- Logs are internal only — never expose log content to customers.
- During Incubation Phase, retain all logs for analysis (no auto-pruning).
