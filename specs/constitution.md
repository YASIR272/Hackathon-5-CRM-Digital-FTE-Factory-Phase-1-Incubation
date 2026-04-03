# Project Constitution - Phase 1: Incubation (Customer Success FTE)

**Version**: 1.0.0 | **Ratified**: 2026-03-27 | **Last Amended**: 2026-03-27
**Project**: Customer Success Digital FTE
**Phase**: 1 — Incubation (Exploration & Prototyping)

---

## Core Principles

1. **Exploration-First** — This is exploration and prototyping phase. Speed of learning takes priority over code perfection. Throwaway code is acceptable; throwaway knowledge is not.
2. **Ticket-First Workflow** — Every customer interaction MUST begin with ticket creation before any response is generated. No customer-facing output without a tracked ticket.
3. **Channel-Aware Responses** — All responses MUST respect channel conventions (Email: formal, WhatsApp: casual & short, Web Form: structured).
4. **Safety & Escalation** — Never give final answers on pricing, refunds, or legal matters. Escalate early and often during incubation — better safe than wrong.
5. **Human-in-the-Loop** — Human judgment is encouraged and required for ambiguous, high-risk, or architecturally significant decisions.
6. **Discovery Documentation** — Every edge case, insight, and requirement gap MUST be documented. All major decisions MUST be recorded in specs/.
7. **Iterative Prototyping** — All work follows small, testable increments. Every session produces a commit or documented finding.

---

## Phase 1 Scope (Incubation Only)

### In Scope
- Build a working Python prototype for customer success ticket handling
- Discover requirements through sample tickets and iterations
- Define Agent Skills and MCP-style tools
- Document channel differences and escalation rules
- Create `discovery-log.md` and `specs/customer-success-fte-spec.md`
- Three-channel support: Email, WhatsApp, Web Form
- Knowledge base search and conversation memory prototyping

### Out of Scope (Explicitly Excluded)
- **NO** FastAPI, Kafka, Kubernetes, or Docker
- **NO** production infrastructure or deployment
- **NO** external service deep integration (mock where needed)
- **NO** performance optimization or load testing
- **NO** CI/CD pipeline configuration
- **NO** user authentication or multi-tenancy

---

## Technology Constraints (Phase 1)

| Constraint | Value |
|---|---|
| Language | Python (simple scripts, no framework dependencies) |
| Storage | Local files + in-memory structures |
| Tools | Filesystem tools + basic Python standard library |
| External services | Mocked where needed |
| Development partner | Claude Code as primary assistant |

---

## Code Quality & Safety Rules

- **Ticket-first**: Always create a ticket before generating any customer response
- **No autonomous final answers**: Never give final answers on pricing, refunds, legal matters, account closures, or SLA commitments — escalate to human
- **Logging mandatory**: All interactions MUST be logged via `log-interaction` skill
- **Channel-aware output**:
  - Email → Formal tone, full sentences, greeting and sign-off
  - WhatsApp → Casual, concise (under 300 chars), emoji-tolerant
  - Web Form → Structured, reference ticket number, include next-steps
- **Edge case capture**: Document every discovered edge case in `discovery-log.md`
- **No hardcoded secrets**: Use `.env` and documentation for any credentials

---

## Workflow Standards

### Standard Interaction Flow
```
Analyze → Ticket → Search Knowledge → Decide Escalation → Generate Response
```

### Skill Execution Order
1. `analyze-customer-message` — Understand intent and sentiment
2. `create-ticket` — Establish tracking
3. `get-customer-history` — Retrieve context
4. `search-knowledge-base` — Find relevant information
5. `decide-escalation` — Determine if human handoff is needed
6. `generate-channel-response` — Produce channel-appropriate reply
7. `log-interaction` — Record the exchange
8. `update-conversation-memory` — Persist context

### Workflow Rules
- Ticket-first approach: `create-ticket` skill MUST run early in every flow
- Update memory after every interaction
- Escalate early and often during incubation (better safe than wrong)
- Each working session MUST end with a commit or documented finding

---

## Documentation Requirements

| Artifact | Purpose | Location |
|---|---|---|
| `discovery-log.md` | All findings, edge cases, insights | Project root |
| `specs/customer-success-fte-spec.md` | Detailed feature specification | `specs/` |
| `specs/constitution.md` | This file — project rules and boundaries | `specs/` |
| Skill definitions | Clear triggers and instructions per skill | `.claude/skills/` |
| PHR records | Prompt history for traceability | `history/prompts/` |

---

## Agent Skills (8 Defined)

| # | Skill | Trigger |
|---|---|---|
| 1 | `analyze-customer-message` | Incoming customer message received |
| 2 | `create-ticket` | Before any response generation |
| 3 | `get-customer-history` | After ticket creation, before response |
| 4 | `search-knowledge-base` | When issue requires knowledge lookup |
| 5 | `decide-escalation` | After analysis, before response |
| 6 | `generate-channel-response` | After escalation decision (if not escalated) |
| 7 | `log-interaction` | After response generated or escalation |
| 8 | `update-conversation-memory` | After every completed interaction |

---

## Transition Criteria to Phase 2

All of the following MUST be met before advancing:

- [ ] Working prototype that handles all 3 channels (Email, WhatsApp, Web Form)
- [ ] At least 20 edge cases documented in `discovery-log.md`
- [ ] Clear escalation rules finalized and documented
- [ ] Channel-specific response patterns identified and tested
- [ ] MCP-style tools defined and tested
- [ ] All 8 agent skills functional with clear triggers
- [ ] `specs/customer-success-fte-spec.md` completed
- [ ] Human review and sign-off on prototype quality

---

## Governance

This constitution governs all development activity within Phase 1: Incubation.

**Amendment procedure:**
1. Propose change with rationale in a PHR or discussion
2. Obtain explicit human approval
3. Update this file with version increment and amended date
4. Propagate changes to `.specify/memory/constitution.md`

**Versioning:** Semantic versioning (MAJOR.MINOR.PATCH)
- MAJOR: Principle removal or backward-incompatible redefinition
- MINOR: New principle or materially expanded guidance
- PATCH: Clarifications, wording, non-semantic refinements

**Compliance:** All specs, plans, and tasks MUST reference this constitution.
