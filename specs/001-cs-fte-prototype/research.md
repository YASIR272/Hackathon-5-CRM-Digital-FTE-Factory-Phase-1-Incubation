# Research: Customer Success FTE Prototype

**Branch**: `001-cs-fte-prototype` | **Date**: 2026-03-27
**Phase**: 0 — Research & Decisions

## Summary

All technical decisions for the Phase 1 prototype are resolved.
No NEEDS CLARIFICATION items remain. This is an incubation prototype
with deliberately minimal technology choices.

## Decision Log

### D1: Pipeline Orchestration — Sequential Function Calls

**Decision**: Simple sequential function calls in `pipeline.py`.
Each skill is a Python function (input dict → output dict).

**Rationale**: Simplest debuggable pattern. No DI, no plugins,
no event bus. Sufficient for incubation.

**Rejected**: Class-based pipeline (over-engineered), event-driven
(unnecessary complexity), async (no concurrency needs).

### D2: Knowledge Base — Keyword String Matching

**Decision**: Markdown files searched with keyword extraction +
substring match. Ranked by term frequency.

**Rationale**: Tests KB-grounding hypothesis without external
dependencies. Small corpus (5-10 articles) makes this viable.

**Rejected**: Vector embeddings (requires pip), SQLite FTS (adds
DB dependency), pre-indexed JSON (unnecessary complexity).

### D3: Channel Adaptation — Template-Based Responses

**Decision**: In-code templates per channel defining greeting,
body structure, sign-off, max length, ticket reference format.

**Rationale**: Makes channel differences explicit and iterable.
Adding a channel = adding one template definition.

**Rejected**: Single response with post-processing (harder to
debug), external template files (marginal benefit), LLM-based
tone adaptation (not available in stdlib).

### D4: Escalation — Deterministic Rule-Based Decision Tree

**Decision**: Check mandatory rules first (short-circuit), then
confidence threshold, then customer health. Returns structured
decision object.

**Rationale**: Deterministic rules are auditable, testable, and
produce explainable escalation reasons.

**Rejected**: ML scoring (no training data, needs pip), weighted
feature vector (over-engineered for 7 rules), external rules
engine (unnecessary dependency).

### D5: Storage — JSON Files in data/ Directory

**Decision**: One JSON file per ticket, per customer. Date-partitioned
directories for logs. No database, no indexing.

**Rationale**: Inspectable, portable, zero-setup. Performance
irrelevant for 20-message test set. Structure mirrors production
database schema.

**Rejected**: SQLite (adds complexity), single monolithic JSON
(poor access patterns), in-memory only (loses state between runs).

## Unresolved Items

None — all decisions are final for Phase 1.
