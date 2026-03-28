---
name: create-ticket
description: >
  Creates a support ticket for every customer interaction. This skill runs
  BEFORE any response is sent — ensuring no customer message goes untracked.
  Tickets capture the full context: channel, analysis, customer info, and
  initial AI assessment.
triggers:
  - Immediately after analyze-customer-message completes
  - Before generate-channel-response runs
  - MUST run for every customer interaction without exception
tools:
  - filesystem
version: incubation-1.0
---

# Create Ticket

## Purpose
Every customer interaction MUST generate a ticket. This is a non-negotiable
rule — even if the AI fully resolves the query, a ticket provides the audit
trail. Ticket creation is the FIRST action after analysis, BEFORE response
generation.

## Inputs
| Field           | Type   | Required | Description                              |
|-----------------|--------|----------|------------------------------------------|
| customer_id     | string | yes      | Customer identifier                      |
| channel         | enum   | yes      | `email`, `whatsapp`, `web_form`          |
| message         | string | yes      | Original customer message                |
| analysis        | object | yes      | Output from analyze-customer-message     |
| customer_email  | string | no       | Customer email if available              |
| customer_name   | string | no       | Customer name if available               |

## Ticket Storage (Incubation Phase)
During prototyping, tickets are stored as JSON files:

```
data/tickets/
  TICKET-{timestamp}-{short_id}.json
```

## Step-by-Step Instructions

### Step 1 — Generate ticket ID
- Format: `TICKET-{YYYYMMDD}-{HHmmss}-{4-char-random}`
- Example: `TICKET-20260327-143022-a7f2`
- Ensure uniqueness by including timestamp + random suffix.

### Step 2 — Set priority from analysis
Map urgency to ticket priority:

| Urgency    | Priority  | SLA Target (prototype) |
|------------|-----------|------------------------|
| `critical` | P1        | 1 hour                 |
| `high`     | P2        | 4 hours                |
| `medium`   | P3        | 24 hours               |
| `low`      | P4        | 72 hours               |

### Step 3 — Assign category
Map intent to ticket category:

| Intent             | Category                |
|--------------------|-------------------------|
| `question`         | `support/how-to`        |
| `bug_report`       | `support/bug`           |
| `feature_request`  | `product/feature`       |
| `billing_inquiry`  | `billing/inquiry`       |
| `account_issue`    | `support/account`       |
| `complaint`        | `support/complaint`     |
| `praise`           | `feedback/positive`     |
| `cancellation`     | `retention/cancellation`|
| `general_inquiry`  | `support/general`       |

### Step 4 — Build the ticket object
```python
ticket = {
    "ticket_id": str,
    "created_at": str,          # ISO 8601 timestamp
    "channel": str,
    "status": "open",
    "priority": str,            # P1-P4
    "category": str,
    "customer": {
        "id": str,
        "name": str | None,
        "email": str | None
    },
    "message": {
        "raw": str,             # Original message
        "intent": str,
        "sentiment": str,
        "urgency": str,
        "language": str
    },
    "ai_assessment": {
        "confidence": float,
        "requires_human": bool,
        "suggested_action": str
    },
    "resolution": {
        "status": "pending",    # pending | ai_resolved | human_resolved
        "resolved_at": None,
        "resolved_by": None,
        "resolution_notes": None
    },
    "history": []               # Append-only interaction log
}
```

### Step 5 — Write ticket to filesystem
- Create the `data/tickets/` directory if it doesn't exist.
- Write the ticket as a formatted JSON file.
- File name matches the ticket ID.

### Step 6 — Return ticket reference
Return the ticket ID and file path so downstream skills can reference it.

## Output Schema
```python
{
    "ticket_id": str,
    "file_path": str,
    "priority": str,
    "category": str,
    "status": "open",
    "requires_human": bool,
    "created_at": str
}
```

## Safety Rules
- NEVER skip ticket creation — even for simple greetings or praise.
- Mask sensitive data (credit card numbers, passwords) before writing.
- Do not overwrite existing tickets — always create new ones.
- If filesystem write fails, log the error and retry once before alerting.
