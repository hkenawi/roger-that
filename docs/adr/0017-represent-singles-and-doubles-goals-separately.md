---
status: accepted
---

# Represent singles and doubles goals separately

## Problem

A recruit can want immediate doubles competition and a later singles role.
Combining these into one playing goal can hide an unmet objective or apply the
wrong target season to an assessment.

## Proposed solution

Represent singles and doubles as separate goal records, retaining each desired
role in the recruit's own words, its target season, and its expressed importance.
Preserve required-versus-preferred distinctions when the recruit states them,
without introducing numerical weights or an ordered-priority workflow now.

## Why this decision

The separate goals let tools and explanations address each discipline and its
timing independently, including doubles-first and development-oriented cases.
Free-text role descriptions preserve goals beyond a rigid menu of positions.

## Consequences

The profile and assessment results must retain the association between a goal,
discipline, and season. Missing evidence in one discipline must not be silently
filled with another discipline's evidence. Exact model fields, supported scenario
seasons, and assessment logic remain open, including review of the forthcoming
Excel source before choosing the tennis-data format.
