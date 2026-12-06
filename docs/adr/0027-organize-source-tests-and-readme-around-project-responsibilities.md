---
status: accepted
---

# Organize source, tests, and README around project responsibilities

## Problem

Roger needs a predictable repository layout that keeps related behavior together,
supports focused tests, and remains small enough to navigate and maintain. The
founder wants a concise usage-oriented README rather than growing project notes
inside it.

## Proposed solution

Keep all primary application source under the root `src/` directory, with
modules for actual application responsibilities. Each directory created inside
`src/`, including nested directories, has an `__init__.py` describing its role.
Use module-level interfaces to expose the small set of operations callers need;
keep implementation details with the module that owns them.

Use `src/config/` for configuration. Keep FastAPI application setup, routes,
and HTTP request/response handling in `src/api/`. Keep HTML, CSS, and JavaScript
in `src/frontend/`, separate from the API code. Do not use `configuration/` or
`web/` as the source-module names. Use `src/recruiting_data/` for workbook
loading, typed records, lookups, and comparisons, following the latest layout
and replacing the rejected `catalog/` name.

Use a singular root `test/` directory containing `unit/`, `integration/`, and
`e2e/`. Unit tests verify the functional behavior of individual implementations
through their public interfaces. Their directory layout mirrors `src/`, and
files use `test_<source_file_name>.py`; for example,
`src/memory/store.py` maps to
`test/unit/memory/test_store.py` when that behavior needs a unit test.
Integration tests exercise workflows from start to finish. End-to-end tests
exercise the complete application. Keep the suite minimal: create tests for
necessary behavior and risks, not automatically for every file or directory.

Limit README content to a title, a short description of its users and purpose,
a list of tools with one-line descriptions, and usage instructions including
three example queries for the chatbot. Keep architectural discussion, ADRs,
glossary content, and the implementation plan in their own established locations.
Keep the business proposal and implementation plan together in `docs/planning/`,
with ADRs remaining in `docs/adr/` and the workbook under root `data/`.
Use Cloud Run source builds instead of maintaining a repository Dockerfile.

## Why this decision

This records the founder's explicit repository and documentation preferences.
Grouping behavior by responsibility makes changes local, while selective tests
verify useful behavior without a redundant test for every wrapper or constant.
The README remains focused on understanding and trying the application.

## Consequences

The implementation plan specifies the intended source-module inventory; do not
create empty modules merely to fill a template. Module initializers
need meaningful descriptions and should not start model calls or load the
workbook merely because a package was imported. Existing source rules for
typing, docstrings, constants, imports, and TDD still apply.

The supplied assignment additionally requests exact grader steps, expected
outcomes, and a concept-to-file mapping in the README. Reconcile those within
the founder's four content categories where agreed rather than silently adding
extra README sections or assuming a separate document satisfies the assignment.
