---
status: accepted
---

# Remove coach introduction drafting

## Problem

The founder does not want AI-written coach correspondence. Draft generation,
editing, copying, and punctuation cleanup add scope that does not improve the
preferred recruiting-analysis workflow. The final-project guidelines do not
require an introduction-writing feature.

## Proposed solution

Remove introduction controls, the draft API and storage records, introduction
output types, the punctuation hook, and drafting instructions and evaluations.
Remove introduction-only video and background fields. Keep discovery, school
comparisons, athletic opportunity scores, profile refinement, shortlist notes,
and completed tool-call inspection. Redirect writing requests to supported
recruiting research without generating correspondence.

## Why this decision

The founder explicitly prefers writing their own correspondence. Roger still
satisfies the course's minimum concept requirement through structured output,
RunContext/State, and Generator/Critic, spanning two concept groups. The opt-in
fixed-case model tests are additional evidence; the minimum does not depend on
counting them as a separate offline-evaluation concept. Concentrating on a useful recruiting decision workflow is a
better fit than retaining an unwanted writing feature to increase feature count.

## Consequences

ADRs 0018–0020 no longer describe an active writing or delivery workflow. The
README's third grader task now demonstrates shortlist continuity and explicit
profile refinement. This decision does not establish deployment, Langfuse export,
or completion of the student's handwritten DESIGN.md or presentation. Those
submission requirements remain separate. Correspondence writing and delivery
are outside current scope, with no dormant drafting implementation retained.
