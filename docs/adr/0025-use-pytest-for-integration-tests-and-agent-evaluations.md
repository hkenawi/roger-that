---
status: accepted
---

# Use pytest for integration tests and agent evaluations

## Problem

Roger needs repeatable checks of recruiting behavior after code or prompt changes.
Individual calculation tests and the runtime sufficiency judge do not establish
that complete interactions preserve constraints, profile state, and evidence
limitations across representative cases.

## Proposed solution

Use pytest for ordinary TDD tests, integration tests, and a small versioned suite
of agent evaluations. Use fixed source evidence and independently specified
expected behavior for tuition exclusion, temporary comparisons, profile updates,
separate singles/doubles evidence, and factual introduction preparation.

Fast integration tests can use controlled model and source responses to exercise
application behavior. Real-model evaluations run explicitly against fixed source
fixtures to exercise the selected agent and judge. Keep live-web checks separate
from both, and verify behavior or structured results rather than exact prose.

## Why this decision

The founder accepted a small repeatable suite, which substantially overlaps with
integration testing and can share its runner and fixtures. Using pytest avoids
another evaluation platform while distinguishing application correctness from
the actual model's behavior on recruiting tasks.

## Consequences

Tests need public interfaces and expected results agreed during design. Follow
red-before-green implementation for application changes and test through the
chosen interfaces rather than private methods. A mocked model cannot establish
real-model quality, and fixed evidence cannot establish live-web availability.
Model-backed runs can vary and consume provider usage; run them explicitly and
retain useful failure traces. Exact test interfaces, fixture cases, markers,
acceptance criteria, and the tennis-specific examples remain to be finalized,
including review of the forthcoming workbook.
