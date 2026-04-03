---
id: 001
title: Create Phase 1 Incubation Constitution
stage: constitution
date: 2026-03-27
surface: agent
model: claude-opus-4-6
feature: none
branch: master
user: YASIR272
command: /sp.constitution
labels: ["constitution", "phase-1", "incubation", "project-setup"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - specs/constitution.md
  - .specify/memory/constitution.md
tests:
  - N/A
---

## Prompt

You are continuing the Customer Success Digital FTE project in Spec-Driven Development style.

We are currently in Phase 1: Incubation (Exploration & Prototyping).

Vault / Working Folder: Phase-1-Incubation
8 Agent Skills already created in .claude/skills/

Now create the Project Constitution for Phase 1 (Incubation Phase only).

Create this file: specs/constitution.md
(First create specs/ folder if it doesn't exist)

This constitution defines the rules, principles, and boundaries for the entire Incubation Phase.

Use this structure and fill it with appropriate content:

# Project Constitution - Phase 1: Incubation (Customer Success FTE)

## Core Principles
- This is exploration and prototyping phase — speed of learning > code perfection
- Heavy use of iteration and discovery with Claude Code
- All major decisions must be documented in specs/
- Human-in-the-loop is encouraged during incubation
- Focus on understanding requirements before building production system

## Phase 1 Scope (Incubation Only)
- Build a working Python prototype
- Discover requirements through sample tickets and iterations
- Define Agent Skills and MCP-style tools
- Document channel differences and escalation rules
- Create discovery-log.md and customer-success-fte-spec.md
- NO production concerns: No FastAPI, No Kafka, No Kubernetes, No Docker yet

## Technology Constraints (Phase 1)
- Language: Python (simple scripts)
- Storage: Local files + in-memory where possible
- Tools: Only filesystem tools + basic Python libraries
- No external services integration depth (mock where needed)
- Claude Code is the primary development partner

## Code Quality & Safety Rules
- Always create a ticket before generating any customer response
- Never give final answers on pricing, refunds, or legal matters — escalate
- All interactions must be logged
- Channel-aware responses: Email (formal), WhatsApp (casual & short), Web Form (structured)
- Document every discovered edge case

## Workflow Standards
- Ticket-first approach: create-ticket skill must run early
- Analyze → Ticket → Search Knowledge → Decide Escalation → Generate Response
- Update memory after every interaction
- Escalate early and often during incubation (better safe than wrong)

## Documentation Requirements
- Maintain discovery-log.md with all findings
- Create detailed specification in specs/customer-success-fte-spec.md
- All skills must have clear triggers and instructions

## Transition Criteria to Phase 2
- Working prototype that handles all 3 channels
- At least 20 edge cases documented
- Clear escalation rules finalized
- Channel-specific response patterns identified
- MCP-style tools defined and tested

After creating the file:
- Confirm the path: specs/constitution.md
- Output the first 20 lines of the constitution file
- End with exactly: "SUCCESS: constitution.md created for Phase 1 Incubation"

Execute now using your file tools.

## Response snapshot

Created two constitution files for the Customer Success Digital FTE project Phase 1 Incubation:

1. **`specs/constitution.md`** — User-facing constitution with 7 core principles, phase scope, technology constraints, safety rules, workflow standards (8-skill execution order), documentation requirements, transition criteria checklist, and governance section. Version 1.0.0.

2. **`.specify/memory/constitution.md`** — SDD template-based constitution with the same 7 principles expanded into declarative, testable statements. Includes Sync Impact Report as HTML comment, semantic versioning governance, and compliance requirements for dependent templates.

Both files are fully aligned and cross-reference each other in governance amendments.

## Outcome

- ✅ Impact: Established project governance foundation for Phase 1 Incubation with 7 principles, scope boundaries, and transition criteria
- 🧪 Tests: N/A (documentation artifact)
- 📁 Files: specs/constitution.md (created), .specify/memory/constitution.md (updated from template)
- 🔁 Next prompts: Create discovery-log.md, create specs/customer-success-fte-spec.md, begin prototype development
- 🧠 Reflection: User provided comprehensive structure; expanded with skill execution order and transition checklist for measurability

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Manual validation PASS — no unresolved placeholders, version matches, dates ISO format
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Validate constitution compliance during first /sp.plan execution
