---
name: update-conversation-memory
description: >
  Persists the current interaction into the customer's conversation memory.
  Enables cross-channel continuity so the AI agent remembers past context
  in future interactions. Updates both the conversation thread and the
  customer profile.
triggers:
  - After a response is generated and sent (or escalation is initiated)
  - At the end of every interaction pipeline
  - When conversation context needs to be preserved for follow-ups
tools:
  - filesystem
  - glob
version: incubation-1.0
---

# Update Conversation Memory

## Purpose
Store the full context of the current interaction so that future
interactions — even on a different channel — have access to conversation
history. This is what makes the AI agent truly omnichannel.

## Inputs
| Field            | Type   | Required | Description                            |
|------------------|--------|----------|----------------------------------------|
| customer_id      | string | yes      | Customer identifier                    |
| channel          | enum   | yes      | `email`, `whatsapp`, `web_form`        |
| message          | string | yes      | Original customer message              |
| analysis         | object | yes      | Output from analyze-customer-message   |
| response         | object | yes      | Output from generate-channel-response  |
| ticket           | object | yes      | Output from create-ticket              |
| escalation       | object | yes      | Output from decide-escalation          |
| customer_history | object | no       | Previously retrieved history           |

## Storage Structure (Incubation Phase)
```
data/
  conversations/
    {customer_id}/
      thread_{channel}_{YYYYMMDD_HHmmss}.json   # Individual messages
      summary.json                                # Rolling summary
  customers/
    {customer_id}.json                            # Customer profile
```

## Step-by-Step Instructions

### Step 1 — Ensure storage directories exist
- Create `data/conversations/{customer_id}/` if missing.
- Create `data/customers/` if missing.

### Step 2 — Save the interaction record
Write a new thread file with full interaction context:

```python
interaction = {
    "interaction_id": str,         # UUID
    "timestamp": str,              # ISO 8601
    "channel": str,
    "ticket_id": str,
    "customer_message": {
        "raw": str,
        "intent": str,
        "sentiment": str,
        "urgency": str,
        "language": str
    },
    "ai_response": {
        "response_type": str,
        "response_text": str,      # Store for reference
        "sources_used": list[str],
        "escalated": bool
    },
    "resolution_status": str       # "resolved" | "escalated" | "pending"
}
```

### Step 3 — Update the rolling summary
Load `summary.json` for this customer (or create if missing):

```python
summary = {
    "customer_id": str,
    "total_interactions": int,
    "channels_used": list[str],    # Unique channels
    "last_interaction": str,       # ISO 8601 timestamp
    "last_channel": str,
    "open_issues": list[str],      # Brief descriptions
    "resolved_issues": list[str],
    "overall_sentiment": str,      # Weighted average
    "topics_discussed": list[str], # Key topics across all interactions
    "key_context": str             # 2-3 sentence rolling summary
}
```

Update rules:
- Increment `total_interactions`.
- Add channel to `channels_used` if new.
- Update `last_interaction` and `last_channel`.
- If escalated, add to `open_issues`.
- If resolved, move from `open_issues` to `resolved_issues`.
- Recalculate `overall_sentiment` as weighted recent average.
- Append new topics to `topics_discussed` (dedup).
- Rewrite `key_context` to incorporate this interaction.

### Step 4 — Update customer profile
Load or create `data/customers/{customer_id}.json`:

```python
profile = {
    "customer_id": str,
    "name": str | None,
    "email": str | None,
    "phone": str | None,
    "plan_tier": str | None,
    "first_contact": str,          # ISO 8601
    "last_contact": str,           # ISO 8601
    "total_interactions": int,
    "preferred_channel": str,      # Most-used channel
    "language": str,               # Most-used language
    "tags": list[str],             # AI-generated tags
    "notes": list[str]             # Important observations
}
```

Update:
- Set `last_contact` to now.
- Increment `total_interactions`.
- Recalculate `preferred_channel` based on frequency.
- Add relevant tags from this interaction.

### Step 5 — Prune old data (housekeeping)
During Incubation Phase, keep it simple:
- Keep all interactions (no deletion).
- If `summary.json` grows beyond 50 topics, trim oldest.
- Log a warning if a customer has 100+ interaction files.

## Output Schema
```python
{
    "interaction_id": str,
    "conversation_file": str,      # Path to saved interaction
    "summary_updated": bool,
    "profile_updated": bool,
    "total_interactions": int,     # Updated count
    "memory_status": str           # "saved" | "error"
}
```

## Safety Rules
- NEVER store raw passwords, credit card numbers, or SSNs in memory.
- Mask sensitive data before persisting (keep last 4 digits max).
- Conversation memory is per-customer — never leak one customer's data
  into another's context.
- If write fails, retry once, then log error — do not block the pipeline.
- The `response_text` stored is for AI context only — do not resurface
  old responses to customers verbatim.
