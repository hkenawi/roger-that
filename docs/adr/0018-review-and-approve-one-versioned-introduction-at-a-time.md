---
status: superseded by ADR-0029
---

# Review and approve one versioned introduction at a time

## Problem

Outreach needs school-specific preparation and an explicit link between the
message a recruit reviews and the message actually sent. Batch preparation or
unversioned edits could make that relationship harder to understand.

## Proposed solution

Prepare introductions for one school/program at a time in the initial version.
Require an explicit Send button in the message-review panel showing the exact
subject, body, included links, intended coach/program, and actual controlled
delivery destination. Bind approval to the exact reviewed introduction version;
an edit before sending requires fresh approval of the changed version.

## Why this decision

The founder chose individual preparation to keep personalization and review
simple. A visible action and version-bound approval make the recruit's
authorization concrete rather than relying on an ambiguous conversational
instruction or a later model reconstruction of the message.

## Consequences

Drafts and approvals need consistent version information in the in-memory store.
The sender must use the approved content and delivery information exactly.
Batch outreach is not part of the initial workflow, and video links follow
ADR-0019. Sender provider, approval execution mechanism, and delivery-state and
retry details remain open; selecting this workflow does not authorize any email
to be sent during technical discovery.
