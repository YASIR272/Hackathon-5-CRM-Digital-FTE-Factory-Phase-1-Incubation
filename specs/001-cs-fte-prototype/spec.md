# Feature Specification: Customer Success FTE Prototype

**Feature Branch**: `001-cs-fte-prototype`
**Created**: 2026-03-27
**Status**: Draft
**Constitution**: [specs/constitution.md](../constitution.md) v1.0.0
**Input**: User description: "Build a working prototype of a Customer Success AI agent that can handle customer inquiries from Gmail, WhatsApp, and Web Form, create tickets, adapt responses by channel, decide escalation, and maintain conversation memory."

---

## Part 1: Purpose & Objectives

### Business Problem

Customer Success teams spend significant time on repetitive inquiry
handling across multiple channels (Email/Gmail, WhatsApp, Web Form).
Agents must manually classify intent, search knowledge bases, create
tickets, adapt tone per channel, and decide when to escalate. This
results in inconsistent response quality, slow turnaround, and high
operational cost per interaction.

### What Success Looks Like at End of Incubation

A working Python prototype that demonstrates the complete customer
interaction pipeline — from message intake through response delivery —
across all three channels. The prototype proves that an AI agent can
reliably classify intent, create tickets, search knowledge, decide
escalation, generate channel-appropriate responses, and maintain
conversation context. It does NOT need to be production-ready; it
needs to be learning-ready.

### Key Learning Goals

1. **Channel behavior discovery**: What are the concrete differences
   in customer expectations across Email, WhatsApp, and Web Form?
2. **Escalation boundary mapping**: Where exactly does AI confidence
   break down and human handoff become necessary?
3. **Knowledge grounding quality**: How well can a simple KB search
   ground AI responses and prevent hallucination?
4. **Memory continuity**: Can cross-channel conversation memory
   meaningfully improve response quality on repeat contacts?
5. **Edge case catalog**: What are the 20+ edge cases that a
   production system MUST handle?

---

## Part 2: Reference Architecture Analysis

### Agent Maturity Model — Stage 1 Expectations

This prototype targets **Stage 1: Assisted Agent** maturity:
- AI handles classification, search, and draft generation
- Human reviews escalation decisions (during incubation)
- All actions are logged and auditable
- No autonomous actions on sensitive topics (pricing, refunds, legal)

### Patterns for Incubation

- **Pipeline architecture**: Linear skill chain
  (Analyze → Ticket → History → Search → Escalate → Respond → Log → Memory)
- **File-based persistence**: JSON files for tickets, conversations,
  logs — no database needed for discovery
- **Simulated channels**: Input messages tagged with channel metadata
  rather than live integrations
- **Mock knowledge base**: Markdown files simulating product docs,
  FAQs, and policies

### Common Mistakes to Avoid

1. **Over-engineering early**: Do not build APIs, queues, or
   containerized services — simple Python scripts are sufficient
2. **Skipping ticket creation**: Every interaction MUST create a
   ticket, even during testing
3. **Ignoring channel differences**: Do not generate one-size-fits-all
   responses; channel adaptation is a core learning goal
4. **Premature optimization**: Do not tune for speed or scale;
   optimize for correctness and discovery
5. **Incomplete logging**: Every pipeline stage MUST be logged;
   this data drives Phase 2 decisions

---

## Part 3: Core Features (Incubation Scope)

### Feature 1: Multi-Channel Message Intake (Simulated)

Accept customer messages tagged with channel metadata (email,
whatsapp, web_form). In Phase 1, messages are provided as structured
input (not via live API integrations). Each message includes: sender
identifier, channel type, message body, optional attachments flag,
and optional thread/conversation reference.

### Feature 2: Ticket-First Workflow

Every incoming message MUST trigger ticket creation before any
response generation. Tickets include: unique ID
(TICKET-YYYYMMDD-HHmmss-XXXX), priority mapped from urgency,
category from intent, full message analysis, and resolution tracking.
Tickets persist as JSON files in `data/tickets/`.

### Feature 3: Knowledge Base Search

Search a simulated knowledge base (Markdown files in `data/kb/`)
to find relevant answers. Results are ranked by relevance with source
citations. The agent MUST ground responses in KB content and MUST NOT
fabricate product information. When no results are found, the system
suggests escalation.

### Feature 4: Channel-Aware Response Generation

Generate responses adapted to the specific channel:
- Email: Professional tone, 150-400 words, numbered steps, links
- WhatsApp: Friendly/concise, 50-150 words, minimal formatting
- Web Form: Structured/helpful, 100-250 words, ticket reference

Responses include personalization (customer name, specific issue
reference) and ticket ID in channel-appropriate format.

### Feature 5: Escalation Decision Logic

Determine whether to resolve autonomously or escalate to human.
Seven mandatory escalation rules (cancellation, critical urgency,
negative sentiment + repeat contact, legal threats, safety concerns,
explicit human request, billing disputes). Confidence threshold of
0.6 — below triggers escalation. Core principle: "When in doubt,
escalate."

### Feature 6: Cross-Channel Conversation Memory

Persist interaction context for continuity across channels and
sessions. Track per-customer: interaction count, channels used,
open/resolved issues, sentiment trend, topics discussed. Enable
the agent to reference prior interactions when a customer contacts
again (even on a different channel).

### Feature 7: Interaction Logging & Discovery

Log every pipeline execution with stage-by-stage results, duration
metrics, and outcomes. Partition logs by date. Maintain daily
summaries (channel breakdown, escalation rate, top issues). Separate
error logs for failed interactions. All logs are append-only.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Single-Channel Email Inquiry Resolution (Priority: P1)

A customer sends an email asking a product question. The system
analyzes the message, creates a ticket, searches the knowledge base,
determines no escalation is needed, and generates a formal email
response with the answer and ticket reference.

**Why this priority**: This is the foundational end-to-end flow.
Every other story builds on this pipeline. If this works, the core
architecture is proven.

**Independent Test**: Submit a sample email inquiry about a known
KB topic. Verify: ticket is created, KB results are found, response
is formal email tone with ticket ID, interaction is logged, memory
is updated.

**Acceptance Scenarios**:

1. **Given** a customer email about a known product feature,
   **When** the message is processed through the pipeline,
   **Then** a ticket is created with correct priority and category,
   a KB search returns relevant results, and a formal email response
   is generated citing the KB source and including the ticket ID.

2. **Given** a customer email about an unknown topic with no KB match,
   **When** the message is processed,
   **Then** a ticket is created, the system recognizes low confidence,
   and the response acknowledges the question and indicates a human
   agent will follow up (escalation path).

3. **Given** a customer email containing a pricing question,
   **When** the message is processed,
   **Then** the escalation engine triggers mandatory escalation,
   and the response informs the customer that a specialist will
   assist them.

---

### User Story 2 — WhatsApp Conversational Exchange (Priority: P2)

A customer sends a WhatsApp message with a support question. The
system adapts its response to WhatsApp conventions: concise, casual
tone, under 300 characters where possible, and includes the ticket
number in a brief format.

**Why this priority**: WhatsApp is the highest-volume channel for
many customer success teams. Demonstrating channel adaptation here
validates the core differentiation thesis.

**Independent Test**: Submit a WhatsApp-tagged inquiry. Verify the
response is under 150 words, uses casual tone, includes ticket
reference, and differs meaningfully from the email response for the
same question.

**Acceptance Scenarios**:

1. **Given** a customer WhatsApp message asking about order status,
   **When** processed through the pipeline,
   **Then** the response is concise (under 150 words), uses a
   friendly tone, includes a short ticket reference, and avoids
   lengthy formatting.

2. **Given** the same question submitted via WhatsApp and Email,
   **When** both are processed,
   **Then** the WhatsApp response is noticeably shorter and more
   casual than the Email response, while conveying the same core
   information.

---

### User Story 3 — Web Form Structured Support Request (Priority: P3)

A customer submits a structured web form with their issue. The system
generates a structured response with clear next-steps, ticket
reference number, and expected resolution timeline indication.

**Why this priority**: Web forms are the most structured input
channel and enable validation of the structured response format
before handling more ambiguous channels.

**Independent Test**: Submit a web form inquiry. Verify the response
is structured with numbered steps, references the ticket number, and
includes next-steps guidance.

**Acceptance Scenarios**:

1. **Given** a web form submission describing a technical issue,
   **When** processed through the pipeline,
   **Then** the response includes: ticket reference, structured
   troubleshooting steps, and clear next-steps if the issue persists.

---

### User Story 4 — Cross-Channel Repeat Contact (Priority: P4)

A customer who previously contacted via Email now sends a WhatsApp
message about the same issue. The system retrieves conversation
history, recognizes the repeat contact, and references the prior
interaction in its response.

**Why this priority**: Cross-channel memory continuity is a key
differentiator. This story validates that the memory system works
across channels.

**Independent Test**: Create a customer history with a prior email
interaction, then submit a WhatsApp message from the same customer.
Verify the response references the prior ticket and adapts context.

**Acceptance Scenarios**:

1. **Given** a customer with a prior email interaction about an
   unresolved issue, **When** the same customer sends a WhatsApp
   message referencing the same issue,
   **Then** the system retrieves the prior history, references the
   existing ticket, and provides a contextual follow-up response.

---

### User Story 5 — Escalation to Human Agent (Priority: P5)

A customer sends a message that triggers mandatory escalation (e.g.,
cancellation request, legal threat, billing dispute). The system
creates the ticket, identifies the escalation trigger, routes to the
appropriate team, and generates an acknowledgment response.

**Why this priority**: Escalation safety is a constitutional
requirement. This story validates that the safety net works correctly.

**Independent Test**: Submit messages matching each of the 7
mandatory escalation rules. Verify each triggers escalation with
correct team routing and appropriate acknowledgment response.

**Acceptance Scenarios**:

1. **Given** a customer message requesting account cancellation,
   **When** processed through the pipeline,
   **Then** the escalation engine triggers with reason "cancellation_request",
   routes to "retention" team, and the response acknowledges the
   request and indicates a specialist will contact them.

2. **Given** a customer message with a legal threat,
   **When** processed through the pipeline,
   **Then** escalation triggers immediately, routes to "management"
   team, and the response is neutral and non-committal.

---

### Edge Cases

- What happens when a message body is empty or contains only whitespace?
- How does the system handle messages in languages other than English?
- What happens when a customer sends an extremely long message (5000+ words)?
- How does the system handle messages with mixed intent (e.g., both praise and complaint)?
- What happens when the knowledge base returns zero results?
- How does the system handle a customer who contacts on all 3 channels within minutes?
- What happens when ticket ID generation encounters a collision?
- How does the system handle messages with embedded links, images, or attachments?
- What happens when the customer history file is corrupted or missing?
- How does the system handle profanity or abusive language?
- What happens when urgency is critical but sentiment is positive?
- How does the system handle follow-up messages that reference a ticket number?
- What happens when the system confidence is exactly at the 0.6 threshold?
- How does the system handle messages that are clearly spam?
- What happens when the customer is a repeat escalation contact (escalated 3+ times)?

---

## Part 4: Channel Requirements

### Channel Comparison Matrix

| Attribute          | Email (Gmail)           | WhatsApp                 | Web Form                 |
| ------------------ | ----------------------- | ------------------------ | ------------------------ |
| **Tone**           | Professional, formal    | Friendly, conversational | Structured, helpful      |
| **Length**          | 150-400 words           | 50-150 words             | 100-250 words            |
| **Max chars**      | No hard limit           | Under 300 chars preferred| No hard limit            |
| **Greeting**       | "Dear [Name],"          | "Hi [Name]!"             | "Hello [Name],"          |
| **Sign-off**       | "Best regards, [Team]"  | None or brief            | "Thank you, [Team]"      |
| **Formatting**     | Numbered steps, links   | Minimal, line breaks     | Numbered steps, headers  |
| **Ticket ref**     | "Reference: TICKET-..." | "#TICKET-..." (short)    | "Your ticket: TICKET-..." |
| **Emoji use**      | None                    | Appropriate and brief    | None                     |
| **Response speed** | Within hours expected   | Near-instant expected    | Acknowledgment expected  |

### Example: Same Question Across Channels

**Customer question**: "How do I reset my password?"

**Email response**:
> Dear Sarah,
>
> Thank you for reaching out. To reset your password, please follow
> these steps:
>
> 1. Navigate to the login page
> 2. Click "Forgot Password"
> 3. Enter the email address associated with your account
> 4. Check your inbox for a reset link (check spam if not visible)
> 5. Click the link and create a new password
>
> If you continue to experience issues, please reply to this email
> and we'll assist further.
>
> Reference: TICKET-20260327-143022-A7K2
>
> Best regards,
> Customer Success Team

**WhatsApp response**:
> Hi Sarah! To reset your password: go to login page → tap "Forgot
> Password" → enter your email → check inbox for reset link. Let me
> know if you need more help! #TICKET-20260327-143022-A7K2

**Web Form response**:
> Hello Sarah,
>
> Your ticket: TICKET-20260327-143022-A7K2
>
> Password Reset Steps:
> 1. Go to the login page
> 2. Click "Forgot Password"
> 3. Enter your account email
> 4. Follow the reset link sent to your inbox
>
> Next steps: If the reset link doesn't arrive within 5 minutes,
> check your spam folder. If the issue persists, reply to this
> ticket and a team member will assist you.
>
> Thank you,
> Customer Success Team

---

## Part 5: Escalation Rules

### Mandatory Escalation Triggers (ALWAYS Escalate)

| # | Trigger                          | Risk Level | Routing Team       |
| - | -------------------------------- | ---------- | ------------------ |
| 1 | Cancellation / churn request     | HIGH       | Retention          |
| 2 | Critical urgency                 | CRITICAL   | Customer Success   |
| 3 | Very negative sentiment + repeat | HIGH       | Customer Success   |
| 4 | Legal threats or mentions        | CRITICAL   | Management         |
| 5 | Self-harm or safety concerns     | CRITICAL   | Management         |
| 6 | Customer explicitly asks for human| MEDIUM    | General Support    |
| 7 | Billing disputes with amounts    | HIGH       | Billing            |

### Confidence-Based Escalation

- Analysis confidence below **0.6** triggers automatic escalation
- Classification: low confidence = AI is unsure of intent or resolution
- Routing: General Support team for low-confidence escalations

### Customer Health Escalation

Escalate when customer signals deteriorating health:
- 3+ open tickets simultaneously
- Declining sentiment trend (2+ consecutive negative interactions)
- Previous escalation history (already escalated once recently)
- VIP/high-value customer flag

### Escalation Response Behavior

When escalating, the agent MUST:
1. Create the ticket (ticket-first, always)
2. Generate an acknowledgment response appropriate to channel
3. Include estimated response time ("a specialist will contact you
   within [timeframe]")
4. NOT attempt to resolve the issue autonomously
5. NOT make promises or commitments on behalf of the human agent

---

## Part 6: Success Criteria (Measurable)

### Measurable Outcomes

- **SC-001**: Prototype successfully processes inquiries from all 3
  channels (Email, WhatsApp, Web Form) with correct channel adaptation
  demonstrated on at least 5 sample messages per channel.

- **SC-002**: Every processed interaction creates a ticket — zero
  interactions proceed without a ticket (100% ticket creation rate).

- **SC-003**: At least 85% of test inquiries about topics covered in
  the knowledge base receive correct, KB-grounded responses (measured
  on a 20-message test set).

- **SC-004**: Channel adaptation is observable: for the same question
  submitted across all 3 channels, the Email response is the longest
  and most formal, WhatsApp is the shortest and most casual, and Web
  Form is structured with next-steps.

- **SC-005**: All 7 mandatory escalation rules trigger correctly when
  tested with dedicated sample messages (100% mandatory escalation
  accuracy).

- **SC-006**: At least 15 edge cases are discovered and documented
  in `discovery-log.md` with context and resolution status.

- **SC-007**: Cross-channel memory works — a repeat contact on a
  different channel references the prior interaction and existing
  ticket.

- **SC-008**: Every pipeline execution is logged with stage-by-stage
  results accessible in `data/logs/`.

- **SC-009**: Escalation rate on the standard test set is between
  15-40% (too low suggests missed escalations; too high suggests
  over-escalation).

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST accept customer messages tagged with channel
  metadata (email, whatsapp, web_form) and process them through the
  complete 8-skill pipeline.

- **FR-002**: System MUST create a unique ticket (TICKET-YYYYMMDD-
  HHmmss-XXXX format) for every incoming message BEFORE generating
  any response.

- **FR-003**: System MUST classify message intent into one of the
  defined categories (question, bug_report, feature_request,
  billing_inquiry, account_issue, complaint, praise, cancellation,
  general_inquiry, empty_message).

- **FR-004**: System MUST assess sentiment on a scale from
  very_negative (-2) to very_positive (+2) for every message.

- **FR-005**: System MUST determine urgency level (critical, high,
  medium, low) for every message.

- **FR-006**: System MUST search the knowledge base and return ranked
  results with source citations before generating a response.

- **FR-007**: System MUST retrieve customer history (prior tickets,
  conversations, sentiment trend) when customer identifier is available.

- **FR-008**: System MUST evaluate all 7 mandatory escalation rules
  plus confidence threshold check for every message.

- **FR-009**: System MUST generate responses adapted to the specific
  channel (Email: formal 150-400 words, WhatsApp: casual 50-150 words,
  Web Form: structured 100-250 words).

- **FR-010**: System MUST include the ticket reference number in every
  customer response, formatted appropriately for the channel.

- **FR-011**: System MUST persist conversation memory per customer,
  enabling cross-channel and cross-session context continuity.

- **FR-012**: System MUST log every pipeline execution with
  stage-by-stage results, duration, and outcome classification.

- **FR-013**: System MUST NOT provide final answers on pricing,
  refunds, legal matters, account closures, or SLA commitments.

- **FR-014**: System MUST NOT fabricate product information — all
  factual claims MUST be grounded in knowledge base content.

- **FR-015**: System MUST handle empty or whitespace-only messages
  gracefully with an appropriate "could not understand" response.

### Key Entities

- **Customer**: Unique identifier, name, preferred channel, language,
  contact history, sentiment trend, VIP flag, AI-generated tags.

- **Ticket**: Unique ID (TICKET-YYYYMMDD-HHmmss-XXXX), priority
  (P1-P4), category (from intent), status (open/escalated/resolved),
  channel, message analysis, AI assessment, resolution tracking,
  audit trail.

- **Message**: Raw content, channel type, sender identifier, timestamp,
  thread/conversation reference, attachments flag.

- **Interaction Log**: Pipeline execution record with stage results,
  duration metrics, outcome classification, error tracking.

- **Conversation Memory**: Per-customer rolling summary with
  interaction count, channels used, open issues, sentiment trend,
  topics discussed, key context.

- **Knowledge Base Article**: Content body, category, last updated
  date, relevance tags.

### Assumptions

- Customer identification is provided as part of the input message
  metadata (e.g., email address, phone number, or form user ID).
- The knowledge base is pre-populated with sample Markdown files
  covering common product topics, FAQs, and policies.
- During Phase 1, all channel integrations are simulated — messages
  are provided as structured input rather than via live APIs.
- English is the primary language; non-English messages are detected
  and flagged but not translated in Phase 1.
- A test set of at least 20 sample messages (covering all channels,
  intent types, and escalation triggers) will be created for
  validation.

---

## Part 7: Constraints for Phase 1

### Out of Scope

| Excluded Item               | Rationale                                     |
| --------------------------- | --------------------------------------------- |
| FastAPI / web framework     | No API server needed for prototype             |
| Kafka / message queues      | Simple synchronous pipeline is sufficient      |
| Kubernetes / Docker         | No deployment orchestration in incubation      |
| Production deployment       | Prototype runs locally only                    |
| Live Gmail/WhatsApp APIs    | Channels are simulated with tagged input       |
| Database (SQL/NoSQL)        | File-based JSON storage is sufficient          |
| CI/CD pipelines             | Manual testing during incubation               |
| User authentication         | Single-user prototype                          |
| Multi-tenancy               | Single-tenant exploration only                 |
| Performance optimization    | Correctness over speed in Phase 1              |
| Internationalization (i18n) | English only; detect non-English, don't translate |

### Technology Limitations

- **Language**: Python 3.10+ with standard library only (json, os,
  datetime, pathlib, re, uuid). No pip-installed frameworks.
- **Storage**: JSON files in `data/` directory tree. No database.
- **External services**: All mocked. No live API calls.
- **Execution**: Scripts run locally via CLI. No server process.

### Documentation Requirements

- `discovery-log.md` — Updated after every session with new findings
- `specs/001-cs-fte-prototype/spec.md` — This file
- `specs/constitution.md` — Project principles and boundaries
- PHR records in `history/prompts/` for every interaction
- Skill definitions in `.claude/skills/` with clear triggers

---

## Part 8: Acceptance Checklist

- [ ] Pipeline processes an email inquiry end-to-end and produces a
  formal response with ticket reference
- [ ] Pipeline processes a WhatsApp inquiry end-to-end and produces
  a concise, casual response
- [ ] Pipeline processes a Web Form inquiry end-to-end and produces
  a structured response with next-steps
- [ ] Same question on all 3 channels produces observably different
  responses matching channel conventions
- [ ] All 7 mandatory escalation rules trigger correctly on test
  messages
- [ ] Low-confidence messages (below 0.6) trigger escalation
- [ ] Ticket is created for every interaction (no exceptions)
- [ ] Knowledge base search returns relevant results for known topics
- [ ] Knowledge base search returns no-result indication for unknown
  topics
- [ ] Cross-channel memory: repeat contact on different channel
  references prior interaction
- [ ] Customer history influences response content
- [ ] Every pipeline execution is logged with stage-by-stage results
- [ ] Daily log summary is generated
- [ ] Empty/whitespace messages are handled gracefully
- [ ] Pricing/refund/legal questions always escalate
- [ ] At least 15 edge cases documented in discovery-log.md
- [ ] All responses include ticket reference in channel-appropriate
  format
- [ ] No fabricated product information in any response
- [ ] Interaction logging captures all 8 skill stages
- [ ] Conversation memory persists and is retrievable across sessions
