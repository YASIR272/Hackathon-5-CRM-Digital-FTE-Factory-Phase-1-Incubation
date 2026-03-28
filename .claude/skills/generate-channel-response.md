---
name: generate-channel-response
description: >
  Generates a customer-facing response tailored to the communication channel
  (Email, WhatsApp, Web Form). Adapts tone, length, formatting, and structure
  based on channel conventions while grounding all answers in knowledge base
  results.
triggers:
  - After create-ticket, search-knowledge-base, and decide-escalation complete
  - When the AI is cleared to respond (escalation decision = AI can handle)
  - When composing an escalation acknowledgment (AI + human handoff)
tools:
  - filesystem
version: incubation-1.0
---

# Generate Channel Response

## Purpose
Compose the final response sent to the customer. The response must be
channel-appropriate, grounded in knowledge base content, empathetic, and
actionable. Every response references the ticket ID so the customer can
follow up.

## Inputs
| Field            | Type   | Required | Description                            |
|------------------|--------|----------|----------------------------------------|
| analysis         | object | yes      | Output from analyze-customer-message   |
| kb_results       | object | yes      | Output from search-knowledge-base      |
| escalation       | object | yes      | Output from decide-escalation          |
| ticket           | object | yes      | Output from create-ticket              |
| customer_history | object | no       | Output from get-customer-history       |
| channel          | enum   | yes      | `email`, `whatsapp`, `web_form`        |
| customer_name    | string | no       | For personalization                    |

## Channel Style Guide

### Email
- **Tone**: Professional, warm, thorough
- **Length**: 150-400 words
- **Structure**:
  - Greeting with customer name
  - Acknowledgment of their issue
  - Detailed answer with steps (numbered list)
  - Links to relevant documentation
  - Ticket reference
  - Sign-off with agent name ("Customer Success Team")
- **Formatting**: Full sentences, paragraphs, bullet points OK

### WhatsApp
- **Tone**: Friendly, concise, conversational
- **Length**: 50-150 words
- **Structure**:
  - Brief greeting (first name only)
  - Direct answer in 2-3 short paragraphs
  - One link max (if essential)
  - Ticket reference (short format)
- **Formatting**: Short sentences. Line breaks between ideas. Minimal formality.

### Web Form
- **Tone**: Helpful, structured, professional
- **Length**: 100-250 words
- **Structure**:
  - Thank them for reaching out
  - Clear answer with steps
  - Link to documentation if relevant
  - Ticket reference
  - Next steps
- **Formatting**: Clean paragraphs, numbered steps for instructions

## Step-by-Step Instructions

### Step 1 — Determine response type
Based on escalation decision:

| Scenario                        | Response Type            |
|---------------------------------|--------------------------|
| AI can handle, KB has answer    | `full_resolution`        |
| AI can handle, KB partial match | `partial_with_followup`  |
| Escalated to human              | `escalation_acknowledgment` |
| No KB results, not escalated    | `honest_unknown`         |

### Step 2 — Draft the core message
- For `full_resolution`: Answer using KB snippets. Include step-by-step
  instructions if applicable.
- For `partial_with_followup`: Provide what's known, state what's being
  investigated, set expectations.
- For `escalation_acknowledgment`: Confirm receipt, explain a specialist
  will follow up, give timeframe based on priority SLA.
- For `honest_unknown`: Be transparent. Say "I don't have an immediate
  answer" — never fabricate.

### Step 3 — Apply channel formatting
Transform the draft according to the channel style guide above.
- Adjust word count to channel target.
- Apply appropriate greeting and sign-off.
- Format links and references per channel convention.

### Step 4 — Personalize
- Use customer name if available (first name for WhatsApp, full for email).
- Reference their specific issue (not generic phrasing).
- If customer history shows repeat contact, acknowledge: "I see you've
  been in touch about this before..."

### Step 5 — Add ticket reference
Always include the ticket ID:
- **Email**: "Your reference number is {ticket_id}"
- **WhatsApp**: "Ref: {ticket_id}"
- **Web Form**: "Ticket ID: {ticket_id}"

### Step 6 — Validate before sending
Checklist:
- [ ] Response is grounded in KB content (no fabrication)
- [ ] Ticket ID is included
- [ ] Tone matches channel guide
- [ ] Length is within channel range
- [ ] No internal jargon or system paths exposed
- [ ] Customer PII is not echoed back unnecessarily
- [ ] If escalated, human handoff is clearly communicated

## Output Schema
```python
{
    "response_text": str,          # The final customer-facing message
    "response_type": str,          # full_resolution | partial | escalation | unknown
    "channel": str,
    "word_count": int,
    "ticket_id": str,
    "sources_used": list[str],     # KB sources referenced
    "personalized": bool,
    "contains_instructions": bool, # True if step-by-step was included
    "validation_passed": bool      # True if all checklist items pass
}
```

## Safety Rules
- NEVER fabricate product information — if KB doesn't have it, say so.
- NEVER promise features, timelines, or refunds the AI isn't authorized to give.
- NEVER expose internal system details, file paths, or error stack traces.
- NEVER reveal that the response is AI-generated unless company policy requires it.
- If validation fails, do not send — flag for human review instead.
