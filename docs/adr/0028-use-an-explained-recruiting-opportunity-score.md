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

Use the returning players' linearly interpolated 25th-percentile rating as the
benchmark in each requested discipline. Calculate rating points as
`50 + 25 × (recruit UTR − benchmark)`, bounded to 0–100. For an unspecified
discipline, equally average the singles and doubles rating points. Add
`15 × (listed seniors / original roster count)` once, bound the final result to
0–100, and round it to two decimal places.

Missing required recruit ratings or returning-player benchmarks produce an
unavailable score with actionable reasons; a combined result requires both
disciplines. Unknown senior statuses remain in the returning comparison and
are disclosed. Preserve sample sizes and generated-rating counts.

Keep the replaceable anchors together in `ScoringParameters` in
`src/recruiting_data/opportunity.py`, with an algorithm version returned alongside
the results. The founder approved this initial heuristic for implementation and
expects the algorithm to be adjustable as the project develops.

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
