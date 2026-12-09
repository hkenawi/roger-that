---
status: accepted
---

# Rank schools by athletic priority and required fit

## Problem

Free-text singles/doubles goals previously blocked discovery without affecting
school eligibility, scores, or ordering. Alphabetical results could recommend a
low singles-fit team to a recruit who insists on playing singles. Combining
ratings alone could let strong doubles disguise insufficient singles fit.

## Proposed solution

Keep narrative goals as optional context and store explicit typed preferences:
athletic priority (singles, doubles, both), independent must-play flags, and the
desired freshman/sophomore/junior playing start for each required discipline.
Ask for missing relevant ratings and required start years. The agent maps the
user's stated intent to these fields; Python performs all ranking and filtering.
A preference alone is not a must-play requirement. Arrival season does not imply
when the recruit expects to play.

Reuse the existing returning-roster lower-quartile UTR benchmarks, assuming
listed seniors depart. Required freshman-year play needs current UTR at or above
the corresponding benchmark. Explicit sophomore/junior willingness permits a
maximum 0.5 UTR shortfall. Check required disciplines independently before any
bonus; missing evidence cannot satisfy a requirement. Never project improved UTR.

After other hard school criteria, rank eligible teams using the prioritized
rating score: singles only, doubles only, or a 50/50 average for both. Add the
existing senior adjustment once and cap the ranking score at 100. Sort all
eligible teams before pagination, with alphabetical identity as a stable tie
breaker. Validate recommendation IDs against this order and attach any
quantified development caveats before holistic critic review and publication.

Use the same calculation in discovery, comparisons, and shortlist details.
Shortlists show current-profile ranking scores and order eligible schools first;
earlier saved schools/notes remain available even if requirements change.
Confirmed shortlist cards use the current profile; explicitly temporary cards
keep their labeled hypothetical context. Saved assessment history is preserved.
Named-school research stays available when broad matching would exclude a team.
Explicit singles/doubles comparisons retain their requested scoring scope.

## Why this decision

The recruit approved priority-driven ranking and separate minimum-fit
requirements. They also approved a limited development allowance only when a
later playing start is explicit. Reusing the existing score avoids another
forecasting model or an ungrounded probability. One calculation module keeps
requirements and warnings consistent across callers without abstract classes.

## Consequences

Goals now change results and order, so asking about them has a concrete purpose.
Some queries need a short clarification before discovery. Fewer matches, including
zero, are valid outcomes; hard requirements are never silently relaxed.

The lower-quartile benchmark and 0.5 allowance are project heuristics, not evidence
that a recruit will improve or play. Only current observations are used; future
recruits, lineups, partnerships, and confirmed departures are unknown. Warnings
state the improvement needed and that improvement and playing time are not
guaranteed. Legacy free-text goals do not silently become hard requirements.
Academic/financial/geographic criteria retain their existing hard-filter logic;
no invented academic or location weights are added. Raw profile values stay out
of trace exports. Future algorithm changes can replace the shared fit calculation.
