---
status: accepted
---

# Allow one active operation per session

## Problem

Concurrent messages or profile edits in the same session could make an answer
use outdated preferences or cause inconsistent changes to the in-memory state.

## Proposed solution

Allow one active operation per session. Disable conflicting frontend controls
while the session is busy and reject overlapping operations on the server.
Independent sessions can operate concurrently.

## Why this decision

This avoids queuing and concurrent-edit machinery in the initial implementation
while making the profile used for each request easier to understand. Frontend
controls alone are insufficient to enforce the rule.

## Consequences

The server needs per-session coordination and must release the session when an
operation completes or fails. A busy response should preserve unsent user input.
This does not decide whether independent read-only tool calls within one agent
turn may run concurrently; exact error responses and cancellation remain open.
