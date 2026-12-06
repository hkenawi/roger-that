---
status: accepted
---

# Review substantive answers with a bounded judge

## Problem

The primary agent can produce a response that does not sufficiently answer a
recruit's request. Reviewing every conversational acknowledgment would add
latency without comparable value, and a fixed list of criterion scores would
overcomplicate the desired review.

## Proposed solution

Use a separate judge to review substantive research answers, playing-opportunity
assessments, recommendations, and introduction drafts. Greetings, acknowledgments,
and ordinary interview questions bypass this review. Supply the judge with the
request, relevant conversation and confirmed profile, retrieved evidence, tool
outcomes, and proposed answer. The judge takes a holistic view of whether the
whole response sufficiently answers the user's query, returning a structured
sufficient/insufficient verdict and a concise explanation. It does not assign
separate criterion scores or enforce a fixed scoring rubric.

Application code permits at most three returns of insufficient-answer feedback
from the judge to the primary agent. This allows one initial draft and up to
three revisions; the third revision can receive a final review, but cannot
trigger a fourth return to the primary agent. The judge has no sending,
profile-editing, or human-approval authority.
All reviews and revisions share the 120-second analysis deadline in ADR-0022;
the revision limit does not override the deadline.

If the final review remains insufficient, return a clearly limited response
identifying unresolved points rather than presenting rejected content as having
passed. Prefer a different, similarly capable judge model only if free API access
and adequate quota are verified; a free chat interface alone does not establish
API access. Use the primary Gemini model with the separate judge prompt when
the alternative is unavailable, rate-limited, or unsuitable. If neither judge
can complete review, report that review could not complete rather than silently
bypassing it.

## Why this decision

This follows the course's generator-critic pattern while keeping the judge's
responsibility simple: assess overall answer sufficiency. A code-enforced
revision limit prevents an unbounded feedback loop, and a different model may
offer a different perspective if usable free access is available.

## Consequences

A substantive response can require up to four primary-agent drafts and four
judge reviews, increasing latency and model usage. A holistic verdict can vary
between runs and is not proof of correctness. Alternate-model access, capability,
quota, the exact verdict schema, how the limited response is produced, and
provider timeout and retry limits remain open. Python still enforces calculations
and action permissions independently of the judge's opinion.
