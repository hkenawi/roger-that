---
status: superseded by ADR-0026
---

# Use SerpApi for web search

## Problem

Roger needs a straightforward way to discover arbitrary school sources before
reading the relevant pages. The initial audience is small, so a large search
allowance is not the deciding factor.

## Proposed solution

Use SerpApi's Google Search API behind the typed web-search tool, starting with
its free plan. Normalize organic results into candidate titles, URLs, and
snippets; let the primary agent choose queries and sources, and use the separate
source-reading tool to inspect the underlying publications.

## Why this decision

Structured Google results provide the candidate-discovery information Roger
needs without adopting a provider's generated-answer or deep-research product.
The founder selected this approach after considering Tavily and other search
options; the choice does not claim demonstrated superiority in recommendation
quality.

## Consequences

The application needs a SerpApi key and must operate within the account's search
and throughput limits. A recruiting request can consume several searches, so
search allowance is not equivalent to the number of complete conversations.
Exact query settings, result limits, quota-exhaustion handling, and transient
error behavior remain open. SerpApi results locate candidate evidence and do
not establish that a school fact is true or applies to the recruit's situation.
