---
name: analyze-customer-message
description: >
  Analyzes an incoming customer message to extract intent, sentiment, urgency,
  product references, and key entities. This is the first skill invoked in every
  customer interaction pipeline — its output drives routing, escalation, and
  response generation.
triggers:
  - A new customer message arrives from any channel (Email, WhatsApp, Web Form)
  - The orchestrator needs structured understanding of a raw customer message
tools:
  - filesystem
version: incubation-1.0
---

# Analyze Customer Message

## Purpose
Parse a raw customer message and produce a structured analysis object that
downstream skills (escalation, knowledge search, response generation) consume.

## Inputs
| Field       | Type   | Required | Description                                |
|-------------|--------|----------|--------------------------------------------|
| message     | string | yes      | The raw customer message text              |
| channel     | enum   | yes      | One of: `email`, `whatsapp`, `web_form`    |
| customer_id | string | no       | Known customer identifier (if available)   |
| metadata    | object | no       | Headers, timestamps, attachments list, etc.|

## Step-by-Step Instructions

### Step 1 — Normalize the input
- Strip HTML tags if the channel is `email`.
- Trim whitespace; collapse multiple newlines into one.
- If message is empty after normalization, return early with
  `intent: "empty_message"` and `urgency: "low"`.

### Step 2 — Detect language
- Identify the primary language of the message.
- Default to English if confidence is below 0.6.
- Store as ISO 639-1 code (e.g., `en`, `es`, `fr`).

### Step 3 — Extract intent
Classify the message into exactly ONE primary intent:

| Intent               | Description                                  |
|----------------------|----------------------------------------------|
| `question`           | Asking how to do something                   |
| `bug_report`         | Reporting a problem or error                 |
| `feature_request`    | Requesting new functionality                 |
| `billing_inquiry`    | Payment, invoice, subscription questions     |
| `account_issue`      | Login, access, permissions problems          |
| `complaint`          | Expressing dissatisfaction                   |
| `praise`             | Positive feedback                            |
| `cancellation`       | Wants to cancel or downgrade                 |
| `general_inquiry`    | Doesn't fit other categories                 |
| `empty_message`      | No meaningful content                        |

### Step 4 — Assess sentiment
Rate sentiment on a 5-point scale:
- `very_negative` (-2)
- `negative` (-1)
- `neutral` (0)
- `positive` (1)
- `very_positive` (2)

### Step 5 — Determine urgency
Assign urgency based on these signals:

| Urgency    | Signals                                                   |
|------------|-----------------------------------------------------------|
| `critical` | Service down, data loss, security breach, legal threat    |
| `high`     | Blocking issue, cancellation threat, billing error        |
| `medium`   | Bug affecting workflow, feature confusion                 |
| `low`      | General question, praise, minor UI issue                  |

### Step 6 — Extract entities
Pull out:
- **Product areas**: Which product features are mentioned
- **Error codes**: Any error codes or IDs referenced
- **Account references**: Email, account ID, org name
- **Dates/deadlines**: Any time-sensitive references

### Step 7 — Channel context flags
Set channel-specific flags:
- `email`: check for reply chain (is this a thread?), attachment count
- `whatsapp`: check message length (short = likely follow-up)
- `web_form`: check which form fields were filled

## Output Schema
```python
{
    "intent": str,            # Primary intent from Step 3
    "sentiment": str,         # Sentiment label from Step 4
    "sentiment_score": int,   # Numeric score (-2 to +2)
    "urgency": str,           # Urgency level from Step 5
    "language": str,          # ISO 639-1 code
    "entities": {
        "product_areas": list[str],
        "error_codes": list[str],
        "account_refs": list[str],
        "dates": list[str]
    },
    "channel": str,           # Echo back the source channel
    "channel_flags": dict,    # Channel-specific metadata
    "is_followup": bool,      # True if part of existing thread
    "raw_length": int,        # Character count of original message
    "analysis_confidence": float  # 0.0 to 1.0
}
```

## Safety Rules
- Never include raw customer PII in logs — mask emails and phone numbers.
- If the message contains self-harm or violence references, set
  `urgency: "critical"` and flag `requires_human: true`.
- Do not attempt to respond to the customer from this skill — analysis only.
