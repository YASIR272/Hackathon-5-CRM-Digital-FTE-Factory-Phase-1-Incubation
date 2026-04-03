# Discovery Log — Customer Success FTE Prototype

**Phase**: 1 — Incubation (Exploration & Prototyping)
**Branch**: `001-cs-fte-prototype`
**Purpose**: Track every discovered edge case, requirement gap, and
behavioral insight during the incubation phase. This log drives
Phase 2 design decisions. Target: **20+ entries** before transition.

---

## Entry Format

Each entry follows this structure:

```
## EC-XXX: Short title

- **Date**: YYYY-MM-DD
- **Context**: Where/how the edge case was discovered
- **Description**: What happens and why it matters
- **Category**: one of [input-handling | escalation | channel |
  memory | knowledge-base | pipeline | security]
- **Resolution**: Pending | Handled (how) | Deferred to Phase 2
```

---

## Known Edge Cases (Seeded from Spec)

These were identified during specification and need to be validated
during prototype testing.

---

## EC-001: Empty or whitespace-only message

- **Date**: 2026-03-27
- **Context**: Identified in spec (FR-015) — customer sends a message
  with empty body or only spaces/newlines.
- **Description**: The pipeline must not crash or produce a nonsensical
  response. The `analyze_message` skill should classify intent as
  `empty_message` with confidence 1.0, and `generate_response` should
  produce a channel-appropriate "could not understand your message"
  reply. A ticket must still be created per the ticket-first principle.
- **Category**: input-handling
- **Resolution**: Handled — tested in TASK-017. Pipeline produces
  "honest_unknown" response with ticket created. Intent classified as
  `empty_message` with confidence 1.0. EC-007 fix was needed for CLI.

---

## EC-002: Non-English language message

- **Date**: 2026-03-27
- **Context**: Identified in spec edge cases — customer writes in
  Spanish, Arabic, Mandarin, or another non-English language.
- **Description**: Phase 1 supports English only. The `analyze_message`
  skill should detect the language (ISO 639-1 code), flag it in the
  analysis result, and set confidence lower since keyword matching
  will largely fail on non-English text. The response should be in
  English with a note that language support is limited. This may
  trigger confidence-based escalation if confidence drops below 0.6.
- **Category**: input-handling
- **Resolution**: Pending — detect and flag, do not translate

---

## EC-003: Mixed intent message (praise + complaint)

- **Date**: 2026-03-27
- **Context**: Identified in spec edge cases — customer message
  contains both positive and negative signals, e.g., "I love your
  product but the sync feature has been broken for a week."
- **Description**: The `analyze_message` skill must pick a primary
  intent (the most actionable or highest-urgency one). Sentiment
  should reflect the mixed nature (likely near neutral or slightly
  negative). The secondary intent should be noted in the analysis
  entities or channel_flags but not drive the pipeline. Risk: if
  only the positive signal is picked up, the complaint goes
  unaddressed.
- **Category**: input-handling
- **Resolution**: Pending — use highest-urgency intent as primary

---

## EC-004: Extremely long message (5000+ words)

- **Date**: 2026-03-27
- **Context**: Identified in spec edge cases — customer sends an
  extremely long message, potentially pasting error logs, email
  chains, or lengthy descriptions.
- **Description**: Keyword-based analysis may be slow or inaccurate
  on very long text. The plan specifies truncating to the first
  2000 characters for analysis while processing the full message
  for ticket creation. The truncation should be logged so we can
  measure how often it occurs and whether important content is lost.
- **Category**: input-handling
- **Resolution**: Pending — truncate for analysis, log truncation event

---

## Discovered During Development

*Entries below are added during implementation and testing.*

---

## EC-005: Low confidence on clear, short questions

- **Date**: 2026-03-29
- **Context**: TASK-017 smoke test — "How do I reset my password?" was
  escalated instead of resolved because confidence was 0.55 (below 0.6).
- **Description**: The original confidence formula used a base of 0.4 with
  0.6 range scaled by keyword hits (hits/8). Short clear questions only
  match 2 keywords ("how do i" + question_frame boost), producing
  0.4 + (2/8)*0.6 = 0.55. This caused false escalations on
  straightforward queries. Fixed by raising the base to 0.5 with a 0.5
  range: 0.5 + (2/8)*0.5 = 0.625, clearing the 0.6 threshold.
- **Category**: escalation
- **Resolution**: Handled — adjusted confidence formula base from 0.4 to
  0.5 in `src/skills/analyze_message.py:204`

---

## EC-006: KB search returns wrong article for keyword "question"

- **Date**: 2026-03-29
- **Context**: TASK-017 smoke test — search_kb returned billing-faq.md
  for a password reset query because the only search term was "question"
  (from the intent name), which appears in "billing and payment questions."
- **Description**: When the analysis has no entities and the intent is
  "question", the fallback logic derived "question" as the only search
  term. Added `message_keywords` extraction to `analyze_message` that
  produces content words from the original message body (e.g.,
  ["reset", "password"]). Updated `search_kb` to prioritize these as
  the primary search signal. Now password-reset.md ranks first.
- **Category**: knowledge-base
- **Resolution**: Handled — added `_extract_message_keywords()` to
  analyze_message.py and updated `_build_search_terms()` in search_kb.py

---

## EC-007: CLI rejects empty string message via --message ""

- **Date**: 2026-03-29
- **Context**: TASK-017 smoke test scenario 3 — `--message ""` triggered
  "No message provided" error instead of being passed to the pipeline.
- **Description**: The CLI used `if body is None and args.message:` to
  check for the --message flag. An empty string `""` is falsy in Python,
  so it was treated as "not provided." Fixed to use `args.message is not
  None` to allow empty strings through to the pipeline for
  empty-message edge case testing.
- **Category**: input-handling
- **Resolution**: Handled — changed truthiness check to `is not None` in
  `src/cli.py:188`

---

<!-- Add new entries here as they are discovered -->
