# Data Model: Customer Success FTE Prototype

**Branch**: `001-cs-fte-prototype` | **Date**: 2026-03-27

## Entities

### Message

The input to the pipeline. Represents a customer message from any channel.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| customer_id | string | Yes | Unique sender identifier |
| channel | enum(email, whatsapp, web_form) | Yes | Source channel |
| body | string | Yes | Raw message text |
| subject | string | No | Email subject line (email only) |
| timestamp | ISO-8601 string | Yes | When message was sent |
| thread_id | string | No | Conversation thread reference |
| has_attachments | bool | No | Attachment indicator (default: false) |
| metadata | dict | No | Channel-specific extras |

### AnalysisResult

Output of the analyze_message skill. Drives all downstream decisions.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| intent | enum | Yes | One of: question, bug_report, feature_request, billing_inquiry, account_issue, complaint, praise, cancellation, general_inquiry, empty_message |
| sentiment | float | Yes | Score from -2.0 to +2.0 |
| sentiment_label | enum | Yes | very_negative, negative, neutral, positive, very_positive |
| urgency | enum | Yes | critical, high, medium, low |
| confidence | float | Yes | 0.0 to 1.0 |
| entities | list[string] | Yes | Extracted entities (products, error codes, etc.) |
| language | string | Yes | ISO 639-1 code (e.g., "en") |
| channel_flags | dict | No | Channel-specific analysis flags |

### Ticket

Created for every interaction. Persisted as JSON in `data/tickets/`.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | string | Yes | Format: TICKET-YYYYMMDD-HHmmss-XXXX |
| customer_id | string | Yes | Customer reference |
| channel | enum | Yes | Source channel |
| priority | enum(P1, P2, P3, P4) | Yes | Mapped from urgency |
| category | string | Yes | Mapped from intent |
| status | enum(open, escalated, resolved, closed) | Yes | Ticket lifecycle state |
| message | Message | Yes | Original message |
| analysis | AnalysisResult | Yes | Analysis output |
| escalation | EscalationDecision | No | Null if not escalated |
| response | string | No | Generated response text |
| created_at | ISO-8601 | Yes | Ticket creation time |
| updated_at | ISO-8601 | Yes | Last modification time |
| audit_trail | list[AuditEntry] | Yes | Action log |

**Priority mapping**:
- critical → P1
- high → P2
- medium → P3
- low → P4

### EscalationDecision

Output of the decide_escalation skill.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| should_escalate | bool | Yes | Escalation decision |
| reason | string | No | e.g., "cancellation_request" |
| risk_level | enum(critical, high, medium, low) | Yes | Risk assessment |
| routing_team | string | Yes | Target team for routing |
| mandatory_rule_triggered | string | No | Which of 7 rules matched |
| confidence_below_threshold | bool | Yes | Was confidence < 0.6? |
| customer_health_flags | list[string] | Yes | Active health signals |

### Customer

Customer profile. Persisted in `data/customers/{id}.json`.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | string | Yes | Unique customer ID |
| name | string | Yes | Customer name |
| email | string | No | Email address |
| phone | string | No | Phone number |
| preferred_channel | enum | No | Most-used channel |
| language | string | No | Preferred language (ISO 639-1) |
| vip | bool | No | VIP flag (default: false) |
| tags | list[string] | No | AI-generated tags |
| first_contact | ISO-8601 | Yes | First interaction date |
| last_contact | ISO-8601 | Yes | Most recent interaction |
| total_interactions | int | Yes | Interaction count |
| open_tickets | list[string] | Yes | Active ticket IDs |
| sentiment_trend | list[float] | Yes | Last N sentiment scores |
| notes | list[string] | No | Important context notes |

### ConversationMemory

Rolling summary per customer. Persisted in `data/conversations/{customer_id}/`.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| customer_id | string | Yes | Customer reference |
| interaction_count | int | Yes | Total interactions |
| channels_used | list[enum] | Yes | Channels this customer has used |
| open_issues | list[string] | Yes | Unresolved issue descriptions |
| resolved_issues | list[string] | Yes | Resolved issue descriptions |
| overall_sentiment | float | Yes | Weighted average sentiment |
| topics | list[string] | Yes | Topics discussed (pruned at 50) |
| summary | string | Yes | 2-3 sentence natural language summary |
| last_updated | ISO-8601 | Yes | Last update timestamp |

### InteractionLog

Audit record for each pipeline execution. Persisted in
`data/logs/interactions/YYYY-MM-DD/{interaction_id}.json`.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | string | Yes | Unique interaction ID |
| timestamp | ISO-8601 | Yes | Interaction start time |
| customer_id | string | Yes | Customer reference |
| channel | enum | Yes | Source channel |
| ticket_id | string | Yes | Created ticket ID |
| pipeline_version | string | Yes | "incubation-1.0" |
| stages | dict[StageResult] | Yes | Per-skill results |
| outcome | enum(ai_resolved, escalated, partial, failed) | Yes | Overall outcome |
| total_duration_ms | int | Yes | Total pipeline time |
| errors | list[ErrorEntry] | No | Any errors encountered |

**StageResult**:
| Field | Type | Description |
|-------|------|-------------|
| status | enum(success, failed, skipped) | Stage outcome |
| duration_ms | int | Stage execution time |
| output_summary | string | Brief output description |

### KnowledgeBaseArticle

Content in `data/kb/`. Not a runtime entity — just file structure.

| Field | Type | Description |
|-------|------|-------------|
| filename | string | Markdown file name |
| title | string | Article title (first H1) |
| content | string | Full markdown content |
| category | string | Topic category |
| last_updated | string | File modification date |

## Relationships

```
Customer 1 ──→ * Ticket
Customer 1 ──→ 1 ConversationMemory
Ticket 1 ──→ 1 Message
Ticket 1 ──→ 1 AnalysisResult
Ticket 1 ──→ 0..1 EscalationDecision
Ticket 1 ──→ 1 InteractionLog
```

## State Transitions

### Ticket Status
```
open → escalated (when escalation decided)
open → resolved (when AI resolves successfully)
escalated → resolved (when human resolves)
resolved → closed (manual/automatic cleanup)
```
