---
status: accepted
---

# Combine overall academics, tennis strength, and athletic fit

## Problem

Balancing only playing fit and team UTR cannot express a recruit's preference for
academic quality. Showing several opportunity scores in initial recommendations
also distracts from the ordered list. Overall undergraduate rankings are available,
but publishers, categories, editions and coverage are not interchangeable.

## Proposed solution

Give the profile two independent sliders, each defaulting to 0.5:

- `academic_weight`: academics vs tennis strength within school strength.
- `athletic_fit_weight`: athletic fit vs school strength in the final recommendation.

Calculate all arithmetic in Python:

`school strength = academic weight × academic strength + (1 − academic weight) × tennis strength`

`recommendation = fit weight × athletic fit + (1 − fit weight) × school strength`

The default final weights are 50% athletic fit, 25% academics, and 25% tennis.
Preserve existing tennis normalization, athletic priority, senior adjustment,
required-discipline thresholds and development conditions. Academic or tennis
strength cannot rescue a failed must-play requirement.

Use national United States undergraduate overall institution, best colleges and
college academics records, excluding subject, graduate, state and world lists.
Normalize separately within each publisher/category/edition series using
`100 × (largest observed rank − rank) / (largest observed rank − 1)`.
Require at least two institutions in a series; an all-rank-one series scores 100.
A bounded rank band contributes its conservative upper endpoint, while the original
band remains in evidence. Ignore unknown/unparseable ranks. Deduplicate each
institution/series conservatively, average series within publisher, then give
publishers equal weight. Retain campus identity and source records. A shared team
uses its strongest academically scored eligible member, without merging campuses.

Missing scores remain unavailable. An input with zero effective weight is not
required. Broad ranked discovery excludes unscorable programs and reports a
ranking-unavailable count; named research remains available. Do not silently
reweight missing components. Apply ranking before pagination and use current
profile scores for shortlist order, including after weight changes.

Show only the overall recommendation score in initial chat recommendations,
school cards and shortlist. Retain material eligibility/development warnings.
An explicit Assess fit action reveals singles, doubles and equal combined scores,
benchmarks, senior assumptions and limitations. Priority-sensitive athletic fit
continues to feed recommendations. Save both weights through the profile form or
an explicit chat request; choosing weights is never an interview requirement.

## Why this decision

The user chose overall undergraduate rankings and requested control of both
school preference and athletic-fit influence. Two ordinary weights keep the
calculation understandable and tunable without another model or agent. Cohort
normalization avoids treating unlike raw ranks as one national list; publisher
averaging limits the influence of duplicated lists. Separate assessment details
make the initial ranking easier to read while retaining explainable arithmetic.

## Consequences

This supersedes ADR 0034's recommendation formula and initial score presentation,
while retaining its tennis-strength definition and ADR 0033's eligibility rules.
Academic strength is a derived index relative to available observations, not a
published rank or percentile. Coverage and editions vary, and the index may change
when the underlying data changes. Unranked schools may be omitted from weighted
ranked discovery; this does not imply low academic quality. Source ranks remain
available for interpretation. The overall score is a preference heuristic, not
admission, selection or participation probability. No external research or new
model dependency is introduced.
