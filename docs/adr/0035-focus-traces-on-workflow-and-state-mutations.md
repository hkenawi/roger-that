---
status: accepted
---

# Focus traces on workflow and state mutations

## Problem

Infrastructure and data-operation spans made stdout traces verbose, while the
critic's feedback and tool arguments needed to explain repeated searches were
missing. The user requested the original request/generator/tool/critic scope,
with profile and shortlist mutations retained.

## Proposed solution

Keep HTTP request and turn spans, generator attempts, standard SDK agent/model/
tool spans, critic reviews, revisions/failures, and profile/shortlist mutations.
Suppress application lifecycle, data loading, session bookkeeping, domain
search/comparison/scoring spans, incidental counts, and redundant start/end events.
A central allowlist owns this scope; initialize the application tracer explicitly
rather than enabling a process-global provider and unrelated automatic spans.

Add concise CriticVerdict feedback to critic verdict events and deterministic
validation feedback to rejected-candidate events. Attach SDK call IDs and actual
arguments to tool spans. Add a call sequence and hashed pre-call profile state
so repeated searches can be distinguished from searches after state changes.
Preserve timestamps, trace/parent IDs, outcomes, exception types, and model token
usage. Keep stdout JSON export and existing execution/revision/time limits.

## Why this decision

The retained spans follow the user's original debugging questions. Native SDK
instrumentation preserves execution timing without duplicate hook events.
Arguments and feedback explain what changed between attempts, which tool names
alone cannot establish. Profile fingerprints provide state correlation without
repeating a full profile snapshot for each search.

## Consequences

This supersedes ADR 0031's metadata-only payload policy and the earlier exhaustive
trace catalog. Tool arguments can contain profile edits and notes; critic feedback
may quote supplied facts. They are now intentional developer-log contents. Full
chat messages, complete tool results, exception descriptions/stacks, and private
reasoning remain excluded. Trace access should be treated as access to application
data. SDK support spans remain connected to preserve their parent hierarchy.
Instrumentation outside the retained allowlist is inactive. Request behavior is
unchanged; repeated searches are observable but are not automatically prevented.
