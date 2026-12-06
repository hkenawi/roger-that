---
status: accepted
---

# Limit analysis to 120 seconds

## Problem

Live research and repeated judge feedback can make a substantive request take
too long. Independent timeouts for every stage could add up beyond the
founder's maximum acceptable analysis time.

## Proposed solution

Enforce one application-controlled deadline of at most 120 seconds for the
complete analysis request, including primary-agent work, source calls, retries,
judge reviews, and revisions. Stage timeouts must respect the remaining shared
budget. Stop work when the deadline is reached and return completed usable work
with an explicit incomplete or timeout outcome when necessary.

## Why this decision

The founder explicitly requires analysis to take no more than 120 seconds and
rejected the earlier three-minute proposal. A shared deadline makes the limit
apply to the whole workflow rather than resetting with each revision.

## Consequences

The three allowed judge feedback returns are an upper bound, not a promise that
all three will occur. Deadline handling must not start an extra model call after
the budget expires or claim that an unreviewed draft passed review. Exact lower
search/read call ceilings, stage allocation, and partial-result formatting remain
open; the earlier proposed ten-search/twenty-read limits were not accepted.
