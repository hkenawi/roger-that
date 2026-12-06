---
status: accepted
---

# Distinguish required and preferred school criteria

## Problem

Treating every preference as a strict filter can remove useful programs, while
treating an explicit requirement as optional can recommend a confirmed mismatch.
Missing evidence also needs to remain distinct from a demonstrated mismatch.

## Proposed solution

Represent each school-selection criterion with an explicit required or preferred
designation. Use clear player statements to set that designation and clarify
ambiguous language before using it to exclude programs. Preserve unverified facts
as unknown instead of treating them as confirmed matches or mismatches.

Treat the annual tuition and required fees budget as a hard ceiling: exclude a
school as soon as the applicable amount exceeds it. The founder approved this
combined cost basis to match the workbook; label the budget accordingly and
keep food and housing separate. Do not ask an additional hard-versus-soft budget
question by default. Perform the comparison in Python using compatible periods,
currencies, residency, and degree levels; an unknown applicable amount remains
unknown rather than an assumed match or mismatch.

For a workbook-backed demonstration, show the recorded 2024–25 amounts as
snapshot/test data rather than current entry-year quotes. Accepting this budget
basis does not decide whether the application removes live web research.

Defer ordered preference lists, numerical priority weights, and a weighted
ranking system from the initial version. Preserve relevant expressed preferences
for explanations without adding a priority-configuration workflow now.

## Why this decision

This keeps exact filtering aligned with what the recruit actually required and
lets recommendations explain trade-offs among softer preferences.

## Consequences

The profile and comparison tools must retain criterion designation and evidence
availability. A program with unverified required facts cannot be described as a
confirmed match. Schools over the applicable tuition and required fees ceiling
are removed even if their other characteristics are attractive; unconfirmed aid
must not be assumed
to make them affordable. Temporary explorations follow ADR-0012. A minimal
presentation order still needs to be chosen without expanding this into a
priority-weighting design exercise.

- [ ] Potential future TODO for the final implementation plan: consider explicit
  preference ordering or weighted ranking after the initial version. This is
  deferred work, not a required implementation step or a blocker to the plan.
