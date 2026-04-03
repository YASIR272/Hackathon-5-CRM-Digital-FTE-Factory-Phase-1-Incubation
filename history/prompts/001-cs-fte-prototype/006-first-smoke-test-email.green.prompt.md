---
id: 006
title: First end-to-end smoke test (email)
stage: green
date: 2026-03-29
surface: agent
model: claude-opus-4-6
feature: 001-cs-fte-prototype
branch: 001-cs-fte-prototype
user: architect
command: TASK-017
labels: ["smoke-test", "email", "pipeline", "bug-fix"]
links:
  spec: specs/001-cs-fte-prototype/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - src/skills/analyze_message.py
  - src/skills/search_kb.py
  - src/cli.py
  - discovery-log.md
tests:
  - "Smoke test 1: email password reset → AI RESOLVED with KB content"
  - "Smoke test 2: email cancellation → ESCALATED to retention team"
  - "Smoke test 3: empty message → honest_unknown with ticket created"
---

## Prompt

Run the complete pipeline for the first time with 3 email scenarios:
1. `python src/cli.py --channel email --customer-id cust-001 --message "How do I reset my password?"` — should produce formal response with KB match.
2. `python src/cli.py --channel email --customer-id cust-002 --message "I want to cancel my account"` — should trigger escalation.
3. `python src/cli.py --channel email --customer-id cust-003 --message ""` — should handle empty message gracefully.
Fix any bugs found. Document first edge cases in discovery-log.md.

## Response snapshot

All 3 smoke tests pass after fixing 3 bugs:

**Bug 1 (EC-005)**: Confidence base too low (0.4) caused "How do I reset my password?" to escalate (confidence=0.55 < 0.6). Fixed by raising base to 0.5 → confidence=0.62.

**Bug 2 (EC-006)**: KB search used "question" as the only search term for intent=question, returning billing-faq.md instead of password-reset.md. Fixed by adding `message_keywords` extraction to analyze_message and using them as primary search terms in search_kb.

**Bug 3 (EC-007)**: CLI rejected `--message ""` because empty string is falsy. Fixed truthiness check to `is not None`.

Results: Tickets in data/tickets/, logs in data/logs/, memory in data/memory/. All 8 pipeline stages show "OK" in timing output.

## Outcome

- ✅ Impact: First successful end-to-end pipeline execution with all 3 test scenarios passing
- 🧪 Tests: 3/3 scenarios pass — AI resolved, escalated, empty handled
- 📁 Files: 3 files modified (analyze_message.py, search_kb.py, cli.py), 1 updated (discovery-log.md)
- 🔁 Next prompts: TASK-018 WhatsApp channel test
- 🧠 Reflection: Keyword-based confidence formulas need careful calibration; short clear messages should not be penalized

## Evaluation notes (flywheel)

- Failure modes observed: False escalation on clear questions, wrong KB article match, CLI empty-string handling
- Graders run and results (PASS/FAIL): Manual 3-scenario smoke test — PASS after fixes
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Test WhatsApp and web_form channels for similar issues
