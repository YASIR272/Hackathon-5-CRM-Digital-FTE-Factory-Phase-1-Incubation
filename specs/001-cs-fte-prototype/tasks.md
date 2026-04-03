# Tasks: Customer Success FTE Prototype

**Input**: Design documents from `/specs/001-cs-fte-prototype/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/pipeline.md

**Tests**: Not explicitly requested in spec — tests are OMITTED. Validation is manual via CLI per plan.md testing strategy.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Task List Overview

- **Total tasks**: 44
- **Setup**: 11 tasks (T001-T011)
- **Foundational**: 5 tasks (T012-T016) — shared models, BLOCKS all user stories
- **US1 (Email Pipeline)**: 12 tasks (T017-T028) — MVP
- **US2 (WhatsApp Channel)**: 3 tasks (T029-T031)
- **US3 (Web Form Channel)**: 3 tasks (T032-T034)
- **US4 (Cross-Channel Memory)**: 3 tasks (T035-T037)
- **US5 (Escalation Validation)**: 3 tasks (T038-T040)
- **Polish**: 4 tasks (T041-T044)

---

## Phase 1: Setup (Project Initialization)

**Purpose**: Create directory structure, context documents, knowledge base, and Python package files.

- [ ] T001 Create full directory structure: src/models/, src/skills/, data/kb/, data/tickets/, data/customers/, data/conversations/, data/logs/interactions/, data/logs/errors/, data/test-messages/email/, data/test-messages/whatsapp/, data/test-messages/web_form/, context/
- [ ] T002 [P] Create company context document in context/company-profile.md — fictional company "CloudSync Technologies", SaaS product, support hours 9am-6pm EST, team structure (General Support, Billing, Retention, Customer Success, Management)
- [ ] T003 [P] Create channel brand voice guidelines in context/brand-voice.md — Email (formal, 150-400 words, Dear/Best regards), WhatsApp (casual, 50-150 words, Hi!/emoji-ok), Web Form (structured, 100-250 words, Hello/Thank you) with example responses per channel
- [ ] T004 [P] Create escalation reference document in context/escalation-rules.md — 7 mandatory triggers with risk levels and routing teams, confidence threshold 0.6, customer health signals, escalation response behavior rules
- [ ] T005 [P] Create KB article in data/kb/password-reset.md — step-by-step password reset guide with 5 steps, troubleshooting tips for common issues (link not received, expired link)
- [ ] T006 [P] Create KB article in data/kb/billing-faq.md — 6+ common billing questions (payment methods, invoice access, plan changes, refund policy note pointing to escalation, billing cycle, cancellation process note)
- [ ] T007 [P] Create KB article in data/kb/product-features.md — CloudSync product features (file sync, sharing, collaboration, integrations, mobile app) with brief descriptions
- [ ] T008 [P] Create KB article in data/kb/troubleshooting.md — 5+ common issues (sync failures, login problems, slow performance, file conflicts, storage quota) with solutions
- [ ] T009 [P] Create KB article in data/kb/policies.md — return/refund policy (escalation required), SLA summary, data handling/privacy overview, acceptable use
- [ ] T010 [P] Create discovery log template in discovery-log.md — header with purpose, format template (date, context, edge case description, resolution status, category), initial entries section
- [ ] T011 [P] Create Python package init files: src/__init__.py, src/models/__init__.py, src/skills/__init__.py — each with appropriate __all__ exports

**Checkpoint**: All directories exist, 5 KB articles ready, 3 context docs ready, Python packages initialized. Development can begin.

---

## Phase 2: Foundational (Shared Models — BLOCKS All User Stories)

**Purpose**: Implement data models that ALL user stories depend on. No user story work can begin until these are complete.

**CRITICAL**: These models are used by every skill in the pipeline. They MUST be complete before Phase 3+.

- [ ] T012 [P] Create Message model in src/models/message.py — fields: customer_id, channel (enum: email/whatsapp/web_form), body, subject, timestamp, thread_id, has_attachments, metadata. Include from_dict(data) classmethod and to_dict() method. Validate channel enum. Handle missing optional fields with defaults.
- [ ] T013 [P] Create AnalysisResult model in src/models/analysis.py — fields: intent (10-category enum), sentiment (float -2.0 to +2.0), sentiment_label (5-level enum), urgency (4-level enum), confidence (float 0.0-1.0), entities (list), language (str), channel_flags (dict). Include from_dict/to_dict. Validate all enums and ranges.
- [ ] T014 [P] Create Ticket model in src/models/ticket.py — fields: id (TICKET-YYYYMMDD-HHmmss-XXXX format), customer_id, channel, priority (P1-P4 mapped from urgency), category (from intent), status (open/escalated/resolved/closed), message, analysis, escalation, response, created_at, updated_at, audit_trail. Include generate_id() static method with collision-retry (max 3 attempts). Include from_dict/to_dict.
- [ ] T015 [P] Create Customer model in src/models/customer.py — fields: id, name, email, phone, preferred_channel, language, vip (bool), tags (list), first_contact, last_contact, total_interactions, open_tickets (list), sentiment_trend (list[float]), notes (list). Include from_dict/to_dict. Handle first-contact creation with sensible defaults.
- [ ] T016 [P] Create InteractionLog model in src/models/interaction_log.py — fields: id, timestamp, customer_id, channel, ticket_id, pipeline_version ("incubation-1.0"), stages (dict of StageResult: status/duration_ms/output_summary), outcome (ai_resolved/escalated/partial/failed), total_duration_ms, errors (list). Include from_dict/to_dict.

**Checkpoint**: All 5 models implemented with from_dict/to_dict, enum validation, and ID generation. Import test: `from src.models.message import Message` succeeds.

---

## Phase 3: User Story 1 — Single-Channel Email Inquiry Resolution (Priority: P1) MVP

**Goal**: Complete end-to-end pipeline that processes an email message through all 8 skills and produces a formal email response with ticket reference.

**Independent Test**: Run `python src/main.py --channel email --customer-id "cust-001" --message "How do I reset my password?"` — verify ticket created in data/tickets/, formal email response printed, log written to data/logs/interactions/, memory updated in data/conversations/.

### Implementation for User Story 1

- [ ] T017 [US1] Implement analyze_message skill in src/skills/analyze_message.py — classify intent into 10 categories using keyword matching (map keyword lists to each intent), assess sentiment using positive/negative word lists and scoring, determine urgency based on keyword signals, extract entities (product names, error codes), detect language, compute confidence score. Handle empty/whitespace messages (return empty_message intent with confidence 1.0). Return AnalysisResult dict.
- [ ] T018 [US1] Implement create_ticket skill in src/skills/create_ticket.py — generate unique ticket ID using TICKET-YYYYMMDD-HHmmss-XXXX format (4-char random alphanumeric suffix), map urgency→priority (critical→P1, high→P2, medium→P3, low→P4), map intent→category, create Ticket object, persist as JSON to data/tickets/{ticket_id}.json. Ensure data/tickets/ directory exists. Handle ID collision with retry (max 3). Return ticket dict.
- [ ] T019 [US1] Implement get_history skill in src/skills/get_history.py — load customer profile from data/customers/{customer_id}.json, scan data/tickets/ for tickets matching customer_id, load conversation memory from data/conversations/{customer_id}/summary.json, compute health signals (open ticket count, sentiment trend, escalation history), generate 2-3 sentence context summary. Return None for first-time customers (file not found). Return history dict.
- [ ] T020 [US1] Implement search_kb skill in src/skills/search_kb.py — load all *.md files from data/kb/, extract query keywords from analysis intent and entities, search each article by keyword substring matching, rank results by term frequency (count keyword hits per article), return top 3 results with: source filename, matched section, relevance score, snippet (max 500 chars). Return empty list if no matches.
- [ ] T021 [US1] Implement decide_escalation skill in src/skills/decide_escalation.py — check 7 mandatory rules in order (cancellation→retention, critical urgency→customer_success, very_negative+repeat→customer_success, legal→management, safety→management, human_request→general_support, billing_dispute→billing), short-circuit on first match. Then check confidence<0.6→escalate to general_support. Then check customer health (3+ open tickets, declining sentiment, prior escalation, VIP). Return EscalationDecision dict with should_escalate, reason, risk_level, routing_team, mandatory_rule_triggered, confidence_below_threshold, customer_health_flags.
- [ ] T022 [US1] Implement generate_response skill in src/skills/generate_response.py — determine response type (full_resolution, partial_with_followup, escalation_acknowledgment, honest_unknown). Select email channel template: greeting "Dear {name},", body with numbered steps from KB results, ticket reference "Reference: TICKET-...", sign-off "Best regards, Customer Success Team". Target 150-400 words. Include KB citations. For escalation: acknowledge and indicate specialist follow-up. Validate: no pricing/refund/legal content, ticket ref present, length in range.
- [ ] T023 [US1] Implement log_interaction skill in src/skills/log_interaction.py — create InteractionLog with all 8 stage results, compute total_duration_ms by summing stage durations, classify outcome (ai_resolved if no escalation and response generated, escalated if should_escalate, partial if some stages failed, failed if ticket creation failed). Persist to data/logs/interactions/YYYY-MM-DD/{interaction_id}.json (create date directory if needed). Update daily summary at data/logs/interactions/YYYY-MM-DD/summary.json (increment counters). Write error logs to data/logs/errors/ if any stage failed. Print summary to stderr. Append-only.
- [ ] T024 [US1] Implement update_memory skill in src/skills/update_memory.py — load or create conversation memory at data/conversations/{customer_id}/summary.json. Update rolling summary: increment interaction_count, add channel to channels_used, update open/resolved issues, recalculate overall_sentiment (weighted average of last 10), add new topics (prune at 50), regenerate 2-3 sentence summary. Update customer profile at data/customers/{customer_id}.json: set last_contact, update preferred_channel, add tags. Create directories if needed.
- [ ] T025 [US1] Implement pipeline orchestrator in src/pipeline.py — define process_message(message_dict) function that calls all 8 skills sequentially: analyze→create_ticket→get_history→search_kb→decide_escalation→generate_response→log_interaction→update_memory. Time each stage with time.time(). Handle errors: ticket creation failure is FATAL (raise exception), other failures produce partial results with error flags. Return PipelineResult dict with success, ticket_id, response, escalated, outcome, stages, total_duration_ms, errors.
- [ ] T026 [US1] Implement CLI entry point in src/main.py — parse arguments: --channel, --customer-id, --message (inline text), --file (JSON file path), --help. Also accept JSON from stdin. Build Message dict from input. Call pipeline.process_message(). Print formatted output to stdout (ticket ID, channel, outcome, response text, stage timing summary). Print errors to stderr. Exit code 0=success, 1=error. Handle missing required fields with clear error messages.
- [ ] T027 [US1] Create 7 email test messages in data/test-messages/email/ — JSON files: 01-password-reset.json (question about password reset), 02-billing-inquiry.json (billing FAQ), 03-product-feature.json (feature question), 04-bug-report.json (sync issue), 05-pricing-question.json (pricing — should escalate), 06-cancellation-request.json (cancel account — should escalate), 07-empty-message.json (empty body — edge case). Each file: {"customer_id":"cust-XXX","channel":"email","body":"...","subject":"...","timestamp":"2026-03-27T...Z"}
- [ ] T028 [US1] Run pipeline on all 7 email test messages and verify: (1) ticket created in data/tickets/ for each, (2) formal email tone with greeting/sign-off, (3) KB results cited for known topics, (4) pricing question triggers escalation, (5) cancellation triggers escalation to retention, (6) empty message handled gracefully, (7) logs written to data/logs/interactions/. Document any edge cases found in discovery-log.md.

**Checkpoint**: Full pipeline works end-to-end for email channel. 7 test messages processed. Tickets, logs, and memory all persisted. This is the MVP.

---

## Phase 4: User Story 2 — WhatsApp Conversational Exchange (Priority: P2)

**Goal**: Add WhatsApp channel template to generate_response skill. Validate concise, casual responses differ from email.

**Independent Test**: Run pipeline with WhatsApp-tagged message. Verify response is under 150 words, casual tone, includes #TICKET-... format.

### Implementation for User Story 2

- [ ] T029 [US2] Add WhatsApp channel template to src/skills/generate_response.py — greeting "Hi {name}!", body concise with arrow separators (→) instead of numbered steps, no sign-off or brief only, ticket reference "#TICKET-...", emoji allowed, target 50-150 words. Validate length under 300 chars where possible.
- [ ] T030 [US2] Create 7 WhatsApp test messages in data/test-messages/whatsapp/ — JSON files: 01-order-status.json (order status question), 02-general-question.json (product question), 03-complaint.json (complaint about service), 04-legal-threat.json (legal mention — escalate), 05-billing-dispute.json (billing with amount — escalate), 06-ask-for-human.json (wants human agent — escalate), 07-very-long-message.json (5000+ char message — edge case). Each with channel:"whatsapp".
- [ ] T031 [US2] Run pipeline on all 7 WhatsApp test messages and verify: (1) responses are concise (under 150 words), (2) casual tone differs from email, (3) #TICKET-... format used, (4) escalation triggers work same as email, (5) very long message is handled. Run same question ("How do I reset my password?") on both email and WhatsApp — compare and confirm observable channel adaptation. Document edge cases in discovery-log.md.

**Checkpoint**: WhatsApp channel produces concise casual responses. Same question on email vs WhatsApp shows clear differentiation.

---

## Phase 5: User Story 3 — Web Form Structured Support Request (Priority: P3)

**Goal**: Add Web Form channel template. Validate structured responses with next-steps.

**Independent Test**: Run pipeline with web_form-tagged message. Verify structured format with numbered steps, ticket reference, and next-steps section.

### Implementation for User Story 3

- [ ] T032 [US3] Add Web Form channel template to src/skills/generate_response.py — greeting "Hello {name},", ticket reference upfront "Your ticket: TICKET-...", body with numbered steps and section headers, next-steps section at bottom, sign-off "Thank you, Customer Success Team", target 100-250 words. No emoji.
- [ ] T033 [US3] Create 6 Web Form test messages in data/test-messages/web_form/ — JSON files: 01-technical-issue.json (sync problem), 02-feature-request.json (feature request), 03-account-issue.json (account access), 04-praise.json (positive feedback), 05-safety-concern.json (mentions self-harm — escalate), 06-mixed-intent.json (praise + complaint). Each with channel:"web_form".
- [ ] T034 [US3] Run pipeline on all 6 Web Form test messages and verify: (1) structured format with numbered steps, (2) ticket reference upfront, (3) next-steps present, (4) safety concern triggers escalation to management, (5) mixed intent handled. Run channel comparison: same question on all 3 channels — confirm email longest/formal, WhatsApp shortest/casual, web form structured with next-steps (SC-004). Document edge cases in discovery-log.md.

**Checkpoint**: All 3 channels produce correct, differentiated responses. Channel comparison test passes (SC-004).

---

## Phase 6: User Story 4 — Cross-Channel Repeat Contact (Priority: P4)

**Goal**: Validate that conversation memory enables cross-channel context continuity.

**Independent Test**: Process email from customer A, then WhatsApp from customer A about same issue — verify response references prior ticket.

### Implementation for User Story 4

- [ ] T035 [US4] Create 2 pre-populated customer profiles in data/customers/ — cust-repeat-001.json (customer with 2 prior interactions, 1 open ticket, email as preferred channel), cust-repeat-002.json (VIP customer with 4 prior interactions, declining sentiment trend, multiple channels used). Include realistic data matching Customer model schema.
- [ ] T036 [US4] Create cross-channel test sequence in data/test-messages/ — email/08-repeat-customer-email.json (cust-repeat-001 asks about sync issue via email) and whatsapp/08-repeat-customer-whatsapp.json (same cust-repeat-001 follows up on same issue via WhatsApp). Messages reference same topic.
- [ ] T037 [US4] Execute cross-channel memory test: (1) run pipeline on email message from cust-repeat-001, (2) verify ticket and memory created, (3) run pipeline on WhatsApp message from same customer, (4) verify response references prior email ticket and interaction history, (5) verify conversation memory updated with both channels. Confirm SC-007. Document edge cases in discovery-log.md.

**Checkpoint**: Cross-channel memory works — repeat contact on different channel references prior interaction and existing ticket.

---

## Phase 7: User Story 5 — Escalation to Human Agent (Priority: P5)

**Goal**: Validate all 7 mandatory escalation rules trigger correctly with proper team routing and acknowledgment responses.

**Independent Test**: Submit 7 messages (one per mandatory rule) — verify each triggers escalation with correct team routing.

### Implementation for User Story 5

- [ ] T038 [US5] Create dedicated escalation test messages in data/test-messages/ — 7 messages across channels: escalation-01-cancellation.json (email, "I want to cancel my account"), escalation-02-critical.json (whatsapp, urgent system down), escalation-03-negative-repeat.json (email from cust-repeat-002 with very negative sentiment), escalation-04-legal.json (web_form, "I will contact my lawyer"), escalation-05-safety.json (whatsapp, self-harm mention), escalation-06-human-request.json (email, "Let me speak to a human"), escalation-07-billing-dispute.json (web_form, "I was charged $500 incorrectly").
- [ ] T039 [US5] Run escalation sweep: process all 7 escalation test messages and verify each produces: (1) should_escalate=true, (2) correct mandatory_rule_triggered, (3) correct routing_team (retention/customer_success/management/general_support/billing), (4) appropriate risk_level, (5) channel-appropriate acknowledgment response (not resolution). Confirm SC-005 (100% mandatory escalation accuracy). Document any failures in discovery-log.md.
- [ ] T040 [US5] Run confidence threshold test: create message with ambiguous/unclear content that should produce confidence<0.6, process through pipeline, verify escalation triggers with reason "low_confidence" and routing to general_support. Also verify escalation rate across full test set is 15-40% (SC-009). Document in discovery-log.md.

**Checkpoint**: All 7 mandatory escalation rules trigger correctly. Confidence-based escalation works. Escalation rate is within expected range.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, acceptance verification, and transition readiness.

- [ ] T041 Update discovery-log.md with all edge cases found across all phases — target 15+ entries minimum (SC-006), each with date, context, description, resolution status, and category
- [ ] T042 Run full acceptance checklist from spec Part 8 (20 items) — execute each check, document pass/fail results in specs/001-cs-fte-prototype/checklists/acceptance-results.md
- [ ] T043 Update specs/001-cs-fte-prototype/spec.md status from "Draft" to "Validated" if all acceptance items pass; update quickstart.md with actual tested commands and output
- [ ] T044 Create transition assessment in specs/001-cs-fte-prototype/transition-assessment.md — evaluate all 11 transition criteria (TR01-TR11), document which are met, note any gaps, recommend Phase 2 focus areas based on discoveries

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on T001 and T011 (directory structure and Python packages)
- **US1 (Phase 3)**: Depends on Phase 2 completion — BLOCKS until all 5 models exist
- **US2 (Phase 4)**: Depends on T022 (generate_response exists from US1) — adds WhatsApp template
- **US3 (Phase 5)**: Depends on T022 (generate_response exists from US1) — adds Web Form template
- **US4 (Phase 6)**: Depends on T024 (update_memory from US1) and T019 (get_history from US1)
- **US5 (Phase 7)**: Depends on T021 (decide_escalation from US1) — validates escalation rules
- **Polish (Phase 8)**: Depends on all user stories being complete

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2 only — self-contained MVP
- **US2 (P2)**: Depends on US1 (extends generate_response.py)
- **US3 (P3)**: Depends on US1 (extends generate_response.py), can parallel with US2
- **US4 (P4)**: Depends on US1 (uses memory and history skills)
- **US5 (P5)**: Depends on US1 (uses escalation skill), can parallel with US2/US3

### Within Each User Story

- Models before skills (Phase 2 provides all models)
- Skills before orchestrator
- Orchestrator before CLI
- Core implementation before test messages
- Test messages before validation runs
- Validation before checkpoint sign-off

### Parallel Opportunities

- All Setup tasks T002-T011 marked [P] can run in parallel
- All Foundational tasks T012-T016 marked [P] can run in parallel
- US2 and US3 can run in parallel (both extend generate_response.py but different sections)
- US4 and US5 can run in parallel (different skills, no file conflicts)
- Within US1: T017-T024 are sequential (pipeline skill order), T027 can parallel with T025-T026

---

## Parallel Example: User Story 1

```bash
# Phase 2 — Launch all models in parallel:
Task: "Create Message model in src/models/message.py"
Task: "Create AnalysisResult model in src/models/analysis.py"
Task: "Create Ticket model in src/models/ticket.py"
Task: "Create Customer model in src/models/customer.py"
Task: "Create InteractionLog model in src/models/interaction_log.py"

# US1 — Skills must be sequential (pipeline data flow):
Task: "Implement analyze_message in src/skills/analyze_message.py"
Task: "Implement create_ticket in src/skills/create_ticket.py"
# ... (each depends on prior skill's output shape)

# US1 — Test messages can parallel with orchestrator:
Task: "Create email test messages" (parallel)
Task: "Implement pipeline orchestrator" (parallel)
Task: "Implement CLI entry point" (sequential after orchestrator)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T011)
2. Complete Phase 2: Foundational models (T012-T016)
3. Complete Phase 3: User Story 1 (T017-T028)
4. **STOP and VALIDATE**: Test email pipeline independently
5. Demo: Single email message → full pipeline → formal response

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add US1 → Test independently → **MVP! Email pipeline works**
3. Add US2 → Test WhatsApp → **2 channels working**
4. Add US3 → Test Web Form → **All 3 channels working**
5. Add US4 → Test cross-channel memory → **Memory validated**
6. Add US5 → Test escalation rules → **Safety validated**
7. Polish → Full acceptance → **Phase 1 complete**

Each story adds value without breaking previous stories.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable after US1 (MVP)
- Verify outputs after each task or logical group
- Commit after each phase checkpoint
- Stop at any checkpoint to validate story independently
- discovery-log.md should be updated continuously, not just in Phase 8
