---
status: accepted
---

# Supply the current profile to each generator step

## Problem

A complete natural-language request can produce partial profile updates or enum
validation retries. Missing saved fields then cause redundant clarification,
even when the recruit already supplied the answers. Losing a stated credential
can also admit incompatible degree records. Slow turns previously reported a
review timeout regardless of the stage actually running, making diagnosis hard.

## Proposed solution

Use SDK dynamic instructions to include the current confirmed profile and its
missing recommendation fields on every generator step. Treat that JSON as data,
check the full conversation for supplied answers, and save all explicit fields
before asking another question. Continue a pending search after clarification.

Constrain profile-tool field names with an enum. Accept case differences in
existing recruiting-path, team, and degree-level choices without introducing
new choices or fuzzy identity matching. Preserve explicit degree credentials.

Keep full SDK history as agreed. Give the critic the visible conversation's
role/content plus current-turn evidence; do not duplicate prior tool payloads
inside visible messages. Record the actual generation/validation/review stage
and log model-stage timings and timeout counts without logging personal inputs.
The shared 120-second ceiling and three-feedback-return maximum remain intact.

## Why this decision

Direct state makes the model less dependent on extra state-read calls and on
remembering which fields it has successfully saved. Typed fields and casing
normalization avoid preventable repair loops. This keeps one autonomous generator
and ordinary SDK tools, without another extraction agent or a brittle parser of
recruits' natural-language messages.

## Consequences

Dynamic state adds a small instruction suffix and changes when profile facts
change. Real-model behavior remains stochastic, so fixed regression cases cover
the complete request and continuation after a clarification. Logs and timeout
messages identify the stage; a generic timeout does not establish that the critic
was responsible. These changes do not compact conversation history or loosen
academic, financial, or location requirements.
