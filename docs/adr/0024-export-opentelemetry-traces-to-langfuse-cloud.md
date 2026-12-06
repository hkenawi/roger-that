---
status: accepted
---

# Export OpenTelemetry traces to Langfuse Cloud

## Problem

Roger needs developer visibility into agent runs, tool execution, model usage,
and judge revisions. The founder also wants practical experience with
OpenTelemetry and Langfuse rather than limiting observability to local logs.

## Proposed solution

Use OpenTelemetry-compatible instrumentation with hosted Langfuse Cloud on its
free Hobby plan. Start from Langfuse's documented OpenAI Agents SDK integration,
using the OpenInference agent instrumentor and Langfuse's Python SDK to collect
and export agent, model, tool, and judge activity. Keep the user-facing completed
tool-call tab separate from this developer tracing view.

## Why this decision

Langfuse documents a free hosted plan and a compact integration matching the
framework and observability approach taught in the course. Hosted export avoids
running a separate observability deployment or collector infrastructure for the
initial project.

## Consequences

Setup requires a Langfuse project and server-side credentials, and trace usage
must fit the account's free allowance. Verify model spans and usage capture with
the selected Gemini/LiteLLM path rather than assuming OpenAI-model examples
prove compatibility. Exact instrumentation versions, exported payload fields,
filtering, and flush behavior remain open. Credentials must not enter traces;
observability failures must not prevent a user request from completing or extend
the 120-second analysis deadline. Do not count the tool-call tab alone as the
course's standard-tracing integration.
