---
status: superseded by ADR-0026
---

# Research real school facts live

## Problem

Roger needs real school information for any requested institution, and a fixed
prepared collection would limit coverage and require separate maintenance.
Fetching the same source repeatedly during an immediate follow-up also adds
avoidable latency.

## Proposed solution

Acquire real school facts through live research when needed, including for
institutions with prepared tennis scenarios. Retain retrieved evidence for reuse
within the research session, expose retrieval dates, and provide an explicit
refresh option. Keep synthetic tennis evidence distinct from published school
facts.

Expose web search and source reading as separate tools, following ADR-0010.
Ground material school claims in the responsible primary sources under ADR-0023.

Retain evidence in simple typed records within the in-memory session. Each record
contains an evidence identifier, institution/program, fact and units, applicable
period, source URL, retrieval time, a short supporting excerpt, and limitations;
exact field types and validation are still to be specified.

## Why this decision

This supports school research beyond the prepared tennis collection while
allowing immediate follow-up questions to use evidence already obtained.
Straightforward evidence storage is a requirement of this approach.

## Consequences

Research depends on external sources and may return missing, conflicting, or
outdated publications even when fetched recently. Evidence is lost with the
session store and must be researched again afterward. Exact record types,
cross-session sharing, cache expiration, source selection, and failure handling
remain open. A retrieval timestamp does not replace the fact's applicable
academic year or season, and live research must not manufacture missing tennis
scenarios.
