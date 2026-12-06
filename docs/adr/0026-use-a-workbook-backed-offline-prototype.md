---
status: accepted
---

# Use a workbook-backed offline prototype

## Problem

Live school research adds service configuration and retrieval failure handling
to a class project that already has a substantial supplied test catalog. The
workbook can demonstrate discovery, filtering, roster comparison, and drafting,
but does not establish current facts or full future playing-opportunity evidence.

## Proposed solution

Use the supplied workbook as the initial application's test-data snapshot and
defer web research. Read it once at startup, validate each sheet into Pydantic records,
and keep one in-memory collection per sheet with lookup indexes for the joins.
Each row is a record; an entire sheet is a collection of records. These are
JSON-serializable structures, not a requirement to generate or maintain separate
JSON files. Preserve source comments, hyperlinks, missing values, rank bands,
campus distinctions, dates, and discipline-specific generated-rating flags.

Expose catalog lookup and explicit calculation tools to the primary agent.
Do not insert the entire workbook into conversation context. Demonstrate
workbook-backed school discovery, criterion filtering, historical academic and
cost comparisons, roster/rating comparisons, shortlisting, and copyable drafts.
Label the dataset as a test snapshot throughout the relevant user views.

Scope tennis conclusions to the supplied roster and benchmark evidence. Missing
match usage, partnerships, or future roster changes must produce limited or
unavailable assessments rather than invented playing positions. Do not require
an additional fictional match-scenario layer for this reduced prototype.

The founder separately accepted using annual tuition and required fees as the
budget basis under ADR-0015. A workbook-backed comparison uses the recorded
2024–25 values, with the budget and labels stated on that same basis. Current
tuition-only comparisons, climate measures, transfer-specific admissions, and
other unsupported facts remain unavailable rather than being inferred.

## Why this decision

The founder accepted deferring web search after reviewing the workbook's
suitability for a project-level demonstration rather than a full production adviser.
The agent can still demonstrate tool selection, structured results, a bounded
critic, stateful refinement, evaluations, and standard tracing with local data.

## Consequences

This replaces initial live-research requirements in ADR-0004,
ADR-0010, ADR-0013, ADR-0016, and ADR-0023 with catalog-backed retrieval; those
ADRs are marked superseded rather than left as current requirements.
It also narrows the business proposal's real-current-fact and full opportunity
assessment scope. Documentation and the interface must state those limits; a
design-document caveat alone does not make an unsupported feature implemented.

The application needs an Excel reader at startup but no search API or HTML
extractor in its initial recruiting workflow. Dataset validation and aliases
remain necessary. The production roadmap must address current applicable
institution facts, verified or licensed rating data, actual dated match usage,
roster transitions, and refresh procedures. Carry web research as deferred work
in the final implementation plan. Offline refers to catalog retrieval; selected
remote models and hosted Langfuse tracing remain part of the application.
