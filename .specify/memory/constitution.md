<!-- Sync Impact Report
  Version change: 0.0.0 → 1.0.0 (initial ratification)
  Modified principles: N/A (first version)
  Added sections:
    - Core Principles (7 principles: Exploration-First, Ticket-First Workflow,
      Channel-Aware Responses, Safety & Escalation, Human-in-the-Loop,
      Discovery Documentation, Iterative Prototyping)
    - Phase 1 Scope & Technology Constraints
    - Workflow Standards & Safety Rules
    - Governance
  Removed sections: N/A
  Templates requiring updates:
    - .specify/templates/plan-template.md — ⚠ pending (Constitution Check
      section references generic gates; update when first plan is generated)
    - .specify/templates/spec-template.md — ✅ compatible (no conflicts)
    - .specify/templates/tasks-template.md — ✅ compatible (no conflicts)
  Follow-up TODOs: None
-->

# Customer Success Digital FTE Constitution
# Phase 1: Incubation (Exploration & Prototyping)

## Core Principles

### I. Exploration-First

Speed of learning takes priority over code perfection during Phase 1.
Every experiment MUST produce a documented outcome (success, failure,
or insight) in `discovery-log.md`. Throwaway code is acceptable;
throwaway knowledge is not.

### II. Ticket-First Workflow

Every customer interaction MUST begin with ticket creation via the
`create-ticket` skill before any response generation occurs. No
customer-facing output is permitted without a tracked ticket. The
processing order is: Analyze → Ticket → Search Knowledge → Decide
Escalation → Generate Response.

### III. Channel-Aware Responses

All generated responses MUST respect channel conventions:
- **Email**: Formal tone, full sentences, structured with greeting
  and sign-off.
- **WhatsApp**: Casual, concise (under 300 characters where possible),
  emoji-tolerant.
- **Web Form**: Structured, reference ticket number, include next-steps.

Channel MUST be detected and applied automatically; responses that
ignore channel context are considered defects.

### IV. Safety & Escalation

The agent MUST NOT provide final answers on pricing, refunds, legal
matters, account closures, or SLA commitments. These MUST be escalated
to a human agent. During incubation, the default posture is to escalate
early and often — a false escalation is preferable to an incorrect
autonomous answer.

### V. Human-in-the-Loop

Human judgment is a first-class tool. The agent MUST invoke the user
for: ambiguous requirements, unforeseen dependencies, architectural
uncertainty, and completion checkpoints. During Phase 1, autonomous
decision-making is limited to well-understood, low-risk operations.

### VI. Discovery Documentation

Every discovered edge case, requirement gap, or behavioral insight
MUST be recorded in `discovery-log.md` with date, context, and
resolution status. The target is a minimum of 20 documented edge
cases before Phase 2 transition.

### VII. Iterative Prototyping

All work MUST follow small, testable increments. Each iteration
MUST be demonstrable and produce observable output. No multi-day
silent development — every working session MUST end with a commit
or documented finding.

## Phase 1 Scope & Technology Constraints

**In Scope:**
- Working Python prototype for customer success ticket handling
- Three-channel support: Email, WhatsApp, Web Form
- Agent Skills definition and MCP-style tool design
- Channel difference documentation and escalation rule discovery
- `discovery-log.md` and `specs/customer-success-fte-spec.md` creation
- Knowledge base search and conversation memory prototyping

**Out of Scope (Phase 1 exclusions):**
- Production infrastructure: No FastAPI, No Kafka, No Kubernetes,
  No Docker
- External service deep integration (mock where needed)
- Performance optimization or load testing
- CI/CD pipeline configuration
- User authentication or multi-tenancy

**Technology Stack:**
- **Language**: Python (simple scripts, no framework dependencies)
- **Storage**: Local files + in-memory structures
- **Tools**: Filesystem tools + basic Python standard library
- **External services**: Mocked where needed
- **Development partner**: Claude Code as primary assistant

## Workflow Standards & Safety Rules

### Interaction Logging

All customer interactions MUST be logged via the `log-interaction`
skill. Logs MUST capture: timestamp, channel, ticket ID, input
summary, response summary, escalation decision, and outcome.

### Memory Updates

The `update-conversation-memory` skill MUST run after every
interaction to maintain context continuity across conversations.

### Edge Case Documentation

When a new edge case is encountered, it MUST be appended to
`discovery-log.md` before the current task is marked complete.

### Skill Execution Order

Skills MUST be invoked in this order for standard interactions:
1. `analyze-customer-message` — understand intent and sentiment
2. `create-ticket` — establish tracking
3. `get-customer-history` — retrieve context
4. `search-knowledge-base` — find relevant information
5. `decide-escalation` — determine if human handoff is needed
6. `generate-channel-response` — produce channel-appropriate reply
7. `log-interaction` — record the exchange
8. `update-conversation-memory` — persist context

## Governance

This constitution governs all development activity within
Phase 1: Incubation. It supersedes ad-hoc decisions and MUST be
consulted before introducing new patterns, tools, or workflows.

**Amendment procedure:**
1. Propose change with rationale in a PHR or discussion.
2. Obtain explicit human approval.
3. Update this file with version increment and amended date.
4. Propagate changes to dependent templates if affected.

**Versioning policy:** Semantic versioning (MAJOR.MINOR.PATCH).
- MAJOR: Principle removal or redefinition.
- MINOR: New principle or materially expanded guidance.
- PATCH: Clarifications, wording, and non-semantic refinements.

**Compliance:** All specs, plans, and tasks MUST reference this
constitution. The plan template's "Constitution Check" section
MUST validate against the principles listed above.

**Version**: 1.0.0 | **Ratified**: 2026-03-27 | **Last Amended**: 2026-03-27
