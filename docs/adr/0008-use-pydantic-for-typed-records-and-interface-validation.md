---
status: accepted
---

# Use Pydantic for typed records and interface validation

## Problem

Player profiles, research evidence, HTTP messages, and agent tool results need
explicit types and consistent validation without custom validation frameworks.

## Proposed solution

Use Pydantic models for player profiles, evidence records, HTTP requests, and
structured tool results. Use ordinary Python functions to implement operations;
do not introduce abstract base classes or a generic modeling framework.

## Why this decision

Pydantic supplies validation and schema descriptions in the same compact models
used by the application, matching the course's structured-output patterns and
the founder's existing projects.

## Consequences

Models become the shared descriptions of data exchanged through these
interfaces, and validation failures must be returned in a useful form. Successful
schema validation does not establish factual correctness. Exact fields, domain
constraints, model configuration, and dependency versions remain to be designed.
