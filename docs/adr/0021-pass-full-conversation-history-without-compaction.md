---
status: accepted
---

# Pass full conversation history without compaction

## Problem

Roger needs conversational continuity, but designing history retrieval,
summarization, or context-selection machinery would add complexity for the
short conversations expected in the initial application.

## Proposed solution

Pass the complete accumulated conversation history to the primary agent on each
turn. Retain that history in the existing in-memory session store. Do not add a
sliding conversation window, history summarization, compaction, or an older-turn
retrieval workflow initially.

## Why this decision

The founder expects short conversations and prefers straightforward history
handling over anticipatory context-management infrastructure.

## Consequences

Model input grows as the session continues, including retained tool messages.
This does not require inserting unrelated evidence records or the full tennis
dataset into every request. Tool-output limits remain part of the tool design;
if actual conversations expose a context-limit problem, revisit this decision
rather than silently trimming the user's conversation.
