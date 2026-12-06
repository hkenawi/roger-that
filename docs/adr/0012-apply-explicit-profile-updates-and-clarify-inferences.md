---
status: accepted
---

# Apply explicit profile updates and clarify inferences

## Problem

Repeated confirmation of clear statements would slow the interview, while
silently treating ambiguous statements or inferred preferences as confirmed
choices could change recommendations against the recruit's wishes.

## Proposed solution

Apply clear, explicit player statements to the profile immediately after
validation and show the resulting change. Support the same information through
direct profile editing. Ask for clarification before saving an ambiguous
interpretation or inferred preference as a confirmed choice.

After a profile update, ask whether the recruit wants an updated analysis rather
than automatically rerunning earlier comparisons. Preserve earlier assessments
with the profile context used to produce them, and do not silently present an
old assessment as a new analysis of the changed profile. A clear request that
already asks for revised analysis supplies that direction without a redundant
confirmation.

Treat hypothetical requests such as a comparison under a different budget as
temporary comparisons. Apply an override for that comparison without changing
the confirmed profile unless the recruit explicitly adopts it.

## Why this decision

The recruit remains in control without confirming information they just stated
unambiguously. Visible profile updates make it possible to recognize and correct
the information Roger is using. Asking about re-analysis gives the recruit
control over whether a change is used to explore different schools, while
temporary comparisons avoid unintentionally replacing saved preferences.

## Consequences

The application needs a shared validated profile-update path for conversation
and direct edits, plus a way to retain the context of saved assessments and
temporary comparisons. Exact update fields, validation messages, UI prompts,
correction behavior, and updates to existing introduction drafts remain open.
Live-delivery approval rules are deferred under ADR-0020. The implementation
must not automatically re-run all old assessments on every edit.
