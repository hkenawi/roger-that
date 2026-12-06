---
status: accepted
---

# Show completed agent activity in an expandable tab

## Problem

The recruit wants to inspect how Roger investigated a request, while the initial
frontend should remain simple and avoid progress-streaming infrastructure.

## Proposed solution

Provide an expandable Agent Activity tab populated when a response finishes.
Return session-scoped records of the actual tool calls alongside the final
answer. The tab is a tool-call history, not a generated narrative of how the
agent thought. Remove reasoning summaries, private chain-of-thought displays,
and separate judge-review narratives from this feature.

## Why this decision

An inspectable tool-call history gives the recruit sufficient visibility while
keeping the interface and implementation small. Returning it with the completed
response avoids SSE, polling, and live token rendering in the initial interface.

## Consequences

Tool execution needs enough instrumentation to collect call records, which
disappear with the in-memory session. The tab does not update live or replace
the developer tracing integration selected in ADR-0024. Exact displayed call fields,
result previews, output truncation, and handling of failed requests remain open;
private reasoning and rejected draft answers are not tab content.
