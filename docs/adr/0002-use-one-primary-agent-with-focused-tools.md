---
status: accepted
---

# Use one autonomous primary agent with focused tools

## Problem

Roger must interview recruits, investigate evidence, explain comparisons, and
prepare outreach without a large collection of collaborating specialists.

## Proposed solution

Use one primary conversational agent that autonomously selects detailed,
focused tools for the recruit's request. Keep mechanical rules in tools and
application code, with a separate answer-review judge described in ADR-0005.

## Why this decision

A single primary agent keeps conversation ownership clear and avoids routing
and handoff machinery before there is evidence that specialists are needed.
Focused tools provide testable behavior without removing the agent's autonomy
to choose how to investigate a request.

## Consequences

The primary agent must have clear tool descriptions and relevant context for
its different responsibilities. Exact tool interfaces, permissions, and call
limits remain to be designed. Answer review adds a second model role without
distributing the primary recruiting workflow across specialist agents.
