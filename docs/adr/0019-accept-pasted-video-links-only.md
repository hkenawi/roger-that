---
status: superseded by ADR-0029
---

# Accept pasted video links only

## Problem

An introduction may include a recruit's video, but accepting uploaded video
files would require file handling, hosting, and shareable-link management.

## Proposed solution

Accept player-pasted recruiting-video links for inclusion in the reviewed
introduction. Do not add video-file uploads or hosting to the initial version.
The link is part of the reviewed introduction version. Live delivery is deferred
under ADR-0020.

## Why this decision

The founder selected links only because they support the outreach journey
without adding video-storage infrastructure or a new processing workflow.

## Consequences

The recruit supplies and controls the hosted video and its sharing permissions.
Roger must not imply that accepting a URL establishes that its content or access
permissions have been verified. Exact URL validation and presentation remain
open; video uploads, hosting, editing, and analysis are outside the initial flow.
