---
status: accepted
---

# Use OpenAI Agents SDK with Gemini

## Problem

Roger needs a framework for tool selection, agent execution, and structured
results while remaining small enough for a solo implementation. The model
should follow the Gemini setup used in Bibs and Gerry.

## Proposed solution

Use OpenAI Agents SDK with its `LitellmModel` adapter and Gemini on Vertex AI.
The intended starting configuration is `vertex_ai/gemini-3.5-flash-lite` in the
`global` location, matching the configured defaults in both existing projects.

## Why this decision

The SDK matches the course's compact agent-and-function-tool examples, and Gerry
already demonstrates the selected Gemini integration. LangGraph offers more
explicit workflow branching and checkpoint orchestration, but Roger's current
agent loop and bounded review process do not require a graph runtime.

## Consequences

The implementation depends on the SDK-to-LiteLLM-to-Vertex integration, whose
tool calling and structured results must be verified with the selected model.
Configured defaults are not proof of live model availability. Dependency
versions, model settings, and retries remain open rather than being inherited
wholesale from the earlier projects. Tracing follows ADR-0024; model-token
streaming is not required under ADR-0003.
