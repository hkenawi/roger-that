---
status: accepted
---

# Perform arithmetic and exact checks in Python tools

## Problem

An LLM-generated explanation does not reliably establish arithmetic correctness,
exact constraint satisfaction, valid evidence references, or permission to act.

## Proposed solution

Perform arithmetic explicitly through typed Python tools, including tuition and
required fees gap calculations and other numerical comparisons the application
requires. The cost basis follows ADR-0015.
Use Python for exact filters, evidence-reference validation, and action
permissions. Let the primary agent select tools, interpret supported playing
opportunities, and explain trade-offs.

## Why this decision

Mechanical results should be reproducible and testable independently of model
wording. This preserves autonomous investigation while placing exact operations
in ordinary code, consistent with the course's tool-calling approach.

## Consequences

Tools must validate their inputs and expose the values and units underlying
results so the agent can explain them accurately. Missing or incompatible inputs
must not silently become valid numbers. Tool interfaces, numerical conventions,
filter policies, and detailed error results remain open for subsequent grilling.
