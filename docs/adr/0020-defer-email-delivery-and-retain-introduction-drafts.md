---
status: superseded by ADR-0029
---

# Defer email delivery and retain introduction drafts

## Problem

Sending from individual players' mailboxes introduces authorization and sender
integration work that the founder has chosen to skip for now. The initial
application still needs a useful endpoint after researching and selecting a
program.

## Proposed solution

Defer live email delivery, sender-provider selection, and mailbox connections.
Retain editable, school-specific introduction drafts prepared one program at a
time, including selected player facts and optional pasted video links. Preserve
the review interface and distinguish draft versions when edits are made.

Use a copyable introduction with a Copy introduction button and a clear Draft
ready or Copied state. The recruit reviews and edits the draft, then copies the
current subject and body for use in their own email application. This is a
copying operation, not a simulated sending operation.

## Why this decision

The founder explicitly deferred sending to keep the initial implementation
focused on recruiting research and useful introduction preparation. The founder
accepted the copyable draft as a useful endpoint without mailbox setup or an
email-delivery dependency.

## Consequences

This supersedes ADR-0018's live Send button and approval-to-delivery workflow,
while retaining individual drafting and reviewed content. It narrows the
business proposal's initial endpoint from controlled real delivery to draft
preparation. Do not implement sender credentials, OAuth, send retries, or fake
sent/delivered states now; those belong to a later return to live delivery.
Reviewing or copying a draft alone must not be claimed as an implemented
approval-gated email-sending course concept. Carry live delivery as deferred
work in the final implementation plan.
