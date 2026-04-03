# Pipeline Contract: Customer Success FTE Prototype

**Branch**: `001-cs-fte-prototype` | **Date**: 2026-03-27

## Pipeline Entry Point

```
pipeline.process_message(message: dict) -> dict
```

### Input

Message dictionary with required fields:

```json
{
  "customer_id": "cust-001",
  "channel": "email",
  "body": "How do I reset my password?",
  "subject": "Password help",
  "timestamp": "2026-03-27T14:30:00Z",
  "thread_id": null,
  "has_attachments": false,
  "metadata": {}
}
```

**Required**: customer_id, channel, body, timestamp
**Optional**: subject, thread_id, has_attachments, metadata

### Output

PipelineResult dictionary:

```json
{
  "success": true,
  "ticket_id": "TICKET-20260327-143022-A7K2",
  "response": "Dear Customer, ...",
  "escalated": false,
  "outcome": "ai_resolved",
  "stages": {
    "analyze": { "status": "success", "duration_ms": 12 },
    "create_ticket": { "status": "success", "duration_ms": 5 },
    "get_history": { "status": "success", "duration_ms": 8 },
    "search_kb": { "status": "success", "duration_ms": 15 },
    "decide_escalation": { "status": "success", "duration_ms": 3 },
    "generate_response": { "status": "success", "duration_ms": 10 },
    "log_interaction": { "status": "success", "duration_ms": 6 },
    "update_memory": { "status": "success", "duration_ms": 7 }
  },
  "total_duration_ms": 66,
  "errors": []
}
```

## Skill Contracts

### Skill 1: analyze_message

```
Input:  message (dict) — raw customer message
Output: analysis (dict) — intent, sentiment, urgency, confidence, entities
```

### Skill 2: create_ticket

```
Input:  message (dict), analysis (dict)
Output: ticket (dict) — persisted to data/tickets/{id}.json
Fatal:  YES — pipeline aborts if ticket creation fails
```

### Skill 3: get_history

```
Input:  customer_id (str)
Output: history (dict | None) — customer profile, prior tickets, health signals
Fatal:  NO — returns None for first-time customers
```

### Skill 4: search_kb

```
Input:  intent (str), entities (list[str]), query (str)
Output: results (list[dict]) — ranked KB matches with citations
Fatal:  NO — empty list if no matches found
```

### Skill 5: decide_escalation

```
Input:  analysis (dict), history (dict | None), ticket (dict)
Output: decision (dict) — should_escalate, reason, team, risk_level
Fatal:  NO — defaults to escalate on error (fail-safe)
```

### Skill 6: generate_response

```
Input:  channel (str), analysis (dict), kb_results (list),
        escalation (dict), history (dict | None), ticket_id (str)
Output: response (str) — channel-formatted customer response
Fatal:  NO — generates generic acknowledgment on error
```

### Skill 7: log_interaction

```
Input:  all_stage_results (dict)
Output: log (dict) — persisted to data/logs/interactions/YYYY-MM-DD/
Fatal:  NO — logs warning to stderr on failure
```

### Skill 8: update_memory

```
Input:  customer_id (str), interaction_data (dict)
Output: memory (dict) — updated conversation memory
Fatal:  NO — logs warning on failure; does not block response
```

## Error Handling

| Severity | Behavior |
|----------|----------|
| Ticket creation fails | Pipeline ABORTS — ticket-first is non-negotiable |
| Other skill fails | Pipeline CONTINUES with partial result and error flag |
| Multiple skills fail | Pipeline returns partial result with all errors listed |
| Escalation skill fails | Default to ESCALATE (fail-safe per constitution) |

## CLI Interface

```
python src/main.py [options]

Options:
  --channel <email|whatsapp|web_form>  Channel type
  --customer-id <id>                   Customer identifier
  --message <text>                     Message body (inline)
  --file <path>                        Read message from JSON file
  --help                               Show usage

Stdin:
  Accepts JSON message object via stdin

Output:
  Formatted response to stdout
  Errors and logs to stderr
  Exit code 0 = success, 1 = error
```
