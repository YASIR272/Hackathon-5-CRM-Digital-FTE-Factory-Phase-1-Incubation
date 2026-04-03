# Quickstart: Customer Success FTE Prototype

**Branch**: `001-cs-fte-prototype` | **Date**: 2026-03-27

## Prerequisites

- Python 3.10 or higher
- No additional packages required (standard library only)

## Project Structure

```
Phase-1-Incubation/
├── src/                    # Source code
│   ├── models/             # Data models
│   ├── skills/             # 8 pipeline skills
│   ├── pipeline.py         # Orchestrator
│   └── main.py             # CLI entry point
├── data/                   # Runtime data (JSON files)
│   ├── kb/                 # Knowledge base articles
│   ├── tickets/            # Generated tickets
│   ├── customers/          # Customer profiles
│   ├── conversations/      # Conversation memory
│   ├── logs/               # Interaction logs
│   └── test-messages/      # Test message sets
├── context/                # Reference documents
└── specs/                  # Specifications
```

## Running the Prototype

### Quick Test (inline message)

```bash
python src/main.py --channel email \
  --customer-id "cust-001" \
  --message "How do I reset my password?"
```

### From File

```bash
python src/main.py --file data/test-messages/email/01-password-reset.json
```

### From Stdin

```bash
echo '{"customer_id":"cust-001","channel":"email","body":"How do I reset my password?","timestamp":"2026-03-27T14:30:00Z"}' | python src/main.py
```

### Batch Test (all email messages)

```bash
for f in data/test-messages/email/*.json; do
  echo "=== Testing: $f ==="
  python src/main.py --file "$f"
  echo ""
done
```

## Expected Output

For a normal email inquiry:

```
=== Pipeline Result ===
Ticket:    TICKET-20260327-143022-A7K2
Channel:   email
Outcome:   ai_resolved
Escalated: No

--- Response ---
Dear Customer,

Thank you for reaching out. To reset your password, please follow
these steps:
1. Navigate to the login page
2. Click "Forgot Password"
...

Reference: TICKET-20260327-143022-A7K2

Best regards,
Customer Success Team

--- Pipeline Stages ---
  analyze_message:    success (12ms)
  create_ticket:      success (5ms)
  get_history:        success (8ms)
  search_kb:          success (15ms)
  decide_escalation:  success (3ms)
  generate_response:  success (10ms)
  log_interaction:    success (6ms)
  update_memory:      success (7ms)
Total: 66ms
```

## Verifying Results

After running tests, check:

- **Tickets**: `ls data/tickets/` — one JSON file per processed message
- **Logs**: `ls data/logs/interactions/$(date +%Y-%m-%d)/` — one log per interaction
- **Memory**: `ls data/conversations/` — updated customer memory
- **KB results**: Verify response content matches knowledge base articles

## Test Message Channels

| Directory | Channel | Test Count |
|-----------|---------|------------|
| `data/test-messages/email/` | Email | 7 messages |
| `data/test-messages/whatsapp/` | WhatsApp | 7 messages |
| `data/test-messages/web_form/` | Web Form | 6 messages |

## Troubleshooting

- **"No module named src"**: Run from the project root directory
- **"File not found: data/kb/"**: Run Phase 1.1 setup tasks first
- **Empty response**: Check stderr for pipeline errors
- **Ticket not created**: This is a fatal error — check data/tickets/ permissions
