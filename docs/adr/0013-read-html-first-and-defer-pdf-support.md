---
status: superseded by ADR-0026
---

# Read HTML first and defer PDF support

## Problem

Relevant school information includes ordinary web pages and sometimes PDF
catalogs or admissions reports. Supporting PDFs before an actual source need is
established adds a dependency and another extraction path to the first version.

## Proposed solution

Initially read ordinary HTML pages through the source-reading tool, downloading
them with HTTPX and parsing them with BeautifulSoup. Extract readable content
while retaining useful headings, links, and table relationships. Defer pypdf
and PDF support until actual research establishes that they are needed. Return
an explicit unsupported or unreadable result for sources outside the supported
scope; do not add browser automation or OCR.

## Why this decision

The founder prefers to add extraction capabilities when evidence of a need
exists, keeping the initial implementation small. BeautifulSoup was chosen over
automatic main-content extractors so the application has explicit control over
the HTML structure used in academic and tuition evidence.

## Consequences

PDF-only, JavaScript-rendered, scanned, access-restricted, or complex sources may
remain unreadable, and the agent must find an accessible HTML source or report
the gap. Actual PDF-source failures can justify revisiting the deferred support.
BeautifulSoup supplies HTML parsing rather than automatic main-content
selection, so the implementation must remove irrelevant navigation and preserve
meaningful structure rather than flatten every page with a blind text dump.
Exact parser choice, extraction rules, table handling, download and context
limits, and detailed error results remain open.
