# sp.tasks - Phase 1: Incubation (Customer Success FTE)

**Branch**: `001-cs-fte-prototype`
**Plan**: [specs/001-cs-fte-prototype/plan.md](001-cs-fte-prototype/plan.md)
**Spec**: [specs/001-cs-fte-prototype/spec.md](001-cs-fte-prototype/spec.md)
**Detailed SDD tasks**: [specs/001-cs-fte-prototype/tasks.md](001-cs-fte-prototype/tasks.md)

---

## Task List Overview

- **Total tasks**: 25
- **Sub-Phase 1 (Setup)**: 5 tasks
- **Sub-Phase 2 (Core Development)**: 12 tasks
- **Sub-Phase 3 (Testing & Simulation)**: 5 tasks
- **Sub-Phase 4 (Documentation & Discovery)**: 3 tasks
- **MVP**: Tasks 001-017 (Setup + Core + first email test)

---

## Sub-Phase 1.1: Setup & Context Preparation (TASK-001 to TASK-005)

---

**TASK-001: Create project directory structure**

- **Description**: Create the complete directory tree for the prototype: `src/models/`, `src/skills/`, `data/kb/`, `data/tickets/`, `data/customers/`, `data/conversations/`, `data/logs/interactions/`, `data/logs/errors/`, `data/test-messages/email/`, `data/test-messages/whatsapp/`, `data/test-messages/web_form/`, `context/`. Also create Python package init files: `src/__init__.py`, `src/models/__init__.py`, `src/skills/__init__.py` with appropriate `__all__` exports.
- **Dependencies**: None
- **Skills to use**: None
- **Files to create or modify**:
  - All directories listed above
  - `src/__init__.py`
  - `src/models/__init__.py`
  - `src/skills/__init__.py`
- **Verification**: Run `ls src/models/ src/skills/ data/kb/ data/tickets/ context/` — all directories exist. `python -c "import src; import src.models; import src.skills"` — no import errors.
- **Estimated effort**: small

---

**TASK-002: Create context documents (company profile, brand voice, escalation rules)**

- **Description**: Create 3 reference documents that the pipeline skills will use:
  1. `context/company-profile.md` — Fictional company "CloudSync Technologies", SaaS file sync/collaboration product, support hours 9am-6pm EST, team structure (General Support, Billing, Retention, Customer Success, Management).
  2. `context/brand-voice.md` — Channel-specific tone guidelines with example responses. Email: formal, 150-400 words, "Dear/Best regards". WhatsApp: casual, 50-150 words, "Hi!", emoji-ok. Web Form: structured, 100-250 words, "Hello/Thank you".
  3. `context/escalation-rules.md` — 7 mandatory escalation triggers with risk levels and routing teams, confidence threshold 0.6, customer health signals (3+ open tickets, declining sentiment, VIP), escalation response behavior rules.
- **Dependencies**: TASK-001
- **Skills to use**: None (reference content creation)
- **Files to create or modify**:
  - `context/company-profile.md`
  - `context/brand-voice.md`
  - `context/escalation-rules.md`
- **Verification**: All 3 files exist with substantive content. Each file is 50+ lines. Escalation rules doc lists all 7 triggers with routing teams.
- **Estimated effort**: medium

---

**TASK-003: Create knowledge base articles (5 articles)**

- **Description**: Create 5 Markdown articles in `data/kb/` that the `search_kb` skill will search:
  1. `password-reset.md` — Step-by-step password reset guide (5 steps), troubleshooting (link not received, expired link).
  2. `billing-faq.md` — 6+ billing questions (payment methods, invoices, plan changes, refund policy note pointing to escalation, billing cycle, cancellation note).
  3. `product-features.md` — CloudSync features: file sync, sharing, collaboration, integrations, mobile app.
  4. `troubleshooting.md` — 5+ common issues with solutions (sync failures, login, performance, file conflicts, storage quota).
  5. `policies.md` — Return/refund policy (must escalate), SLA summary, data privacy, acceptable use.
- **Dependencies**: TASK-001
- **Skills to use**: `search-knowledge-base` (these articles are its data source)
- **Files to create or modify**:
  - `data/kb/password-reset.md`
  - `data/kb/billing-faq.md`
  - `data/kb/product-features.md`
  - `data/kb/troubleshooting.md`
  - `data/kb/policies.md`
- **Verification**: 5 files exist in `data/kb/`. Each contains relevant product content with clear headings. Keywords like "password", "billing", "sync" appear in their respective articles.
- **Estimated effort**: medium

---

**TASK-004: Create discovery log template**

- **Description**: Create `discovery-log.md` at project root. Include: purpose header explaining this is for edge case tracking, format template for each entry (date, context, edge case description, resolution status, category), and a "Known Edge Cases" section seeded with 3-4 initial entries from the spec (empty message handling, non-English messages, mixed intent).
- **Dependencies**: None
- **Skills to use**: None
- **Files to create or modify**:
  - `discovery-log.md`
- **Verification**: File exists at project root. Contains template structure. At least 3 initial entries documented.
- **Estimated effort**: small

---

**TASK-005: Create sample tickets and customer profiles for testing**

- **Description**: Create test fixture data:
  1. `context/sample-tickets.json` — 3 example tickets showing the expected JSON format (different priorities, categories, channels).
  2. `data/customers/cust-repeat-001.json` — Returning customer with 2 prior interactions, 1 open ticket, email as preferred channel, neutral sentiment.
  3. `data/customers/cust-repeat-002.json` — VIP customer with 4 prior interactions, declining sentiment trend, multiple channels used.
  These enable cross-channel memory testing (US4) later.
- **Dependencies**: TASK-001
- **Skills to use**: `get-customer-history` (these are its data source)
- **Files to create or modify**:
  - `context/sample-tickets.json`
  - `data/customers/cust-repeat-001.json`
  - `data/customers/cust-repeat-002.json`
- **Verification**: All 3 files are valid JSON. Customer profiles match the Customer model schema from data-model.md.
- **Estimated effort**: small

---

**CHECKPOINT 1**: All directories exist, 5 KB articles ready, 3 context docs ready, discovery log initialized, test fixtures created. Development can begin.

---

## Sub-Phase 1.2: Core Prototype Development (TASK-006 to TASK-017)

---

**TASK-006: Implement data models (Message, Analysis, Ticket, Customer, InteractionLog)**

- **Description**: Create all 5 data models used across the pipeline. Each model must have `from_dict(data)` classmethod and `to_dict()` method, plus enum validation:
  1. `src/models/message.py` — Message: customer_id, channel (email/whatsapp/web_form), body, subject, timestamp, thread_id, has_attachments, metadata.
  2. `src/models/analysis.py` — AnalysisResult: intent (10 categories), sentiment (-2.0 to +2.0), sentiment_label, urgency (4 levels), confidence (0.0-1.0), entities, language, channel_flags.
  3. `src/models/ticket.py` — Ticket: id (TICKET-YYYYMMDD-HHmmss-XXXX), customer_id, channel, priority (P1-P4), category, status (open/escalated/resolved/closed), message, analysis, escalation, response, created_at, updated_at, audit_trail. Include `generate_id()` with collision-retry.
  4. `src/models/customer.py` — Customer: id, name, email, phone, preferred_channel, language, vip, tags, first_contact, last_contact, total_interactions, open_tickets, sentiment_trend, notes.
  5. `src/models/interaction_log.py` — InteractionLog: id, timestamp, customer_id, channel, ticket_id, pipeline_version, stages (dict of StageResult), outcome, total_duration_ms, errors.
  Update `src/models/__init__.py` to export all models.
- **Dependencies**: TASK-001
- **Skills to use**: None (infrastructure)
- **Files to create or modify**:
  - `src/models/message.py`
  - `src/models/analysis.py`
  - `src/models/ticket.py`
  - `src/models/customer.py`
  - `src/models/interaction_log.py`
  - `src/models/__init__.py`
- **Verification**: `python -c "from src.models import Message, AnalysisResult, Ticket, Customer, InteractionLog"` succeeds. Each model round-trips: `Model.from_dict(obj.to_dict())` produces equivalent object. Ticket.generate_id() returns valid format.
- **Estimated effort**: medium

---

**TASK-007: Implement Skill 1 — analyze_message**

- **Description**: Create `src/skills/analyze_message.py` implementing the message analysis skill. Use keyword matching and rule-based heuristics to:
  - Classify intent into 10 categories (question, bug_report, feature_request, billing_inquiry, account_issue, complaint, praise, cancellation, general_inquiry, empty_message). Use keyword lists per intent.
  - Assess sentiment (-2.0 to +2.0) using positive/negative word scoring.
  - Determine urgency (critical/high/medium/low) from keyword signals.
  - Extract entities (product names, error codes from message).
  - Detect language (default "en", flag non-English).
  - Compute confidence score (0.0-1.0) based on keyword match strength.
  - Handle empty/whitespace: return empty_message intent, confidence 1.0.
  Function signature: `analyze_message(message: dict) -> dict`
- **Dependencies**: TASK-006 (AnalysisResult model)
- **Skills to use**: `analyze-customer-message` (agent skill definition for reference)
- **Files to create or modify**:
  - `src/skills/analyze_message.py`
- **Verification**: Call with a password reset email — returns intent="question", sentiment near 0, urgency="medium", confidence>0.6. Call with empty string — returns intent="empty_message". Call with "I want to cancel" — returns intent="cancellation".
- **Estimated effort**: medium

---

**TASK-008: Implement Skill 2 — create_ticket**

- **Description**: Create `src/skills/create_ticket.py`. Generate unique ticket ID (TICKET-YYYYMMDD-HHmmss-XXXX with 4-char random alphanumeric suffix). Map urgency→priority (critical→P1, high→P2, medium→P3, low→P4). Map intent→category. Create Ticket object. Persist as JSON to `data/tickets/{ticket_id}.json`. Ensure directory exists. Handle ID collision with retry (max 3 attempts).
  Function signature: `create_ticket(message: dict, analysis: dict) -> dict`
- **Dependencies**: TASK-006 (Ticket model), TASK-007 (provides analysis input)
- **Skills to use**: `create-ticket` (agent skill definition for reference)
- **Files to create or modify**:
  - `src/skills/create_ticket.py`
- **Verification**: Call with sample message+analysis — JSON file appears in `data/tickets/` with valid TICKET-... filename. File contains valid JSON matching Ticket schema.
- **Estimated effort**: small

---

**TASK-009: Implement Skill 3 — get_history**

- **Description**: Create `src/skills/get_history.py`. Load customer profile from `data/customers/{customer_id}.json`. Scan `data/tickets/` for tickets matching customer_id. Load conversation memory from `data/conversations/{customer_id}/summary.json`. Compute health signals: open ticket count, sentiment trend direction, escalation history. Generate 2-3 sentence context summary. Return None for first-time customers (file not found — this is expected, not an error).
  Function signature: `get_history(customer_id: str) -> dict | None`
- **Dependencies**: TASK-006 (Customer model), TASK-005 (test customer profiles)
- **Skills to use**: `get-customer-history` (agent skill definition for reference)
- **Files to create or modify**:
  - `src/skills/get_history.py`
- **Verification**: Call with "cust-repeat-001" — returns history dict with prior tickets and health signals. Call with "cust-unknown-999" — returns None without error.
- **Estimated effort**: medium

---

**TASK-010: Implement Skill 4 — search_kb**

- **Description**: Create `src/skills/search_kb.py`. Load all `*.md` files from `data/kb/`. Extract query keywords from analysis intent and entities. Search each article by keyword substring matching. Rank results by term frequency (count keyword occurrences). Return top 3 results with: source filename, matched section heading, relevance score, snippet (max 500 chars). Return empty list if no matches found.
  Function signature: `search_kb(analysis: dict) -> list[dict]`
- **Dependencies**: TASK-003 (KB articles exist), TASK-007 (provides analysis input)
- **Skills to use**: `search-knowledge-base` (agent skill definition for reference)
- **Files to create or modify**:
  - `src/skills/search_kb.py`
- **Verification**: Call with analysis intent="question" and entities=["password"] — returns result from password-reset.md. Call with intent="question" and entities=["quantum physics"] — returns empty list.
- **Estimated effort**: medium

---

**TASK-011: Implement Skill 5 — decide_escalation**

- **Description**: Create `src/skills/decide_escalation.py`. Check 7 mandatory rules in order (short-circuit on first match): cancellation→retention, critical urgency→customer_success, very_negative+repeat→customer_success, legal→management, safety→management, human_request→general_support, billing_dispute→billing. Then check confidence<0.6 → escalate to general_support. Then check customer health (3+ open tickets, declining sentiment, prior escalation, VIP flag). Return EscalationDecision dict.
  Function signature: `decide_escalation(analysis: dict, history: dict | None, ticket: dict) -> dict`
- **Dependencies**: TASK-006, TASK-007, TASK-009
- **Skills to use**: `decide-escalation` (agent skill definition for reference)
- **Files to create or modify**:
  - `src/skills/decide_escalation.py`
- **Verification**: Call with intent="cancellation" — returns should_escalate=True, routing_team="retention". Call with intent="question", confidence=0.8 — returns should_escalate=False. Call with confidence=0.4 — returns should_escalate=True, reason="low_confidence".
- **Estimated effort**: medium

---

**TASK-012: Implement Skill 6 — generate_response (all 3 channels)**

- **Description**: Create `src/skills/generate_response.py`. Determine response type (full_resolution, partial_with_followup, escalation_acknowledgment, honest_unknown). Implement 3 channel templates:
  - **Email**: greeting "Dear {name},", numbered steps from KB, "Reference: TICKET-...", "Best regards, Customer Success Team". 150-400 words.
  - **WhatsApp**: "Hi {name}!", concise with arrow separators (→), "#TICKET-...", emoji allowed. 50-150 words.
  - **Web Form**: "Hello {name},", ticket ref upfront "Your ticket: TICKET-...", numbered steps, next-steps section, "Thank you, Customer Success Team". 100-250 words.
  Include personalization (name, issue reference). For escalation: acknowledge and indicate specialist follow-up. Validate: no pricing/refund/legal content in response, ticket ref present.
  Function signature: `generate_response(channel: str, analysis: dict, kb_results: list, escalation: dict, history: dict | None, ticket_id: str, customer_name: str) -> str`
- **Dependencies**: TASK-002 (brand voice reference), TASK-010 (KB results), TASK-011 (escalation decision)
- **Skills to use**: `generate-channel-response` (agent skill definition for reference)
- **Files to create or modify**:
  - `src/skills/generate_response.py`
- **Verification**: Call with channel="email" — response contains "Dear", "Best regards", ticket reference, 150+ words. Call with channel="whatsapp" — response is under 150 words, casual tone, "#TICKET-..." format. Call with channel="web_form" — response has "Your ticket:", numbered steps, next-steps section. Call with escalation active — response is acknowledgment, not resolution.
- **Estimated effort**: medium

---

**TASK-013: Implement Skill 7 — log_interaction**

- **Description**: Create `src/skills/log_interaction.py`. Create InteractionLog with all 8 stage results, compute total_duration_ms. Classify outcome: ai_resolved (no escalation + response), escalated (should_escalate), partial (some failures), failed (ticket failure). Persist to `data/logs/interactions/YYYY-MM-DD/{interaction_id}.json` (create date directory). Update daily summary at `data/logs/interactions/YYYY-MM-DD/summary.json` (increment counters). Write error logs to `data/logs/errors/` if failures. Append-only pattern.
  Function signature: `log_interaction(stage_results: dict) -> dict`
- **Dependencies**: TASK-006 (InteractionLog model)
- **Skills to use**: `log-interaction` (agent skill definition for reference)
- **Files to create or modify**:
  - `src/skills/log_interaction.py`
- **Verification**: Call with sample stage results — JSON file appears in `data/logs/interactions/2026-03-27/`. Daily summary.json increments total_interactions.
- **Estimated effort**: small

---

**TASK-014: Implement Skill 8 — update_memory**

- **Description**: Create `src/skills/update_memory.py`. Load or create conversation memory at `data/conversations/{customer_id}/summary.json`. Update: increment interaction_count, add channel to channels_used, update open/resolved issues, recalculate overall_sentiment (weighted average of last 10), add topics (prune at 50), regenerate summary text. Update customer profile at `data/customers/{customer_id}.json`: set last_contact, update preferred_channel, add tags. Create directories if needed.
  Function signature: `update_memory(customer_id: str, interaction_data: dict) -> dict`
- **Dependencies**: TASK-006 (Customer model), TASK-005 (test customer data)
- **Skills to use**: `update-conversation-memory` (agent skill definition for reference)
- **Files to create or modify**:
  - `src/skills/update_memory.py`
- **Verification**: Call twice for same customer — interaction_count increases. Conversation summary.json updates. Customer profile last_contact updates.
- **Estimated effort**: medium

---

**TASK-015: Implement pipeline orchestrator**

- **Description**: Create `src/pipeline.py` with `process_message(message_dict) -> dict`. Call all 8 skills in sequence: analyze→create_ticket→get_history→search_kb→decide_escalation→generate_response→log_interaction→update_memory. Time each stage with `time.time()`. Error handling: ticket creation failure is FATAL (raise exception), all other stage failures produce partial results with error flags. Return PipelineResult dict with: success, ticket_id, response, escalated, outcome, stages (timing/status per stage), total_duration_ms, errors list.
- **Dependencies**: TASK-007 through TASK-014 (all 8 skills)
- **Skills to use**: All 8 skills orchestrated together
- **Files to create or modify**:
  - `src/pipeline.py`
- **Verification**: Call with a valid email message dict — returns PipelineResult with ticket_id, response text, all 8 stages showing "success". Ticket file exists in data/tickets/. Log file exists in data/logs/.
- **Estimated effort**: medium

---

**TASK-016: Implement CLI entry point**

- **Description**: Create `src/main.py`. Parse arguments: `--channel`, `--customer-id`, `--message` (inline text), `--file` (JSON file path), `--help`. Also accept JSON from stdin. Build Message dict from input. Call `pipeline.process_message()`. Print formatted output to stdout: ticket ID, channel, outcome, escalated status, full response text, stage timing summary. Errors to stderr. Exit code 0=success, 1=error. Handle missing required fields with clear error messages.
- **Dependencies**: TASK-015 (pipeline orchestrator)
- **Skills to use**: None (CLI layer)
- **Files to create or modify**:
  - `src/main.py`
- **Verification**: `python src/main.py --channel email --customer-id cust-001 --message "How do I reset my password?"` — prints formatted response with ticket ID and timing. Exit code 0. `python src/main.py` (no args) — prints usage help. Exit code 1.
- **Estimated effort**: small

---

**TASK-017: First end-to-end smoke test (email)**

- **Description**: Run the complete pipeline for the first time with a real email message. Test 3 scenarios manually:
  1. `python src/main.py --channel email --customer-id cust-001 --message "How do I reset my password?"` — should produce formal response with KB match.
  2. `python src/main.py --channel email --customer-id cust-002 --message "I want to cancel my account"` — should trigger escalation.
  3. `python src/main.py --channel email --customer-id cust-003 --message ""` — should handle empty message gracefully.
  Fix any bugs found. Document first edge cases in discovery-log.md.
- **Dependencies**: TASK-016 (CLI ready)
- **Skills to use**: All 8 (end-to-end pipeline test)
- **Files to create or modify**:
  - `discovery-log.md` (add first real edge cases)
  - Bug fixes in any `src/` files as needed
- **Verification**: All 3 commands produce output without crashing. Tickets appear in data/tickets/. Logs appear in data/logs/. Cancellation triggers escalation. Empty message handled.
- **Estimated effort**: medium

---

**CHECKPOINT 2**: Core pipeline works end-to-end for email. This is the **MVP**. All 8 skills execute in sequence. Tickets, logs, and memory persist correctly.

---

## Sub-Phase 1.3: Testing & Channel Simulation (TASK-018 to TASK-022)

---

**TASK-018: Create test message sets (20 messages across 3 channels)**

- **Description**: Create JSON test message files:
  - `data/test-messages/email/` (7 files): 01-password-reset, 02-billing-inquiry, 03-product-feature, 04-bug-report, 05-pricing-question (escalation), 06-cancellation (escalation), 07-empty-message.
  - `data/test-messages/whatsapp/` (7 files): 01-order-status, 02-general-question, 03-complaint, 04-legal-threat (escalation), 05-billing-dispute (escalation), 06-ask-for-human (escalation), 07-very-long-message.
  - `data/test-messages/web_form/` (6 files): 01-technical-issue, 02-feature-request, 03-account-issue, 04-praise, 05-safety-concern (escalation), 06-mixed-intent.
  Each file: `{"customer_id":"cust-XXX", "channel":"...", "body":"...", "subject":"...", "timestamp":"2026-03-27T...Z"}`
- **Dependencies**: TASK-001 (directories exist)
- **Skills to use**: None
- **Files to create or modify**:
  - 20 JSON files across `data/test-messages/email/`, `whatsapp/`, `web_form/`
- **Verification**: 7 + 7 + 6 = 20 JSON files exist. Each is valid JSON with required fields. At least 7 messages should trigger escalation.
- **Estimated effort**: medium

---

**TASK-019: Run full email channel validation (7 test messages)**

- **Description**: Process all 7 email test messages through the pipeline. For each message verify:
  - Ticket created in `data/tickets/`
  - Response uses formal email tone (Dear/Best regards)
  - KB results cited for known topics (password, billing, features, troubleshooting)
  - Pricing question triggers escalation
  - Cancellation triggers escalation to retention team
  - Empty message handled with "could not understand" response
  - Interaction logged in `data/logs/interactions/`
  Document any edge cases or failures in discovery-log.md.
- **Dependencies**: TASK-017 (pipeline works), TASK-018 (test messages exist)
- **Skills to use**: All 8 (via pipeline)
- **Files to create or modify**:
  - `discovery-log.md` (add edge cases found)
- **Verification**: 7 tickets in data/tickets/. 7 log entries. All email responses are formal. Escalation triggers for pricing and cancellation confirmed. SC-001, SC-002 partially validated.
- **Estimated effort**: medium

---

**TASK-020: Run WhatsApp and Web Form channel validation**

- **Description**: Process all 7 WhatsApp and 6 Web Form test messages. Verify:
  - **WhatsApp**: Responses are concise (under 150 words), casual tone, "#TICKET-..." format, no formal sign-offs. Legal threat escalates to management. Billing dispute escalates to billing. Human request escalates. Very long message handled.
  - **Web Form**: Responses are structured with numbered steps, "Your ticket: TICKET-..." upfront, next-steps section. Safety concern escalates to management. Mixed intent handled.
  Document edge cases in discovery-log.md.
- **Dependencies**: TASK-018, TASK-012 (all 3 channel templates exist)
- **Skills to use**: All 8 (via pipeline)
- **Files to create or modify**:
  - `discovery-log.md`
- **Verification**: 13 additional tickets created. WhatsApp responses are shorter than email. Web Form responses have next-steps. All escalation triggers work. SC-001 fully validated.
- **Estimated effort**: medium

---

**TASK-021: Run channel comparison and cross-channel memory tests**

- **Description**: Two validation tests:
  1. **Channel comparison (SC-004)**: Submit same question ("How do I reset my password?") on all 3 channels. Compare responses: email should be longest/most formal, WhatsApp shortest/most casual, Web Form structured with next-steps. Document differences.
  2. **Cross-channel memory (SC-007)**: Process email from cust-repeat-001, then WhatsApp from same customer about same issue. Verify second response references prior email ticket and interaction history.
- **Dependencies**: TASK-019, TASK-020 (channels validated), TASK-005 (customer profiles)
- **Skills to use**: All 8 + `get-customer-history`, `update-conversation-memory` (memory validation)
- **Files to create or modify**:
  - `discovery-log.md`
- **Verification**: Channel comparison shows clear differentiation. Memory test: second response references prior ticket ID. SC-004 and SC-007 validated.
- **Estimated effort**: medium

---

**TASK-022: Run escalation sweep and confidence threshold test**

- **Description**: Two validation tests:
  1. **Escalation sweep (SC-005)**: Create 7 dedicated escalation messages (one per mandatory rule) and process each. Verify: should_escalate=true, correct mandatory_rule_triggered, correct routing_team, channel-appropriate acknowledgment (not resolution).
  2. **Confidence threshold (SC-009)**: Create ambiguous message that should produce confidence<0.6. Verify escalation with reason "low_confidence". Calculate overall escalation rate across full test set — should be 15-40%.
  Document all findings in discovery-log.md.
- **Dependencies**: TASK-019, TASK-020
- **Skills to use**: `decide-escalation` (primary validation target)
- **Files to create or modify**:
  - Escalation test messages (if not already in TASK-018 set)
  - `discovery-log.md`
- **Verification**: All 7 mandatory rules trigger correctly (100%). Confidence<0.6 triggers escalation. Escalation rate is 15-40%. SC-005 and SC-009 validated.
- **Estimated effort**: medium

---

**CHECKPOINT 3**: All 3 channels produce correct, differentiated responses. Escalation rules validated. Cross-channel memory works. 20+ test messages processed successfully.

---

## Sub-Phase 1.4: Documentation & Discovery (TASK-023 to TASK-025)

---

**TASK-023: Finalize discovery log (15+ edge cases)**

- **Description**: Review all edge cases found during testing. Ensure `discovery-log.md` contains at least 15 documented entries, each with: date, context, edge case description, resolution status, and category. Add any missing entries from the spec's edge case list (empty messages, non-English, long messages, mixed intent, zero KB results, rapid multi-channel, ticket collision, profanity, spam, repeat escalation). Mark each as: discovered/tested/resolved/deferred.
- **Dependencies**: TASK-019 through TASK-022 (testing complete)
- **Skills to use**: None
- **Files to create or modify**:
  - `discovery-log.md`
- **Verification**: `grep -c "^##" discovery-log.md` shows 15+ entries. Each entry has all required fields. SC-006 validated.
- **Estimated effort**: medium

---

**TASK-024: Run full acceptance checklist and update spec status**

- **Description**: Execute all 20 acceptance items from spec Part 8. Document pass/fail for each in `specs/001-cs-fte-prototype/checklists/acceptance-results.md`. For any failures, document the specific issue and whether it's blocking. If all items pass, update spec.md status from "Draft" to "Validated". Update quickstart.md with actual tested commands and real output examples.
- **Dependencies**: TASK-023 (discovery log complete)
- **Skills to use**: None
- **Files to create or modify**:
  - `specs/001-cs-fte-prototype/checklists/acceptance-results.md` (create)
  - `specs/001-cs-fte-prototype/spec.md` (update status)
  - `specs/001-cs-fte-prototype/quickstart.md` (update with real examples)
- **Verification**: acceptance-results.md lists all 20 items with pass/fail. Spec status is "Validated" (or failure items documented). SC-001 through SC-009 all verified.
- **Estimated effort**: medium

---

**TASK-025: Create transition assessment for Phase 2**

- **Description**: Create `specs/001-cs-fte-prototype/transition-assessment.md`. Evaluate all 11 transition criteria (TR01-TR11 from plan.md Section 7). For each: document current status (met/not met), evidence, and any gaps. Summarize: which Phase 2 criteria are met, what needs more work, and recommended Phase 2 focus areas based on discoveries (production architecture, live channel integrations, enhanced NLP, vector search, CI/CD).
- **Dependencies**: TASK-024 (acceptance results known)
- **Skills to use**: None
- **Files to create or modify**:
  - `specs/001-cs-fte-prototype/transition-assessment.md` (create)
- **Verification**: File exists with all 11 TR criteria evaluated. Clear recommendation on Phase 2 readiness. Phase 2 focus areas listed.
- **Estimated effort**: small

---

**CHECKPOINT 4**: Phase 1 Incubation complete. Discovery log finalized. Acceptance checklist verified. Transition assessment documents readiness for Phase 2.

---

## Execution Summary

### Recommended Order

```
Sub-Phase 1.1 (Setup):       TASK-001 → TASK-002,003,004,005 (parallel after 001)
Sub-Phase 1.2 (Development):  TASK-006 → TASK-007 → 008 → 009,010 (parallel) → 011 → 012 → 013,014 (parallel) → 015 → 016 → 017
Sub-Phase 1.3 (Testing):      TASK-018 → TASK-019 → 020 → 021,022 (parallel)
Sub-Phase 1.4 (Documentation): TASK-023 → 024 → 025
```

### MVP Path (fastest to demo)

Tasks 001-017 (17 tasks) = working email pipeline end-to-end.

### Success Criteria Mapping

| Success Criterion | Validated By |
|---|---|
| SC-001: 3 channels working | TASK-019, TASK-020 |
| SC-002: 100% ticket creation | TASK-019 |
| SC-003: 85% KB accuracy | TASK-019 |
| SC-004: Channel adaptation | TASK-021 |
| SC-005: Escalation rules | TASK-022 |
| SC-006: 15+ edge cases | TASK-023 |
| SC-007: Cross-channel memory | TASK-021 |
| SC-008: Pipeline logging | TASK-019 |
| SC-009: Escalation rate 15-40% | TASK-022 |
