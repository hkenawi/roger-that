---
status: accepted
---

# Use a simple conversational interface with a visible profile

## Problem

A chat-only interface makes it difficult for recruits to inspect and correct the
information used in recommendations or review an exact outgoing introduction.
A complex frontend would add unnecessary work to a solo project.

## Proposed solution

Use FastAPI with plain HTML, CSS, and JavaScript for chat, player-profile,
shortlist, and message-review views. Allow direct profile editing as well as
conversational updates, with both paths updating the same underlying profile.
Keep the message-review panel for one editable introduction at a time, following
ADR-0020. Live sending is deferred; provide the accepted Copy introduction
placeholder with Draft ready and Copied states.
Apply clear explicit statements immediately and clarify ambiguous or inferred
changes as described in ADR-0012.
Withhold draft answer text until the judge passes it or the application returns
the limited response required by ADR-0005. Progress streaming is not required.
Include the user-opened Agent Activity tab described in ADR-0011, populated after
the response finishes with the tool calls that were made.

## Why this decision

Conversation supports discovery while visible records give the recruit control
over their information and outgoing messages. A plain frontend follows the
approach used in Bibs and Gerry and avoids an additional frontend framework.

## Consequences

The frontend must keep displayed records consistent with server-held records
and show errors or unresolved updates clearly. Detailed layouts, field validation,
assessment invalidation, and detailed activity-tab presentation remain open.
Overlapping session operations follow ADR-0009. SSE and model-token streaming are not
requirements, and there is no React dependency in the initial implementation.
