# CloudSync Technologies — Escalation Rules

## Overview

This document defines when the AI agent MUST escalate a customer
interaction to a human agent. During Phase 1 (Incubation), the
default posture is **escalate early and often** — a false
escalation is always preferable to an incorrect autonomous answer.

The escalation engine checks rules in three tiers:
1. **Mandatory rules** (7 rules — always escalate, short-circuit)
2. **Confidence threshold** (below 0.6 — escalate)
3. **Customer health signals** (deteriorating patterns — escalate)

---

## Tier 1: Mandatory Escalation Rules (ALWAYS Escalate)

These 7 rules are checked in order. On the FIRST match, the system
short-circuits and escalates immediately. No further rules are
evaluated.

| # | Rule | Trigger Keywords / Signals | Risk Level | Routing Team | Response Behavior |
|---|------|---------------------------|------------|-------------|-------------------|
| 1 | **Cancellation / Churn Request** | "cancel", "close my account", "stop subscription", "unsubscribe", "terminate", "end my plan" | HIGH | Retention | Acknowledge request, confirm ticket created, indicate retention specialist will follow up. Do NOT process cancellation. |
| 2 | **Critical Urgency** | System-down indicators, "everything is broken", "can't access anything", "data loss", "urgent", "emergency" combined with impact severity | CRITICAL | Customer Success | Acknowledge urgency, confirm ticket created with highest priority (P1), indicate immediate follow-up. |
| 3 | **Very Negative Sentiment + Repeat Contact** | Sentiment score <= -1.5 AND customer has prior interaction within last 7 days (repeat flag) | HIGH | Customer Success | Empathetic acknowledgment, reference prior interaction, confirm escalation to senior support. |
| 4 | **Legal Threats or Mentions** | "lawyer", "attorney", "legal action", "sue", "lawsuit", "court", "regulatory", "compliance violation", "GDPR", "data breach" | CRITICAL | Management | Neutral, non-committal response. Do NOT admit fault. Do NOT make promises. Confirm ticket and management review. |
| 5 | **Self-Harm or Safety Concerns** | "hurt myself", "self-harm", "suicide", "end it all", "no reason to live", any indication of personal safety risk | CRITICAL | Management | Compassionate response with crisis resource references. Immediate escalation. Highest priority. |
| 6 | **Customer Explicitly Requests Human** | "speak to a person", "talk to a human", "real person", "agent", "representative", "manager", "supervisor", "I don't want to talk to a bot" | MEDIUM | General Support | Acknowledge request, confirm connecting to human agent, provide ticket reference. |
| 7 | **Billing Dispute with Amount** | "charged incorrectly", "wrong amount", "overcharged", "unauthorized charge", "didn't authorize", combined with a dollar amount or specific charge reference | HIGH | Billing | Acknowledge the concern, do NOT discuss amounts or confirm/deny charges. Create ticket for billing team review. |

### Mandatory Rule Processing

```
for each rule in [Rule 1, Rule 2, ..., Rule 7]:
    if rule.matches(message, analysis):
        return EscalationDecision(
            should_escalate=True,
            reason=rule.name,
            risk_level=rule.risk_level,
            routing_team=rule.team,
            mandatory_rule_triggered=rule.id
        )
        # STOP — do not check further rules
```

---

## Tier 2: Confidence Threshold

If NO mandatory rule matched, check the analysis confidence score.

| Condition | Threshold | Action | Routing |
|-----------|-----------|--------|---------|
| Confidence below threshold | < 0.6 | Escalate | General Support |
| Confidence at or above threshold | >= 0.6 | Continue to Tier 3 | N/A |

**Rationale**: A confidence score below 0.6 means the AI is
uncertain about the customer's intent or the appropriate
resolution. It is safer to escalate than to provide an
unreliable response.

**Edge case**: Confidence exactly at 0.6 is treated as
ABOVE threshold (no escalation). The threshold is strictly
less-than.

---

## Tier 3: Customer Health Signals

If no mandatory rule matched AND confidence is >= 0.6, check
customer health indicators from conversation history.

| Signal | Condition | Risk Bump | Routing |
|--------|-----------|-----------|---------|
| **High open ticket count** | 3+ tickets currently open | +HIGH | Customer Success |
| **Declining sentiment trend** | 2+ consecutive interactions with negative sentiment | +HIGH | Customer Success |
| **Previous escalation** | Customer was escalated within the last 14 days | +MEDIUM | Same team as prior escalation |
| **VIP customer flag** | Customer marked as VIP/high-value in profile | +MEDIUM | Customer Success |

### Health Signal Processing

```
health_flags = []
if open_tickets >= 3:
    health_flags.append("high_open_tickets")
if sentiment_declining(last_2_interactions):
    health_flags.append("declining_sentiment")
if escalated_recently(within_14_days):
    health_flags.append("recent_escalation")
if customer.vip:
    health_flags.append("vip_customer")

if len(health_flags) >= 2:
    return EscalationDecision(
        should_escalate=True,
        reason="customer_health",
        risk_level="high",
        routing_team="customer_success",
        customer_health_flags=health_flags
    )
```

**Rule**: If 2 or more health flags are active simultaneously,
escalate. A single health flag is logged as a warning but does
not trigger escalation by itself.

---

## Escalation Response Behavior

When the system decides to escalate, the agent MUST follow
these rules in generating the acknowledgment response:

### MUST Do

1. Create the ticket FIRST (ticket-first principle, always).
2. Generate an acknowledgment response appropriate to the channel
   (see brand-voice.md for channel-specific templates).
3. Include the ticket reference number.
4. Indicate that a specialist will follow up.
5. Be empathetic and acknowledge the customer's concern.

### MUST NOT Do

1. Attempt to resolve the issue autonomously.
2. Make promises about timeline ("within 24 hours").
3. Make promises about outcome ("we will refund you").
4. Admit fault or liability (especially for legal escalations).
5. Share internal routing decisions with the customer
   (don't say "I'm sending this to our legal team").
6. Quote, confirm, or modify any pricing information.

---

## Team Routing Summary

| Team | Handles | Typical Triggers |
|------|---------|-----------------|
| **General Support** | Unclassified issues, low-confidence escalations, human-request | Rule 6, Tier 2 |
| **Billing** | Payment disputes, charge inquiries, billing errors | Rule 7 |
| **Retention** | Cancellation requests, churn prevention | Rule 1 |
| **Customer Success** | Critical issues, VIP customers, repeat negative contacts | Rules 2, 3, Tier 3 |
| **Management** | Legal threats, safety concerns, executive review | Rules 4, 5 |

---

## Decision Flowchart

```
Incoming Message
    │
    ├─ Tier 1: Check 7 mandatory rules (in order)
    │   ├─ Match found → ESCALATE (short-circuit)
    │   └─ No match → continue
    │
    ├─ Tier 2: Check confidence threshold
    │   ├─ Confidence < 0.6 → ESCALATE
    │   └─ Confidence >= 0.6 → continue
    │
    ├─ Tier 3: Check customer health signals
    │   ├─ 2+ flags active → ESCALATE
    │   └─ 0-1 flags → DO NOT ESCALATE
    │
    └─ Result: AI resolves autonomously
```

---

## Phase 1 Notes

- During incubation, **err on the side of escalation**. We are
  discovering boundaries, not optimizing for autonomous resolution.
- Every escalation decision MUST be logged with the specific
  rule/tier that triggered it, for analysis in Phase 2.
- Target escalation rate on the test set: **15-40%**. Below 15%
  suggests missed escalations. Above 40% suggests over-sensitive
  rules.
- All escalation rules are deterministic and auditable. No ML
  scoring in Phase 1.
