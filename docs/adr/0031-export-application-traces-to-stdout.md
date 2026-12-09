---
status: accepted
---

# Export application traces to stdout

## Problem

Agent/model/tool spans alone omit request handling, state changes, validation,
publication, and failure paths. Requiring hosted tracing credentials also makes
local observability unavailable before an external account is configured.

## Proposed solution

Supersede ADR 0024's hosted-export requirement for the current implementation.
Use one OpenTelemetry provider with a batched console exporter, emitting one JSON
object per completed span to stdout. Share its context with OpenInference's
Agents SDK instrumentation and add application spans/events at HTTP, lifecycle,
state, data, generation, validation, and review boundaries. Record actual model
requests and emitted tool selections through SDK hooks.

Accept W3C trace context, return `x-trace-id`, and correlate sessions using hashed
identifiers. Export only allowlisted metadata, counts, timings, error types, and
outcomes. Exclude prompts, responses, tool payloads, profile values, notes,
credentials, and exception descriptions. No Langfuse client or network exporter
is configured. Tracing is enabled by default and can be disabled using
`ROGER_TRACING_ENABLED=false`.

## Why this decision

Stdout makes local traces available immediately and keeps application events
independent of a hosted backend. Native SDK instrumentation preserves real tool
and model execution boundaries. A small ASGI wrapper observes final body delivery
without changing the agent loop or the shared 120-second analysis deadline.

## Consequences

Console output contains structured span records alongside normal server logs.
Completed spans appear asynchronously and can be grouped by trace and parent IDs;
point events are included in their enclosing span. Batching avoids synchronous
export in request handling; shutdown flushing is bounded. This is best-effort
telemetry, not an audit log: abrupt exits or a full export queue may lose spans.
A future backend can replace the exporter. Browser submission itself is observed
when the server receives the request; no frontend telemetry or private reasoning
is collected. Historical hosted-trace acceptance criteria in the implementation
plan are deferred and superseded by this decision.
