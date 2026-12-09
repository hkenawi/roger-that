---
status: accepted
---

# Balance athletic fit and team strength in recommendations

## Problem

Ranking solely by playing fit favors teams the recruit comfortably exceeds,
even when those teams have a lower overall tennis level. The recruit needs a
balance between opportunity to compete and the strength of the team.

## Proposed solution

Keep the existing priority-sensitive athletic score, including its bounded senior
bonus, as the playing score. Add a separate recommendation score:

`fit weight × athletic score + (1 − fit weight) × team strength score`.

Default the fit weight to 0.5. Save it as athletic_fit_weight in the profile,
validated between 0 and 1. Let the user change it through a labeled profile slider
or an explicit conversational request; choosing a weight is not an interview gate.

Use mean known full-roster UTR, including seniors, for team strength. Select
singles or doubles based on athletic priority; both equally averages the two
means. Normalize using mean UTR / 16 × 100 and bound the result to 0–100. Exclude
missing ratings from means and retain unavailable scores when required inputs
are absent. Keep returning-roster benchmarks for playing fit unchanged.

Apply academic, financial, geographic, and must-play requirements before ranked
recommendations. Team strength cannot bypass a failed required discipline.
Sort before pagination and use the same combined score for shortlist ordering.
Show recommendation and playing scores separately with the selected balance.

## Why this decision

The user chose a 50/50 default and requested control over that balance. Putting
both inputs on a common fixed scale permits a transparent weighted average.
Fixed normalization preserves score meaning when filters or candidate pools
change. Separate scores prevent team prestige from masquerading as playing fit.

## Consequences

A stronger team with somewhat lower playing fit can outrank an easier team.
Weights affect ordering, not the independent must-play thresholds. Current
shortlist summaries and order respond to saved balance changes; new discovery
requires another requested analysis. Historical assessments retain their prior
profile. Ratings, missing observations, and assumed senior departures still limit
interpretation: neither score is a selection probability or playing guarantee.
This supersedes the pure-fit ranking formula in ADR 0033 while retaining its
priority and eligibility rules. The normalization and weighting remain simple,
tunable heuristics rather than a calibrated recruitment model.
