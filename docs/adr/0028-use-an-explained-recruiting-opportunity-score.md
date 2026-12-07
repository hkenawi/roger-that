---
status: accepted
---

# Use an explained recruiting opportunity score

## Problem

The recruit wants an estimate of athletic fit for a team based on their UTRs,
the team's player ratings, and senior turnover. The workbook has no recruiting
outcomes with which to calibrate a probability of team selection. A numerical
percentage would imply a level of certainty these inputs do not establish.

## Proposed solution

Present a clearly labeled 0–100 recruiting opportunity score. Use singles
ratings for singles requests and doubles ratings for doubles requests. When the
recruit does not specify a discipline, return one combined score and explain
the contributions from both disciplines.

Assume seniors leave for the modeled scenario and explicitly disclose that
assumption in the answer. This is a scenario assumption, not confirmation of
actual departures or available recruiting places. Do not introduce a roster-size
limit. Keep roster-entry assessment distinct from a claim of regular match play.
Missing discipline evidence must be disclosed rather than silently substituted.

The exact benchmark, rating-to-points conversion, combined weighting, senior
adjustment, and missing-data behavior remain to be agreed before implementation.
This ADR records the accepted meaning and scope, not a completed scoring tool.

## Why this decision

The founder selected a score after considering a sigmoid-based estimated
percentage. A score can make the chosen assumptions visible without presenting
unvalidated recruitment odds. Discipline-specific inputs and an explained combined
result follow the founder's requested behavior.

## Consequences

Calculate the metric in Python and return its inputs and component calculations
for Roger to explain. Label results as workbook-based estimates; retain generated
rating flags and explain that other recruits and coaching decisions are unknown.
The score does not establish admission, selection, scholarship, partnership, or
playing time. Existing recommendation eligibility rules remain separate from
this athletic assessment; no weighted academic or financial fit score is added.
