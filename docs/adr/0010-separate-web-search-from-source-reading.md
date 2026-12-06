---
status: superseded by ADR-0026
---

# Separate web search from source reading

## Problem

Roger must investigate different school questions and inspect the evidence
behind search results. A single school-research tool would hide query selection,
source selection, and follow-up investigation inside a larger workflow.

## Proposed solution

Expose separate typed tools for searching the web and reading a selected source.
Search returns candidate titles, URLs, and short descriptions; reading returns
readable source content and metadata. The primary agent chooses its queries,
which sources to inspect, and whether further research is necessary. Retain
supported findings as the typed evidence records described in ADR-0004.
Initially support HTML pages, with PDF handling deferred under ADR-0013.
Use SerpApi's Google Search API for candidate discovery, following ADR-0016.

## Why this decision

The split follows the course's search-and-page-reading example, supports the
primary agent's autonomy, and makes source investigation visible without adding
a separate research agent. Both tools can use ordinary shared Python functions
internally rather than duplicating fetching or extraction code.

## Consequences

Research may require more tool calls than one composite operation. Search
descriptions are candidate evidence rather than verified source content. Exact
HTML extraction, query and output limits, source preferences,
error results, and evidence-recording interfaces remain to be designed.
