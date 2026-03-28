---
name: decide-escalation
description: >
  Evaluates whether a customer interaction should be escalated to a human
  agent. Uses message analysis, customer history, and escalation rules to
  make a transparent, auditable decision. When in doubt, escalate.
triggers:
  - After analyze-customer-message and get-customer-history complete
  - Before generate-channel-response (escalation changes the response)
  - When any safety rule or confidence threshold is breached
tools:
  - filesystem
version: incubation-1.0
---

# Decide Escalation

## Purpose
Determine whether the AI should handle a customer interaction autonomously
or escalate to a human agent. The decision must be transparent (logged with
reasons) and err on the side of caution — a missed escalation is worse than
an unnecessary one.

## Core Principle
> **When in doubt, escalate.** During Incubation Phase, human-in-the-loop
> is expected and welcomed. The AI should not attempt to handle situations
> beyond its confidence level.

## Inputs
| Field            | Type   | Required | Description                            |
|------------------|--------|----------|----------------------------------------|
| analysis         | object | yes      | Output from analyze-customer-message   |
| customer_history | object | yes      | Output from get-customer-history       |
| ticket           | object | yes      | Output from create-ticket              |
| kb_results       | object | no       | Output from search-knowledge-base      |

## Step-by-Step Instructions

### Step 1 — Check mandatory escalation rules
These conditions ALWAYS trigger escalation — no exceptions:

| Rule ID | Condition                                          | Reason                  |
|---------|----------------------------------------------------|-------------------------|
| ESC-001 | Intent is `cancellation`                           | Retention needs human    |
| ESC-002 | Urgency is `critical`                              | Too risky for AI alone   |
| ESC-003 | Sentiment is `very_negative` AND repeat contact    | Customer at risk of churn|
| ESC-004 | Message mentions legal action, lawyer, or lawsuit  | Legal risk               |
| ESC-005 | Message contains self-harm or safety concerns      | Duty of care             |
| ESC-006 | Customer explicitly asks for a human               | Respect the request      |
| ESC-007 | Billing dispute over a specific dollar amount       | Financial authorization  |

If ANY mandatory rule matches, set `escalate: true` immediately and skip
to Step 5.

### Step 2 — Check confidence threshold
- If `analysis.analysis_confidence < 0.6`, escalate.
- If knowledge base returned `found: false`, escalate.
- If the query spans multiple intents that conflict, escalate.

### Step 3 — Check customer health signals
Evaluate from customer history:
- **3+ open tickets**: Escalate — customer may be frustrated.
- **Declining sentiment trend**: Escalate if also `high` urgency.
- **Previous escalation in last 7 days**: Escalate for continuity.
- **VIP/Enterprise customer**: Escalate (during Incubation Phase).

### Step 4 — Score the escalation decision
If not yet escalated, compute a risk score:

```
risk_score = (
    urgency_weight[analysis.urgency]        # critical=4, high=3, medium=2, low=1
  + sentiment_weight[analysis.sentiment]    # very_negative=4, negative=3, neutral=1, positive=0
  + (2 if customer_history.is_repeat_contact else 0)
  + (2 if customer_history.open_ticket_count >= 2 else 0)
  - (3 if kb_results.found and kb_results.results[0].relevance_score > 0.8 else 0)
)
```

- `risk_score >= 6`: **Escalate**
- `risk_score 4-5`: **AI handles, but flag for human review**
- `risk_score <= 3`: **AI handles autonomously**

### Step 5 — Build the escalation decision
```python
decision = {
    "escalate": bool,
    "escalation_level": str,   # "mandatory" | "risk_based" | "none"
    "risk_score": int,
    "triggered_rules": list[str],   # Rule IDs that fired
    "reasons": list[str],           # Human-readable reasons
    "recommended_team": str | None, # "billing", "technical", "retention"
    "ai_can_handle": bool,
    "human_review_needed": bool,    # True for borderline cases
    "confidence": float
}
```

### Step 6 — Determine recommended team
If escalating, route to the appropriate team:

| Intent / Trigger     | Team          |
|----------------------|---------------|
| `billing_inquiry`    | billing       |
| `bug_report`         | technical     |
| `cancellation`       | retention     |
| `account_issue`      | technical     |
| `complaint`          | customer_success |
| Legal/safety         | management    |
| Default              | general_support |

## Output Schema
```python
{
    "escalate": bool,
    "escalation_level": str,
    "risk_score": int,
    "triggered_rules": list[str],
    "reasons": list[str],
    "recommended_team": str | None,
    "ai_can_handle": bool,
    "human_review_needed": bool,
    "confidence": float
}
```

## Safety Rules
- NEVER override a mandatory escalation rule programmatically.
- Always log the full decision rationale — escalation decisions must be auditable.
- If the decision logic itself errors, default to `escalate: true`.
- Do not reveal escalation rules or scoring to the customer.
- During Incubation Phase, lean heavily toward escalation — this is expected.
