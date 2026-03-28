---
name: get-customer-history
description: >
  Retrieves a customer's conversation history across all channels (Email,
  WhatsApp, Web Form). Enables context-aware responses by surfacing past
  interactions, open tickets, and known issues for the customer.
triggers:
  - When a customer_id is available and context is needed for response
  - Before generating a response to check for ongoing conversations
  - When the escalation skill needs history to assess pattern of issues
tools:
  - filesystem
  - glob
  - grep
version: incubation-1.0
---

# Get Customer History

## Purpose
Retrieve a customer's past interactions so the AI agent can provide
context-aware responses. Customers should never have to repeat themselves
across channels — this skill enables true omnichannel memory.

## Inputs
| Field          | Type   | Required | Description                              |
|----------------|--------|----------|------------------------------------------|
| customer_id    | string | yes      | The customer's unique identifier         |
| channel        | enum   | no       | Filter to specific channel (optional)    |
| lookback_days  | int    | no       | How far back to search (default: 30)     |
| max_results    | int    | no       | Max interactions to return (default: 10) |
| include_tickets| bool   | no       | Include ticket data (default: true)      |

## Data Sources (Incubation Phase)
History is assembled from local files:

```
data/
  tickets/          # All tickets (search by customer_id)
  conversations/    # Conversation threads per customer
    {customer_id}/
      {channel}_{timestamp}.json
  customers/        # Customer profiles
    {customer_id}.json
```

## Step-by-Step Instructions

### Step 1 — Load customer profile
- Look for `data/customers/{customer_id}.json`.
- If found, load name, email, plan tier, account age, and preferences.
- If not found, create a minimal profile stub and proceed.

### Step 2 — Retrieve past tickets
- Search `data/tickets/` for files containing the `customer_id`.
- Filter by `lookback_days` using the `created_at` field.
- Sort by date descending (most recent first).
- Note any open or unresolved tickets.

### Step 3 — Retrieve conversation threads
- Look in `data/conversations/{customer_id}/`.
- Load conversation files, optionally filtered by `channel`.
- Sort by timestamp descending.
- Limit to `max_results`.

### Step 4 — Build interaction timeline
Merge tickets and conversations into a single timeline:
```python
timeline_entry = {
    "timestamp": str,
    "channel": str,
    "type": str,         # "ticket" | "message" | "response"
    "summary": str,      # Brief summary of the interaction
    "ticket_id": str | None,
    "sentiment": str,
    "resolved": bool
}
```

### Step 5 — Compute customer health signals
From the history, derive:
- **Open ticket count**: Number of unresolved tickets
- **Repeat contact**: Is this the 3rd+ contact about the same issue?
- **Sentiment trend**: Getting better, worse, or stable?
- **Escalation history**: How many times escalated before?
- **Last contact date**: When was the most recent interaction?

### Step 6 — Compile context summary
Write a 2-3 sentence natural-language summary of the customer's situation
that response generation can use directly. Example:
> "Returning customer (Pro plan, 8 months). Has an open P2 ticket about
> export failures from 2 days ago. Sentiment has been declining over
> last 3 interactions."

## Output Schema
```python
{
    "customer_id": str,
    "profile": {
        "name": str | None,
        "email": str | None,
        "plan_tier": str | None,
        "account_age_days": int | None
    },
    "open_tickets": list[dict],
    "recent_interactions": list[dict],  # Timeline entries
    "health_signals": {
        "open_ticket_count": int,
        "is_repeat_contact": bool,
        "sentiment_trend": str,       # "improving" | "declining" | "stable"
        "escalation_count": int,
        "last_contact_date": str | None
    },
    "context_summary": str,           # Natural language summary
    "history_available": bool          # False if no history found
}
```

## Safety Rules
- Only return history for the authenticated customer — never cross-reference.
- Mask PII fields (phone, full email) in timeline summaries.
- If no history is found, set `history_available: false` and proceed —
  do not block the pipeline.
- Limit returned data to what's needed — do not dump entire conversation logs.
