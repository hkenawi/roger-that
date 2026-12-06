---
status: accepted
---

# Use anonymous sessions without login

## Problem

Roger needs to associate conversation, profile, and shortlist information with
the current visitor without adding account registration or sign-in workflows.

## Proposed solution

Use anonymous session management for the initial application, with no user
accounts or login. Identify the session's information independently from the
model's conversational recollection. Store conversation history, player profiles,
shortlists, drafts, research evidence, and other session records in process
memory; the founder explicitly accepts that this information disappears when
the backend process restarts. There is no persistent session database initially.
Retain the server-issued session identifier in the browser tab's `sessionStorage`
so reloading that tab can restore its session while the server retains it. Do
not add idle expiration or automatic store eviction in the initial version.

## Why this decision

The founder prefers the lightweight session experience used in Bibs and Gerry.
This keeps the demonstration focused on recruiting behavior rather than account
administration. Both projects use process-local server memory; Bibs retains its
session identifier in browser session storage across tab refreshes, while Gerry
keeps its identifier in JavaScript memory and starts a new chat after refresh.

## Consequences

Cross-device identity, account recovery, and recovery after backend replacement
are not provided. This explicitly narrows the business proposal's B16 and
section 14 continuity goal to the lifetime of the retained in-memory session;
the project must not claim durable memory across sessions. Session identifier
validation, explicit reset behavior, and session isolation still need detailed
design. The founder expects one deployment instance, so distributed session
storage and routing are outside the initial design; separate Python processes
would still have separate stores. Memory can grow until sessions are explicitly
removed or the process restarts. Live email delivery and its associated recovery
requirements are deferred under ADR-0020.
