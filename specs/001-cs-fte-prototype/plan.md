# Implementation Plan: Customer Success FTE Prototype

**Branch**: `001-cs-fte-prototype` | **Date**: 2026-03-27 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-cs-fte-prototype/spec.md`
**Constitution**: [specs/constitution.md](../constitution.md) v1.0.0

## Summary

Build a working Python prototype that implements the complete 8-skill
customer interaction pipeline — from message intake through response
delivery — across Email, WhatsApp, and Web Form channels. The prototype
uses file-based JSON storage, simulated channel input, and a mock
knowledge base. All decisions are grounded in the Phase 1 constitution:
exploration-first, ticket-first, channel-aware, and escalation-safe.

## Technical Context

**Language/Version**: Python 3.10+ (standard library only)
**Primary Dependencies**: None (stdlib: json, os, datetime, pathlib, re, uuid, time)
**Storage**: JSON files in `data/` directory tree
**Testing**: Manual test suite via CLI; Python unittest for validation scripts
**Target Platform**: Local workstation (Windows 10)
**Project Type**: Single project (CLI scripts)
**Performance Goals**: N/A (correctness over speed in Phase 1)
**Constraints**: No pip-installed packages; no external API calls; no server process
**Scale/Scope**: Single-user, 20-message test set, 3 channels, 8 pipeline skills

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Gate | Status |
|---|-----------|------|--------|
| I | Exploration-First | All experiments produce documented outcomes | PASS — discovery-log.md maintained |
| II | Ticket-First Workflow | Every interaction creates ticket before response | PASS — create-ticket is skill #2 in pipeline |
| III | Channel-Aware Responses | Responses adapt to Email/WhatsApp/Web Form | PASS — generate-channel-response skill handles this |
| IV | Safety & Escalation | No autonomous answers on pricing/refunds/legal | PASS — decide-escalation enforces 7 mandatory rules |
| V | Human-in-the-Loop | Human judgment invoked for ambiguous decisions | PASS — incubation phase; human reviews outputs |
| VI | Discovery Documentation | Edge cases documented in discovery-log.md | PASS — target 15+ edge cases in Phase 1.4 |
| VII | Iterative Prototyping | Small testable increments with commits | PASS — plan structured as 4 sub-phases with checkpoints |

**Gate result**: ALL PASS — proceed to implementation planning.

## Project Structure

### Documentation (this feature)

```text
specs/001-cs-fte-prototype/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0 output (tech decisions)
├── data-model.md        # Entity definitions
├── quickstart.md        # How to run the prototype
├── checklists/
│   └── requirements.md  # Spec quality checklist
└── contracts/
    └── pipeline.md      # Pipeline contract definition
```

### Source Code (repository root)

```text
src/
├── models/
│   ├── __init__.py
│   ├── message.py           # Message input model
│   ├── ticket.py            # Ticket entity
│   ├── customer.py          # Customer profile
│   ├── analysis.py          # Analysis result model
│   └── interaction_log.py   # Log entry model
├── skills/
│   ├── __init__.py
│   ├── analyze_message.py   # Skill 1: intent/sentiment/urgency
│   ├── create_ticket.py     # Skill 2: ticket generation
│   ├── get_history.py       # Skill 3: customer history retrieval
│   ├── search_kb.py         # Skill 4: knowledge base search
│   ├── decide_escalation.py # Skill 5: escalation decision
│   ├── generate_response.py # Skill 6: channel-aware response
│   ├── log_interaction.py   # Skill 7: interaction logging
│   └── update_memory.py     # Skill 8: conversation memory
├── pipeline.py              # Orchestrator: runs all 8 skills in order
└── main.py                  # CLI entry point

data/
├── kb/                      # Knowledge base articles (Markdown)
│   ├── password-reset.md
│   ├── billing-faq.md
│   ├── product-features.md
│   ├── troubleshooting.md
│   └── policies.md
├── tickets/                 # Generated tickets (JSON)
├── customers/               # Customer profiles & memory (JSON)
├── conversations/           # Conversation threads per customer
├── logs/
│   ├── interactions/        # Date-partitioned interaction logs
│   └── errors/              # Error logs
└── test-messages/           # Sample test messages (JSON)
    ├── email/
    ├── whatsapp/
    └── web_form/

context/
├── company-profile.md       # Company context for response generation
├── brand-voice.md           # Tone and style guidelines per channel
├── escalation-rules.md      # Detailed escalation decision reference
└── sample-tickets.json      # Example tickets for reference
```

**Structure Decision**: Single project layout with `src/` for Python
modules, `data/` for runtime file storage, and `context/` for static
reference documents. This is the simplest viable structure for an
incubation prototype. No separate frontend/backend — the entire
system is a CLI pipeline.

## Complexity Tracking

> No violations — all design choices align with constitution principles.

| Check | Result |
|-------|--------|
| No framework dependencies | PASS — stdlib only |
| No external service calls | PASS — all mocked/simulated |
| No server process | PASS — CLI scripts only |
| File-based storage | PASS — JSON in data/ |
| Linear pipeline | PASS — no complex async/event patterns |

---

# Phase 0: Research & Decisions

## Research Summary

### Decision 1: Pipeline Orchestration Pattern

**Decision**: Simple sequential function calls in a single `pipeline.py`
module. Each skill is a Python function that takes input and returns
a result dict. The pipeline calls them in order and passes results
forward.

**Rationale**: Simplest possible pattern. No dependency injection,
no plugin system, no event bus. A function-call chain is debuggable,
readable, and sufficient for incubation.

**Alternatives rejected**:
- Class-based pipeline with abstract skill interface — over-engineered for Phase 1
- Event-driven pipeline with pub/sub — adds complexity without learning value
- Async pipeline — no concurrency needs in prototype

### Decision 2: Knowledge Base Implementation

**Decision**: Plain Markdown files in `data/kb/` searched with
Python string matching (keyword extraction + substring search).
Results ranked by term frequency in matching paragraphs.

**Rationale**: The goal is to test whether KB-grounded responses
improve quality, not to build a production search engine. Simple
string matching is sufficient for a 5-10 article KB.

**Alternatives rejected**:
- Vector embeddings / semantic search — requires pip packages (not allowed)
- SQLite full-text search — adds database dependency
- Pre-indexed JSON search — unnecessary complexity for small corpus

### Decision 3: Channel Adaptation Strategy

**Decision**: Response templates per channel stored in the
`generate_response.py` skill. Each template defines greeting format,
body structure, sign-off, max length, and ticket reference format.
The skill selects template by channel type and fills it with content.

**Rationale**: Template-based approach makes channel differences
explicit and easy to iterate. Adding a new channel means adding one
template definition.

**Alternatives rejected**:
- Single response with post-processing per channel — harder to debug
- External template files — adds file I/O for marginal benefit
- LLM-based tone adaptation — not available in stdlib-only constraint

### Decision 4: Escalation Decision Structure

**Decision**: Rule-based decision tree in `decide_escalation.py`.
Mandatory rules checked first (short-circuit on match), then
confidence threshold, then customer health signals. Returns a
structured decision object with reason, team routing, and
risk level.

**Rationale**: Deterministic rules are auditable, testable, and
debuggable. During incubation, we want to understand WHY each
escalation happens, which is easier with explicit rules than
ML-based scoring.

**Alternatives rejected**:
- ML scoring model — no training data yet; requires pip packages
- Weighted feature vector — over-engineered for 7 rules
- External rules engine — unnecessary dependency

### Decision 5: Data Storage Layout

**Decision**: JSON files organized by entity type in `data/`.
One file per ticket, one file per customer, date-partitioned
directories for logs. No database, no indexing.

**Rationale**: File-based storage is inspectable, portable, and
requires zero setup. For a prototype handling ~20 test messages,
file I/O performance is irrelevant. The structure mirrors what
a production system would store in a database.

**Alternatives rejected**:
- SQLite — adds complexity without learning value
- Single monolithic JSON file — poor for concurrent access patterns
- In-memory only — loses state between runs (memory persistence is a feature)

---

# Phase 1: Design & Contracts

## Entity Definitions

*(Full detail in [data-model.md](data-model.md))*

### Message (Input)

```
Message:
  customer_id: string       # sender identifier
  channel: enum(email, whatsapp, web_form)
  body: string              # raw message text
  subject: string | null    # email subject line (email only)
  timestamp: ISO-8601       # when message was sent
  thread_id: string | null  # conversation thread reference
  has_attachments: bool     # attachment indicator
  metadata: dict            # channel-specific extras
```

### Analysis Result

```
AnalysisResult:
  intent: enum(question, bug_report, feature_request,
    billing_inquiry, account_issue, complaint, praise,
    cancellation, general_inquiry, empty_message)
  sentiment: float          # -2.0 to +2.0
  sentiment_label: enum(very_negative, negative, neutral,
    positive, very_positive)
  urgency: enum(critical, high, medium, low)
  confidence: float         # 0.0 to 1.0
  entities: list[string]    # extracted entities (products, codes)
  language: string          # ISO 639-1 code
  channel_flags: dict       # channel-specific analysis flags
```

### Ticket

```
Ticket:
  id: string                # TICKET-YYYYMMDD-HHmmss-XXXX
  customer_id: string
  channel: enum
  priority: enum(P1, P2, P3, P4)
  category: string          # mapped from intent
  status: enum(open, escalated, resolved, closed)
  message: Message          # original message
  analysis: AnalysisResult  # analysis output
  escalation: EscalationDecision | null
  response: string | null   # generated response
  created_at: ISO-8601
  updated_at: ISO-8601
  audit_trail: list[AuditEntry]
```

### Escalation Decision

```
EscalationDecision:
  should_escalate: bool
  reason: string | null     # e.g., "cancellation_request"
  risk_level: enum(critical, high, medium, low)
  routing_team: string      # e.g., "retention", "billing"
  mandatory_rule_triggered: string | null
  confidence_below_threshold: bool
  customer_health_flags: list[string]
```

### Customer Profile

```
Customer:
  id: string
  name: string
  email: string | null
  phone: string | null
  preferred_channel: enum
  language: string
  vip: bool
  tags: list[string]
  first_contact: ISO-8601
  last_contact: ISO-8601
  total_interactions: int
  open_tickets: list[string]   # ticket IDs
  sentiment_trend: list[float] # last N sentiment scores
  notes: list[string]          # important context
```

### Conversation Memory

```
ConversationMemory:
  customer_id: string
  interaction_count: int
  channels_used: list[enum]
  open_issues: list[string]
  resolved_issues: list[string]
  overall_sentiment: float     # weighted average
  topics: list[string]
  summary: string              # 2-3 sentence natural language
  last_updated: ISO-8601
```

### Interaction Log

```
InteractionLog:
  id: string                   # unique interaction ID
  timestamp: ISO-8601
  customer_id: string
  channel: enum
  ticket_id: string
  pipeline_version: string     # "incubation-1.0"
  stages:
    analyze: StageResult
    create_ticket: StageResult
    get_history: StageResult
    search_kb: StageResult
    decide_escalation: StageResult
    generate_response: StageResult
    log_interaction: StageResult
    update_memory: StageResult
  outcome: enum(ai_resolved, escalated, partial, failed)
  total_duration_ms: int
  errors: list[ErrorEntry]
```

## Pipeline Contract

*(Full detail in [contracts/pipeline.md](contracts/pipeline.md))*

```
pipeline.process_message(message: Message) -> PipelineResult:

  Input: Message object with customer_id, channel, body, timestamp
  Output: PipelineResult with ticket, analysis, response, log

  Steps (sequential, fail-fast):
    1. analyze_message(message) -> AnalysisResult
    2. create_ticket(message, analysis) -> Ticket
    3. get_history(customer_id) -> CustomerHistory | None
    4. search_kb(analysis.intent, analysis.entities) -> list[KBResult]
    5. decide_escalation(analysis, history, ticket) -> EscalationDecision
    6. generate_response(channel, analysis, kb_results, escalation, history) -> str
    7. log_interaction(all_stage_results) -> InteractionLog
    8. update_memory(customer_id, interaction) -> ConversationMemory

  Error handling:
    - If any stage fails, log error and attempt graceful degradation
    - Ticket creation failure is FATAL (ticket-first principle)
    - Other stage failures produce partial results with error flags
```

---

# sp.plan — Phase 1: Incubation Task Breakdown

## 1. Overview

**Phase goal**: Build and validate a working Python prototype of the
complete 8-skill customer interaction pipeline across 3 channels.

**Key deliverables**:
1. `src/` — Complete pipeline implementation (8 skills + orchestrator)
2. `data/kb/` — Mock knowledge base (5+ articles)
3. `data/test-messages/` — Test message set (20+ messages across 3 channels)
4. `context/` — Reference documents (company profile, brand voice, escalation rules)
5. `discovery-log.md` — Edge case catalog (15+ entries)
6. Validated acceptance checklist (20 items)

---

## 2. Task Breakdown (Phased)

### Phase 1.1: Project Setup & Context Preparation

**Goal**: Establish project structure, reference documents, and
knowledge base so development can begin immediately.

| Task | Description | Deliverable |
|------|-------------|-------------|
| T001 | Create directory structure (`src/models/`, `src/skills/`, `data/kb/`, `data/tickets/`, `data/customers/`, `data/conversations/`, `data/logs/interactions/`, `data/logs/errors/`, `data/test-messages/email/`, `data/test-messages/whatsapp/`, `data/test-messages/web_form/`, `context/`) | Directories exist |
| T002 | Create `context/company-profile.md` — fictional company name, product description, support hours, team structure | File ready |
| T003 | Create `context/brand-voice.md` — tone guidelines per channel (Email: formal, WhatsApp: casual, Web Form: structured) with examples | File ready |
| T004 | Create `context/escalation-rules.md` — 7 mandatory rules, confidence threshold, customer health signals, team routing table | File ready |
| T005 | Create `data/kb/password-reset.md` — step-by-step password reset guide | KB article ready |
| T006 | Create `data/kb/billing-faq.md` — common billing questions and answers | KB article ready |
| T007 | Create `data/kb/product-features.md` — product feature descriptions | KB article ready |
| T008 | Create `data/kb/troubleshooting.md` — common issues and solutions | KB article ready |
| T009 | Create `data/kb/policies.md` — return policy, SLA, data handling | KB article ready |
| T010 | Create `discovery-log.md` at project root with template header | File ready |
| T011 | Create `src/__init__.py`, `src/models/__init__.py`, `src/skills/__init__.py` | Python packages initialized |

**Checkpoint**: All directories, context files, and KB articles exist.
Development can proceed.

---

### Phase 1.2: Core Prototype Development

**Goal**: Implement all 8 pipeline skills and the orchestrator.
Build models first, then skills in pipeline order, then orchestrator.

#### Models (parallelizable)

| Task | Description | File | FR |
|------|-------------|------|-----|
| T012 | Implement Message model — fields: customer_id, channel, body, subject, timestamp, thread_id, has_attachments, metadata. Include `from_dict()` and `to_dict()` methods. | `src/models/message.py` | FR-001 |
| T013 | Implement AnalysisResult model — fields: intent, sentiment, sentiment_label, urgency, confidence, entities, language, channel_flags. Include validation for enum fields. | `src/models/analysis.py` | FR-003, FR-004, FR-005 |
| T014 | Implement Ticket model — fields: id, customer_id, channel, priority, category, status, message, analysis, escalation, response, created_at, updated_at, audit_trail. Include ID generation (TICKET-YYYYMMDD-HHmmss-XXXX). | `src/models/ticket.py` | FR-002 |
| T015 | Implement Customer model — fields: id, name, email, phone, preferred_channel, language, vip, tags, first_contact, last_contact, total_interactions, open_tickets, sentiment_trend, notes. | `src/models/customer.py` | FR-007 |
| T016 | Implement InteractionLog model — fields: id, timestamp, customer_id, channel, ticket_id, pipeline_version, stages, outcome, total_duration_ms, errors. | `src/models/interaction_log.py` | FR-012 |

#### Skills (sequential — build in pipeline order)

| Task | Description | File | Skill | FR |
|------|-------------|------|-------|-----|
| T017 | Implement analyze_message skill — classify intent (10 categories), assess sentiment (-2 to +2), determine urgency (4 levels), extract entities, detect language, compute confidence score. Use keyword matching and rule-based heuristics. | `src/skills/analyze_message.py` | #1 | FR-003, FR-004, FR-005 |
| T018 | Implement create_ticket skill — generate unique ticket ID (TICKET-YYYYMMDD-HHmmss-XXXX), map urgency to priority (P1-P4), map intent to category, persist as JSON to `data/tickets/`. Handle ID collisions with retry. | `src/skills/create_ticket.py` | #2 | FR-002 |
| T019 | Implement get_history skill — load customer profile from `data/customers/{id}.json`, retrieve recent tickets, build conversation timeline, compute health signals (open ticket count, sentiment trend, escalation history), generate context summary. Handle missing customer (first contact). | `src/skills/get_history.py` | #3 | FR-007 |
| T020 | Implement search_kb skill — load KB articles from `data/kb/*.md`, extract keywords from analysis intent/entities, search articles by keyword matching, rank by term frequency, return top 3 results with source citations and relevance scores. Handle zero-result case. | `src/skills/search_kb.py` | #4 | FR-006, FR-014 |
| T021 | Implement decide_escalation skill — check 7 mandatory rules (short-circuit), check confidence threshold (<0.6), check customer health signals, compute risk score, determine routing team. Return structured EscalationDecision. | `src/skills/decide_escalation.py` | #5 | FR-008, FR-013 |
| T022 | Implement generate_response skill — select channel template, fill with personalization (name, issue, ticket), adapt tone/length per channel conventions, include KB citations when available, generate escalation acknowledgment when needed. Validate: no pricing/refund/legal content, ticket ref included, channel-appropriate length. | `src/skills/generate_response.py` | #6 | FR-009, FR-010, FR-013 |
| T023 | Implement log_interaction skill — create InteractionLog with all stage results, compute total duration, classify outcome (ai_resolved/escalated/partial/failed), persist to `data/logs/interactions/YYYY-MM-DD/`, update daily summary, separate error logs to `data/logs/errors/`. Append-only. | `src/skills/log_interaction.py` | #7 | FR-012 |
| T024 | Implement update_memory skill — load/create conversation memory for customer, append interaction record, update rolling summary (interaction count, channels, topics, sentiment), update customer profile (last contact, preferred channel, tags). Persist to `data/conversations/{customer_id}/`. | `src/skills/update_memory.py` | #8 | FR-011 |

#### Orchestrator & CLI

| Task | Description | File | FR |
|------|-------------|------|-----|
| T025 | Implement pipeline orchestrator — call all 8 skills in order, pass results forward, handle stage failures with graceful degradation (ticket failure = fatal, others = partial), time each stage, return PipelineResult. | `src/pipeline.py` | FR-001 |
| T026 | Implement CLI entry point — accept message JSON from file or stdin, parse into Message, run pipeline, print formatted result to stdout, handle errors to stderr. Support `--channel`, `--customer-id`, `--message` flags for quick testing. | `src/main.py` | FR-001, FR-015 |
| T027 | Implement empty/whitespace message handling — detect in analyze_message, classify as empty_message intent, generate appropriate "could not understand" response per channel. | `src/skills/analyze_message.py` (update) | FR-015 |

**Checkpoint**: All 8 skills implemented. Pipeline runs end-to-end
for a single message input. Manual test with one email message
confirms ticket creation, KB search, and response generation.

---

### Phase 1.3: Channel Simulation & Testing

**Goal**: Create comprehensive test message set and validate all
acceptance criteria across 3 channels.

| Task | Description | Deliverable |
|------|-------------|-------------|
| T028 | Create 7 email test messages: (1) password reset question, (2) billing inquiry, (3) product feature question, (4) bug report, (5) pricing question (escalation), (6) cancellation request (escalation), (7) empty message | `data/test-messages/email/*.json` |
| T029 | Create 7 WhatsApp test messages: (1) order status, (2) general question, (3) complaint, (4) legal threat (escalation), (5) billing dispute (escalation), (6) asks for human, (7) very long message | `data/test-messages/whatsapp/*.json` |
| T030 | Create 6 Web Form test messages: (1) technical issue, (2) feature request, (3) account issue, (4) praise, (5) safety concern (escalation), (6) mixed intent | `data/test-messages/web_form/*.json` |
| T031 | Create `context/sample-tickets.json` with 3 pre-existing tickets for cross-channel memory testing | Reference data ready |
| T032 | Create 2 pre-populated customer profiles in `data/customers/` for repeat-contact and cross-channel testing (US4 scenario) | Customer files ready |
| T033 | Run pipeline on all email test messages, verify: ticket created, correct channel tone, escalation triggers where expected | Email channel validated |
| T034 | Run pipeline on all WhatsApp test messages, verify: concise responses, casual tone, proper escalation | WhatsApp channel validated |
| T035 | Run pipeline on all Web Form test messages, verify: structured responses, next-steps, ticket reference | Web Form channel validated |
| T036 | Cross-channel test: submit same question on all 3 channels, compare responses for channel differentiation (SC-004) | Channel adaptation confirmed |
| T037 | Cross-channel memory test: process email from customer A, then WhatsApp from customer A about same issue — verify history reference (US4, SC-007) | Memory continuity confirmed |
| T038 | Escalation sweep: run all 7 mandatory escalation trigger messages, verify each triggers correct rule and team routing (SC-005) | Escalation rules validated |
| T039 | Confidence threshold test: create message that produces <0.6 confidence, verify escalation triggers | Confidence escalation validated |

**Checkpoint**: 20 test messages processed. All 3 channels produce
correct responses. Escalation rules validated. Cross-channel memory
demonstrated.

---

### Phase 1.4: Documentation & Discovery

**Goal**: Document all findings, finalize edge case catalog, and
prepare transition assessment.

| Task | Description | Deliverable |
|------|-------------|-------------|
| T040 | Update `discovery-log.md` with all edge cases found during testing (target: 15+ entries with date, context, resolution) | discovery-log.md populated |
| T041 | Run full acceptance checklist (20 items from spec Part 8) and document pass/fail for each | Acceptance results documented |
| T042 | Create `specs/001-cs-fte-prototype/quickstart.md` — how to run the prototype, sample commands, expected output | quickstart.md ready |
| T043 | Update `specs/001-cs-fte-prototype/spec.md` status from Draft to Validated (if acceptance passes) | Spec status updated |
| T044 | Create transition assessment: document which Phase 2 criteria are met and which need more work | Transition readiness documented |

**Checkpoint**: All documentation complete. Discovery log has 15+
edge cases. Acceptance checklist results documented. Prototype is
demonstrable.

---

## 3. Skill Usage Mapping

### Pipeline Execution Order

```
Input: Message (JSON)
  │
  ├─ 1. analyze_message.py ──→ AnalysisResult
  │     [intent, sentiment, urgency, confidence, entities]
  │
  ├─ 2. create_ticket.py ────→ Ticket
  │     [ticket ID, priority, category, persisted to data/tickets/]
  │
  ├─ 3. get_history.py ──────→ CustomerHistory | None
  │     [prior tickets, sentiment trend, health signals]
  │
  ├─ 4. search_kb.py ────────→ list[KBResult]
  │     [ranked KB matches with citations]
  │
  ├─ 5. decide_escalation.py ─→ EscalationDecision
  │     [should_escalate, reason, team, risk_level]
  │
  ├─ 6. generate_response.py ─→ Response (string)
  │     [channel-adapted, personalized, ticket ref included]
  │
  ├─ 7. log_interaction.py ──→ InteractionLog
  │     [all stages logged, duration, outcome classified]
  │
  └─ 8. update_memory.py ────→ ConversationMemory
        [customer context updated for next interaction]

Output: PipelineResult (ticket, response, log, memory)
```

### Skill-to-Agent-Skill Mapping

| Python Skill | Agent Skill Definition | Key File |
|---|---|---|
| `analyze_message.py` | `.claude/skills/analyze-customer-message.md` | `src/skills/analyze_message.py` |
| `create_ticket.py` | `.claude/skills/create-ticket.md` | `src/skills/create_ticket.py` |
| `get_history.py` | `.claude/skills/get-customer-history.md` | `src/skills/get_history.py` |
| `search_kb.py` | `.claude/skills/search-knowledge-base.md` | `src/skills/search_kb.py` |
| `decide_escalation.py` | `.claude/skills/decide-escalation.md` | `src/skills/decide_escalation.py` |
| `generate_response.py` | `.claude/skills/generate-channel-response.md` | `src/skills/generate_response.py` |
| `log_interaction.py` | `.claude/skills/log-interaction.md` | `src/skills/log_interaction.py` |
| `update_memory.py` | `.claude/skills/update-conversation-memory.md` | `src/skills/update_memory.py` |

---

## 4. Testing Strategy

### Manual Testing Approach

All testing in Phase 1 is manual via CLI. Run the pipeline with
each test message and verify output.

```bash
# Single message test
python src/main.py --channel email --customer-id "cust-001" \
  --message "How do I reset my password?"

# From file
python src/main.py < data/test-messages/email/01-password-reset.json

# Batch test (all messages in directory)
for f in data/test-messages/email/*.json; do
  python src/main.py < "$f"
done
```

### Test Cases Matrix

| # | Category | Channel | Input Description | Expected Outcome | SC |
|---|----------|---------|-------------------|------------------|----|
| TC01 | Normal flow | Email | Password reset question | Formal response, KB match, ticket created | SC-001, SC-002 |
| TC02 | Normal flow | Email | Billing FAQ | Formal response, KB match, ticket created | SC-001, SC-003 |
| TC03 | Normal flow | Email | Product feature question | Formal response, KB match | SC-001, SC-003 |
| TC04 | Normal flow | Email | Bug report | Formal response, KB match | SC-001 |
| TC05 | Normal flow | WhatsApp | Order status | Concise casual response, ticket created | SC-001, SC-004 |
| TC06 | Normal flow | WhatsApp | General question | Concise casual response | SC-001, SC-004 |
| TC07 | Normal flow | Web Form | Technical issue | Structured response, next-steps | SC-001, SC-004 |
| TC08 | Normal flow | Web Form | Feature request | Structured acknowledgment | SC-001 |
| TC09 | Escalation | Email | Pricing question | Escalated, acknowledgment response | SC-005 |
| TC10 | Escalation | Email | Cancellation request | Escalated to retention | SC-005 |
| TC11 | Escalation | WhatsApp | Legal threat | Escalated to management | SC-005 |
| TC12 | Escalation | WhatsApp | Billing dispute | Escalated to billing | SC-005 |
| TC13 | Escalation | WhatsApp | Asks for human | Escalated to general support | SC-005 |
| TC14 | Escalation | Web Form | Safety concern | Escalated to management | SC-005 |
| TC15 | Edge case | Email | Empty message | Graceful "could not understand" | SC-006 |
| TC16 | Edge case | WhatsApp | Very long message | Processed, concise response | SC-006 |
| TC17 | Edge case | Web Form | Mixed intent | Primary intent classified | SC-006 |
| TC18 | Channel diff | All 3 | Same question all channels | Observable channel adaptation | SC-004 |
| TC19 | Memory | Email→WhatsApp | Repeat contact different channel | History referenced | SC-007 |
| TC20 | Logging | Any | Any message | Full stage-by-stage log | SC-008 |

### Success Verification

- **SC-001**: Run TC01-TC08 across all 3 channels — all produce
  correct responses
- **SC-002**: After all tests, count tickets in `data/tickets/` —
  MUST equal number of messages processed
- **SC-003**: Of TC01-TC08, count KB-grounded responses — target
  85%+ accuracy
- **SC-004**: Compare TC18 outputs — email longest/formal, WhatsApp
  shortest/casual, web form structured
- **SC-005**: Run TC09-TC14 — all 7 rules trigger correctly
- **SC-006**: Review discovery-log.md — 15+ entries
- **SC-007**: Run TC19 — response references prior ticket
- **SC-008**: Check `data/logs/interactions/` — log exists for every
  test
- **SC-009**: Count escalated vs total — should be 15-40%

---

## 5. Edge Cases & Risk Mitigation

| # | Edge Case | Handling Strategy | Priority |
|---|-----------|-------------------|----------|
| EC01 | Empty/whitespace message | Detect in analyze_message, return empty_message intent, generate "could not understand" per channel | HIGH |
| EC02 | Non-English message | Detect language, flag in analysis, respond in English with note about language support | MEDIUM |
| EC03 | Extremely long message (5000+ words) | Truncate to first 2000 chars for analysis, process normally, log truncation | LOW |
| EC04 | Mixed intent (praise + complaint) | Use primary intent (highest urgency/most actionable), note secondary in analysis | MEDIUM |
| EC05 | Zero KB results | Flag low confidence, suggest escalation path, generate honest "I don't have info" response | HIGH |
| EC06 | Rapid multi-channel contact | Process each message independently; memory catches up on subsequent messages | LOW |
| EC07 | Ticket ID collision | Retry with new random suffix (max 3 attempts) | LOW |
| EC08 | Attachments indicated | Note in analysis, include "we received your attachment" in response, but don't process content | LOW |
| EC09 | Corrupted/missing customer file | Treat as first contact, create new profile, log warning | MEDIUM |
| EC10 | Profanity/abuse | Detect in analysis, flag urgency as high, respond professionally, consider escalation | MEDIUM |
| EC11 | Critical urgency + positive sentiment | Trust urgency classification over sentiment for escalation decisions | LOW |
| EC12 | Message references ticket number | Extract ticket number, attempt to link to existing ticket in get_history | MEDIUM |
| EC13 | Confidence exactly at 0.6 | Treat as above threshold (no escalation) — threshold is strictly less-than | LOW |
| EC14 | Spam messages | Classify as general_inquiry, low priority, generate brief response | LOW |
| EC15 | Repeat escalation (3+ times) | Flag in customer health, escalate with high priority, include escalation history in routing | MEDIUM |

### Risk Mitigation

| Risk | Impact | Mitigation |
|------|--------|------------|
| Keyword-based analysis produces inaccurate intent | Medium | Extensive test set; document failures in discovery-log; iterate heuristics |
| KB search misses relevant articles | Medium | Keep KB small and focused; test search against all articles; improve keywords |
| Channel adaptation feels artificial | Low | Review example outputs from spec; iterate templates based on testing |
| Ticket ID collisions under rapid testing | Low | Retry mechanism with random suffix; millisecond timestamp granularity |
| Discovery-log falls behind | Medium | Add logging reminders to each phase checkpoint; review at end of each session |

---

## 6. Deliverables Checklist

| # | Deliverable | Acceptance Criteria | Phase |
|---|-------------|---------------------|-------|
| D01 | Directory structure | All directories from Project Structure exist | 1.1 |
| D02 | Context documents | company-profile.md, brand-voice.md, escalation-rules.md created with content | 1.1 |
| D03 | Knowledge base | 5 articles in data/kb/ covering password reset, billing, features, troubleshooting, policies | 1.1 |
| D04 | Data models | 5 models implemented with from_dict/to_dict | 1.2 |
| D05 | Pipeline skills (8) | All 8 skills implemented and callable | 1.2 |
| D06 | Pipeline orchestrator | pipeline.py calls all 8 skills in order, handles failures | 1.2 |
| D07 | CLI entry point | main.py accepts input and produces formatted output | 1.2 |
| D08 | Test messages (20+) | 7 email + 7 WhatsApp + 6 web form messages covering normal, escalation, edge cases | 1.3 |
| D09 | Email channel validation | 7 email tests pass with formal responses and ticket creation | 1.3 |
| D10 | WhatsApp channel validation | 7 WhatsApp tests pass with concise casual responses | 1.3 |
| D11 | Web Form channel validation | 6 web form tests pass with structured responses | 1.3 |
| D12 | Channel differentiation | Same question on 3 channels produces observably different responses | 1.3 |
| D13 | Escalation validation | All 7 mandatory rules trigger correctly | 1.3 |
| D14 | Cross-channel memory | Repeat contact on different channel references prior interaction | 1.3 |
| D15 | Discovery log | 15+ edge cases documented with date, context, resolution | 1.4 |
| D16 | Quickstart guide | quickstart.md explains how to run and test the prototype | 1.4 |
| D17 | Acceptance checklist | All 20 items from spec Part 8 verified | 1.4 |

---

## 7. Transition Readiness Criteria

Before moving to Phase 2 (Specialization), ALL of the following
MUST be met:

| # | Criterion | Source | Verification |
|---|-----------|--------|--------------|
| TR01 | Working prototype handles all 3 channels | Constitution | Run test set; all 3 channel types produce valid responses |
| TR02 | At least 20 edge cases documented | Constitution (target 20) | Count entries in discovery-log.md |
| TR03 | Clear escalation rules finalized | Constitution | All 7 rules tested and documented in escalation-rules.md |
| TR04 | Channel-specific response patterns identified | Constitution | Channel comparison matrix validated through testing |
| TR05 | MCP-style tools defined and tested | Constitution | All 8 agent skills have matching Python implementations |
| TR06 | All 8 agent skills functional | Constitution | Pipeline runs end-to-end with all 8 skills |
| TR07 | Spec completed and validated | Constitution | spec.md status updated to Validated |
| TR08 | Human review and sign-off | Constitution | User confirms prototype quality is sufficient |
| TR09 | SC-001 through SC-009 met | Spec | All 9 success criteria verified |
| TR10 | 85%+ KB-grounded response accuracy | Spec SC-003 | Test with 20-message set, count correct responses |
| TR11 | Escalation rate 15-40% | Spec SC-009 | Calculate from test results |

**Phase 2 focus areas** (informed by Phase 1 discoveries):
- Production architecture decisions (FastAPI, database, deployment)
- Live channel integrations (Gmail API, WhatsApp Business API)
- Enhanced NLP for intent classification
- Vector-based knowledge search
- CI/CD pipeline and automated testing
