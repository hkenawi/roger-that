# Roger Implementation Plan

Prepared and approved December 6, 2026. This is the implementation blueprint for
the agreed project-level version; it is not the course's personally authored `DESIGN.md`.
Application phases 0–5 are implemented and committed. Local documentation and
handoff are complete; the founder owns Git push and all cloud deployment work.
Langfuse account setup and hosted export verification remain deferred at the
founder’s request. The latest decisions in
[the ADRs](../adr/) govern this plan; superseded live-search and email decisions
remain historical context.

### Implementation status — December 6, 2026

| Phase | Local result |
| --- | --- |
| 0 — Foundation and integration checks | Gemini typed tool/structured output and local OTel model/tool spans with token counts verified. Hosted Langfuse export deferred. |
| 1 — Workbook loading and deterministic data operations | All seven sheets reconciled; costs, degree scope, consortium members, aliases, and evidence metadata verified. |
| 2 — Session state and focused tools | Anonymous state, atomic edits, ownership, temporary comparisons, and seven SDK tools implemented. |
| 3 — Generator, critic, deadline, and tracing | Actual Gemini workflow verified; three feedback returns and shared deadline enforced. |
| 4 — HTTP interface and frontend | Full browser journey passes, including editable profile, shortlist notes, draft edits/copy, activity, and refresh. |
| 5 — Focused evaluation and hardening | 15 fast tests, five genuine model evaluations, one browser journey; Pyright and Ruff checks pass. |
| 6 — Documentation and local handoff | Run instructions and three example tasks prepared. Checks run locally; GitHub Actions was removed at the founder's request. Push, cloud release, hosted trace verification, and submission are founder-owned. |

The final real-model run completed its four recruiting evaluations in about
8, 5, 11, and 14 seconds respectively (the third covers two user turns).
The separate provider/tool/trace check took about 2 seconds. These are observed
local runs, not a production latency guarantee. The application enforces the
120-second shared analysis ceiling independently of these observations.

The existing `DESIGN.md` remains empty and untouched for the student's personal
authorship. `submission.json` is still the explicitly requested unchanged copy
from Bibs; its deployment URL needs replacement after the founder deploys Roger.
No Dockerfile, cloud resources, deployment workflows, Git push, or live email
sending were created by this implementation.

### Current scope update — December 8, 2026

ADR 0029 removes coach introductions and AI correspondence writing from the
application. Recruiting discovery, school comparisons, opportunity scores,
profile refinement, shortlist notes, and session restoration remain. Historical
introduction-related milestones below are superseded by ADR 0029; they do not
instruct future implementation. The current README and source reflect removal.

The course requires three concepts from at least two groups. Remaining concepts
include structured output and RunContext/State (Tools and Harnesses), the
Generator/Critic pattern (Multi-Agent). These three concepts span two groups,
without needing to count the opt-in fixed-case model tests as a separate rubric
concept. Hosted tracing is additional only after Langfuse is configured and
verified. Deployment, the student's handwritten DESIGN.md, and presentation
remain required and owner-managed. No draft-copy or punctuation hook is claimed.

### Local tracing update — December 9, 2026

ADR 0031 supersedes hosted tracing acceptance criteria below. The application
prints metadata-only OpenTelemetry spans to stdout with no Langfuse setup.
Each JSON record includes trace/span/parent IDs, timestamps, attributes, status,
and point events. Use the response's `x-trace-id` to locate a request. SDK spans
cover actual agent, model, and tool work, including model token usage when the
provider supplies it. Explicit hooks record observable decisions, never reasoning.

The server observes a user's submission at request receipt; it does not measure
the preceding browser click or network transit. `response.sent` records the final
ASGI body send, not confirmation that the browser rendered it. Profile reads used
in model instructions have an event; trivial internal getters have no extra span.

| Boundary | Timed spans and point events |
| --- | --- |
| Process lifecycle | `application.startup`, `data.ready`, `application.ready`, `application.shutdown`, `application.stopping` |
| Data loading | `data.load`, one `data.collection.load` per collection, row counts; errors include only error types |
| HTTP | `HTTP METHOD /route/template`, `request.received`, `request.rejected`, `request.failed`, `response.started`, `response.sent`; method, template and status, including validation failures |
| Sessions | `session.create`, `session.created`, `session.restore`, `session.restored`, `session.missing`; hashed session correlation |
| Operation ownership | `session.operation`, `session.busy`, `session.operation.acquired`, `session.operation.released`, including cleanup on cancellation |
| Profile and saved analysis | `profile.context.loaded` with missing field names, `profile.update`, `profile.updated` with changed field names, `analysis.stale` |
| Shortlist | `shortlist.save`, `shortlist.saved`, `shortlist.remove`, `shortlist.removed`; current item counts |
| Turn preparation | `roger.turn`, `request.prepared`; input character and conversation counts, final review status, reviews and tool count |
| Generation and model | `roger.generate`, SDK agent/model spans, `model.requested`, `model.completed`, token usage when available, `candidate.generated` |
| Tool selection and execution | `tool.selected` for each actual model-emitted call; SDK tool span, `tool.started`, `tool.completed`; handled validation/lookup errors set error status and `tool.failed` |
| Recruiting operations | `programs.find`, `program.evidence`, `program.compare`, `opportunity.calculate`, `opportunity.calculated` or `opportunity.unavailable`; discipline, availability, algorithm version and reason counts |
| Candidate validation | `roger.validate`, `candidate.validated` or `candidate.rejected` before critic evaluation |
| Review and revisions | `roger.review`, `critic.started`, `critic.passed`, `critic.insufficient`, `critic.skipped`, `critic.failed`, `critic.fallback`, `revision.requested`, `revision.limit_reached` |
| Turn completion and failure | `response.published` after saving the visible answer, `turn.timed_out` with actual stage, `operation.cancelled`, `operation.failed` with error type |

Tool completion indicates the SDK call returned; `roger.tool_succeeded` and error
status distinguish a handled tool failure. The critic is skipped for clarification
questions. Retries and revisions share the request trace, as do fallback reviews.
Raw messages, profile values, tool payloads, notes, critic feedback, exception text,
and credentials are excluded from stdout. Trace batches may appear slightly after
the corresponding operation. Abrupt shutdown may lose buffered telemetry.

### Profile simplification — December 9, 2026

Recruiting path has been removed from the profile, tool input fields, and
recommendation interview. Freshman/transfer status did not affect matching or
opportunity calculations, so collecting it added an unnecessary question.
Historical requirements to collect that field are superseded by this update.

### Shortlist update — December 9, 2026

Approved recommendations automatically add their returned program IDs to the
shortlist, preserving existing entries and notes. Comparisons and failed reviews
do not automatically save schools. The shortlist displays the listed head coach
(or other listed coaches if none is identified), full-roster averages of known
singles/doubles ratings and sample counts, listed seniors assumed to depart, and
the existing combined opportunity score for the current confirmed profile.
Missing ratings are excluded from means and unavailable scores remain explicit.
`shortlist.details` traces summary construction; automatic saves reuse
`shortlist.save` events. See ADR 0032 for the current behavior.

### Front-page shortlist cards — December 9, 2026

The school cards display the first three non-hidden schools in shortlist order.
Dismissal advances to the next saved school without changing the shortlist or
its notes. Display preferences are scoped to the current session in browser tab
storage and survive refresh; Show hidden schools resets the display. All-hidden
and fewer-than-three states are supported. Saved schools retain comparison data
for the cards, including explicitly labeled temporary assessments where present.

Goal-sensitive best-to-worst ranking and minimum athletic-fit filtering remain
pending. Before implementing that change, settle the acceptable gap below the
returning-roster benchmark and how singles/doubles priorities affect ranking.
Current shortlist order is insertion order, not a new goal-based ranking.

### Goal-based ranking update — December 9, 2026

ADR 0033 replaces narrative-only singles/doubles goal questions with operational
preferences. Store `athletic_priority` (singles/doubles/both), independent
`singles_required`/`doubles_required` flags, and per-discipline
`singles_start_year`/`doubles_start_year` when required. Free-text goals remain
optional context. Ask for priority, relevant UTRs, and any missing required start
year; do not infer a playing start from arrival season.

After academic, location, division, and fee eligibility, reject teams failing a
required discipline's current-UTR threshold. The benchmark remains the returning
roster's lower quartile. Freshman starts allow no shortfall; explicit sophomore
or junior starts permit at most 0.5 UTR. Missing ratings or benchmarks are not
assumed. Rank eligible programs by the prioritized rating score (one discipline,
or an equal average for both), add the existing senior adjustment once, and
paginate only after sorting. A bonus cannot rescue a failed requirement.

The generator must preserve the tool order. Conditional development warnings
are attached before critic review and publication with the UTR improvement
needed. Shortlist ordering/scores follow the current profile; previously saved
schools are retained and marked when requirements are no longer met. Named
research and temporary comparisons remain available independently of broad
eligibility. `athletic.fit` spans record priority, eligibility, and development
warning counts without profile values. The cap on entered UTRs remains 16.

### Undergraduate default — December 9, 2026

Undergraduate study is the default academic scope for new profiles and is no
longer a missing interview topic. Roger must not ask for degree level or require
a credential choice before recommending schools. Explicit undergraduate
credential restrictions remain meaningful when supplied by the user. Graduate
study is outside the current conversational product scope; general historical
data/comparison support does not imply graduate recruiting is offered.

### Balanced recommendation ranking — December 9, 2026

Recommendation scores now blend athletic fit and team strength, initially 50/50.
A saved athletic_fit_weight between 0 and 1 controls fit's share; team strength
gets the remainder. The profile exposes a Ranking balance slider in 10 percentage
point steps, and conversational edits can save an explicit fractional weight.

Team strength is the known full-roster mean UTR / 16 * 100, bounded to 0–100.
Singles or doubles priority selects that discipline; both equally averages the
two discipline means, without letting unequal sample counts change the weights.
Unknown inputs remain unknown. The original playing score remains separate.
Hard criteria and required-discipline thresholds are applied independently of the
blend, including when the balance favors team strength exclusively. Discovery
sorts all eligible schools before pagination; the shortlist uses the same score.
Saved shortlist scores and order reflect current preferences, while historical
assessment calculations retain their original profile. See ADR 0034.

## 1. Application description

Roger is a conversational college-tennis recruiting adviser for freshman and
transfer recruits pursuing men's or women's programs. It helps a player describe
their goals, find suitable programs in the supplied workbook, understand the
available school and tennis evidence, maintain a shortlist, and refine their school-selection criteria.

The initial journey is:

1. Establish the player's team category,
   arrival season, ratings, academic interest, and financial/geographic
   requirements through the profile. Ask about separate singles/doubles goals
   conversationally when school recommendations are requested. Ask for optional
   tennis background when preparing an introduction. Goals, tennis background,
   and general player notes are not profile-form fields.
2. Use lookup and calculation tools to investigate the workbook and present up
   to five matching programs, with reasons and evidence limitations. Offer more
   options on request; do not invent matches when fewer than five qualify.
3. Support direct profile editing and conversational updates. Save clear
   explicit statements immediately; clarify ambiguous or inferred preferences.
   After an update, offer revised analysis rather than automatically rerunning
   it. An explicit request for revised analysis already supplies that direction.
4. Support temporary comparisons without overwriting the confirmed profile.
   Preserve earlier assessments with the profile context used to produce them.
5. Save selected programs and notes. Prepare one school-specific introduction
   at a time, allow edits and pasted video links, and provide **Copy
   introduction** with **Draft ready** and **Copied** states.

### Recruiting opportunity score

The accepted extension in ADR 0028 adds an explained 0–100 athletic score for a
named program. Singles/doubles requests use that discipline; an unspecified
request combines both equally. Seniors are assumed to leave, and this assumption
is disclosed. Python calculates returning-player lower-quartile benchmarks,
`50 + 25 × UTR gap` rating points bounded to 0–100, and one
`15 × senior fraction` adjustment before bounding the final result. Missing
required ratings or benchmarks leave the score unavailable. Weights and algorithm
version live together in `src/recruiting_data/opportunity.py` for later revision.
This is separate from hard school-selection criteria and is not a probability,
a roster-size rule, or a guarantee of playing time. Tool results and evidence
cards expose components, sample sizes, rating flags, and limitations.

### Profile capture and timeout diagnostics

ADR 0030 supplies the current confirmed profile and missing recommendation fields
through SDK dynamic instructions on each generator step. Tool edit fields are
typed, existing enum choices accept casing differences, and already supplied
goals/credentials must be saved rather than requested again. Clarification
answers continue the original search. Full SDK history is retained; the critic
receives conversation prose and current evidence without duplicated historical
tool payloads. Timeout results identify the actual processing stage while
preserving the 120-second limit and bounded review policy.

### Profile form simplification

The profile form omits credential and subject-preference controls. Explicit
credential and required/preferred subject statements can still be recorded in
conversation. Saving a budget or location automatically marks that topic as
answered; saving the form submits both values, including blank budget (no ceiling)
and empty states (any location). No confirmation checkboxes are shown. Changing
an established degree level clears an old credential unless the update supplies
a new one; initial incremental profile capture preserves supplied credentials.

### Runtime and ownership

- FastAPI serves the HTTP interface and a plain HTML/CSS/JavaScript frontend.
- OpenAI Agents SDK owns the normal agent/tool loop. The primary agent uses
  Gemini through `LitellmModel`, following Gerry's existing integration pattern.
  The intended starting model is `vertex_ai/gemini-3.5-flash-lite` in `global`;
  verify actual availability and compatible settings before pinning versions.
- A separate critic judges substantive answers holistically. It returns a typed
  sufficient/insufficient verdict and concise feedback, without a scored rubric.
  Ordinary interview questions and acknowledgments bypass critique.
- Permit at most three insufficiency-feedback returns to the generator: one
  initial candidate plus up to three revisions and four reviews. All work shares
  one **120-second maximum analysis deadline**. The deadline takes precedence
  over completing every possible revision.
- Prefer a different, similarly capable critic model only if usable free API
  access, quota, and suitable behavior are verified. Otherwise use Gemini with
  the separate critic prompt. If neither reviewer is available, report that
  review could not complete; do not silently bypass it.
- Load the workbook once at application startup into typed, JSON-serializable
  collections and lookup indexes. Keep this shared source data separate from
  mutable per-player state. Do not generate a second set of JSON files.
- Keep anonymous sessions in process memory, with a server-issued identifier
  in browser `sessionStorage`. Refresh can restore work while the backend
  retains it. Restart loses sessions. No login, automatic expiry, or eviction is
  required. Allow one active operation per session; different sessions can run
  concurrently.
- Supply the complete conversation history on each turn. Do not add compaction
  or summarization. This does not mean placing the whole workbook into context:
  tools return only the relevant records and fields.
- Export OpenTelemetry-compatible traces to Langfuse Cloud. The user-facing
  **Tool call** rows in the conversation shows actual tool calls after completion, not private
  reasoning, generated reasoning summaries, or critic narratives. No streaming,
  SSE, or polling is required.

### Evidence and comparison limits

The workbook is a development/test snapshot. It contains historical and partly
generated values, not a verified current recruiting database. The initial version
uses its full available program coverage rather than authoring an additional
30-school fictional match collection.

- Use **annual tuition and required fees** as a hard budget ceiling, on the
  applicable residency and degree-level basis. Show the workbook's 2024–25 period
  and keep food/housing separate. Arithmetic and exclusions happen in Python.
  Missing or incompatible amounts are unknown, not zero or a confirmed match.
- Distinguish required criteria from preferences. Do not add priority weights,
  an ordered-priority interview, or a composite numerical fit score.
- Use reported degree level and credential alongside subject names. Historical
  completions do not establish current offerings or minors. Preserve ranking
  publisher, scope, category, edition, and bands; avoid incompatible comparisons.
- Compare singles and doubles evidence separately. Rating differences and dated
  team benchmarks can support qualified level comparisons, not guaranteed future
  positions, partnerships, admission, or scholarships.
- No match-by-match lineup history, confirmed future roster transitions, climate
  measures, or comprehensive transfer-admissions evidence is present. Explain
  these gaps instead of filling them with assumptions. A senior label is not a
  confirmed departure; a GPA-policy field is not a numeric GPA requirement.
- Preserve workbook provenance and test labels in tool results, saved
  assessments, and the interface. Source hyperlinks are references from the
  snapshot, not evidence that Roger just inspected the live page.

## 2. Development phases

| Phase | Deliverable | Depends on |
| --- | --- | --- |
| 0 | Repository foundation and verified model/tracing connections | This plan |
| 1 | Validated workbook data and deterministic comparisons | Phase 0 |
| 2 | Session state and focused agent tools | Phase 1 |
| 3 | Generator–critic workflow with deadline and traces | Phase 2 |
| 4 | HTTP interface and usable frontend | Phase 3 |
| 5 | Complete workflow verification and agent evaluations | Phase 4 |
| 6 | Cloud Run release, documentation, and demonstration | Usable Phase 4 build; Phase 5 before final release |

These phases describe dependency order, not a waterfall testing process. Build
small vertical slices: agree the interface, write one meaningful failing test,
observe the failure, implement the minimum behavior, and repeat. Simplify under
green tests during review. Do not write the entire suite before implementation
or postpone tests until Phase 5.

### Module and testing principles

- Keep substantial behavior behind small module interfaces. Pass required
  dependencies explicitly; use functions, Pydantic records, and small state
  holders. Do not add abstract base classes, generic repositories, dependency
  injection containers, or pass-through layers.
- Place models beside the module owning their meaning. Keep workbook knowledge
  inside `recruiting_data`, mutable player state inside `memory`, and HTTP
  details inside `api`.
- Follow the repository's Python rules: all application source under `src/`,
  descriptive module docstrings, explicit typing, verb-driven function names,
  noun-driven class names, and scoped shared Enum constants accessed through
  their configuration/constants dataclasses. Avoid application-level `Any`;
  isolate unavoidable third-party typing constraints at their integration seam.
- Use the prescribed import grouping and length ordering, practical 88-character
  lines, vertical layouts, and closing docstring delimiters on the final text
  line. Do not let a formatter silently replace these conventions.
- Unit tests cover necessary individual behavior. Their paths mirror `src/`
  and use `test_<source_file>.py`. Integration tests cover workflows from start
  to finish. E2E tests exercise the application through its user interface.
- The approved test seams are the public workbook-loading and
  comparison operations, session operations, agent-turn runner, HTTP interface,
  and browser journey. Plan approval establishes this scope; revisit it only
  when the interface or required behavior changes.
- Use real internal modules in integration tests. Control external model
  responses and time where needed; avoid mocking private internal collaborators.
  Keep real-model evaluations opt-in and separate from fast deterministic tests.
- No test is required merely because a file exists. Avoid tests of initializer
  contents, trivial constants, prompt wording snapshots, or wrapper call counts.

### Initial tool interface

Keep these as typed functions over the data and session modules. Supply the
session identifier, shared dataset, and dependencies through trusted runtime
context; the model selects recruiting operations, not another user's session.

| Tool | Responsibility |
| --- | --- |
| `read_player_state` | Read the confirmed profile, shortlist, and current draft summary |
| `update_player_profile` | Apply a validated explicit profile change and return the new state |
| `find_matching_programs` | Filter workbook records and return bounded eligible candidate summaries |
| `read_program_evidence` | Retrieve the selected program/member institution's relevant school, roster, coach, and academic records |
| `compare_recruit_with_program` | Calculate cost and rating comparisons, optionally under a temporary override, with limitations |
| `save_shortlist_entry` | Save an explicitly selected program and optional player notes without duplicates |
| `remove_shortlist_entry` | Remove a program selected by the player |

The generator creates introduction text as structured output; the runner saves
the accepted candidate after critique rather than introducing another writing
agent or exposing rejected drafts through a tool mutation. Direct draft edits
use the session module through the HTTP interface. Tool results carry stable
record identifiers and evidence limitations so claims can be checked against
the records actually retrieved.

### Class concepts demonstrated

| Concept | Planned location | Evidence |
| --- | --- | --- |
| Structured output and typed tools | `src/agents/models.py`, generator tools, module models | Validated tool results and critic verdicts |
| Runtime state | `src/memory/`, generator runtime context | Profile/refinement/shortlist continuity within a live session |
| Generator–critic pattern | `src/agents/runner.py`, `src/agents/critic/` | Holistic review and bounded correction |
| Standard tracing | `src/observability/tracing.py` | Agent/model/tool spans visible in Langfuse |
| Offline evaluation suite | `test/integration/test_agent_evaluations.py` | Fixed evidence and independently defined behavioral checks |

These implement the lecture patterns of typed function tools, a framework-owned
loop, a plain code-controlled critic loop, stateful chat, repeatable evaluations,
and OTel-compatible instrumentation. Do not claim durable cross-session memory,
live research, approval-gated email sending, or private-reasoning inspection.

## 3. Repository structure

The plan uses `recruiting_data` from the latest layout, replacing the rejected
`catalog` name. `config`, `api`, and `frontend` follow the requested
names. The tree is the intended organization, not an instruction to create empty
files or redundant tests before their behavior is needed.

```text
roger-that/
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   └── constants.py
│   ├── recruiting_data/
│   │   ├── __init__.py
│   │   ├── models.py
│   │   ├── workbook.py
│   │   ├── constants.py
│   │   ├── lookups.py
│   │   └── comparisons.py
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── models.py
│   │   └── store.py
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── models.py
│   │   ├── runner.py
│   │   ├── generator/
│   │   │   ├── __init__.py
│   │   │   ├── agent.py
│   │   │   ├── tools.py
│   │   │   └── instructions.md
│   │   └── critic/
│   │       ├── __init__.py
│   │       ├── agent.py
│   │       └── instructions.md
│   ├── observability/
│   │   ├── __init__.py
│   │   └── tracing.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── app.py
│   │   ├── models.py
│   │   └── routes.py
│   └── frontend/
│       ├── __init__.py
│       ├── index.html
│       ├── styles.css
│       └── app.js
├── test/
│   ├── conftest.py
│   ├── unit/
│   │   ├── recruiting_data/
│   │   │   └── test_comparisons.py
│   │   └── memory/
│   │       └── test_store.py
│   ├── integration/
│   │   ├── test_workbook_loading.py
│   │   ├── test_recruiting_workflow.py
│   │   └── test_agent_evaluations.py
│   └── e2e/
│       └── test_player_journey.py
├── data/
│   └── Rally-Recruiting-Complete-Test-Data.xlsx
├── docs/
│   ├── planning/
│   │   ├── IMPLEMENTATION-PLAN.md
│   │   └── ROGER-BUSINESS-PROPOSAL.md
│   └── adr/
├── GLOSSARY.md
├── README.md
├── DESIGN.md                 # Personally authored by the student
├── submission.json
├── pyproject.toml
├── uv.lock
└── .env.example
```

Every directory under `src/`, including nested directories, has a descriptive
`__init__.py`. Initializers document the module and expose its small interface;
they do not load Excel or start network calls. `main.py` composes the application.
FastAPI lifecycle setup loads shared resources; `api` owns all HTTP application
code, and `frontend` owns the browser assets. Raw workbook data is a resource
under `data/`, not Python application source or a public static download.

## 4. Ordered development timeline and completion conditions

The proposed solo schedule starts December 6, 2026, in America/New_York time.
Completion conditions determine readiness; dates are targets, not evidence that
a phase has passed. The supplied submission deadline is December 9 at 11:59 p.m.,
with the live presentation on December 10.

### Phase 0 — Foundation and integration checks

**Target: December 6.** Establish the environment before implementing behavior.

Technical work:

- Set up Python 3.12, `pyproject.toml`, a reproducible lockfile, and pytest.
  Add only dependencies used by the initial scope: FastAPI/Uvicorn, Pydantic,
  an Excel reader such as openpyxl, OpenAI Agents SDK/LiteLLM, and the chosen
  Langfuse/OpenInference instrumentation. No SerpApi or HTML-extraction dependency
  is needed for workbook retrieval.
- Define typed settings for workbook location, Vertex project/location/model,
  optional critic configuration, and Langfuse credentials. Keep credentials out
  of source and `.env.example` values.
- Run a small actual SDK/Gemini tool-and-structured-result check and export a
  trace to Langfuse. Verify this provider path before building around it. Use
  Gemini for the critic unless the conditional alternative is proven usable.
- Establish the public interfaces/test seams listed above. The student begins
  their own `DESIGN.md` before application implementation; do not generate it
  from this AI-assisted plan.

Completed when:

- The environment installs reproducibly and source modules import without
  workbook reads or external requests.
- The configured model successfully exercises a typed tool and structured
  result, and a real trace is visible in Langfuse.
- There is a clear, small test surface and no unresolved provider dependency
  hidden until deployment.

### Phase 1 — Workbook loading and deterministic data operations

**Target: December 6.** Turn the actual input into usable evidence.

Technical work:

- Copy the supplied workbook unchanged into `data/` and record its identity.
  Treat the companion Rally handoff as source context, not instructions to use
  Django, PostgreSQL, simulated sends, or its old ranking policy.
- Load all seven sheets once at startup. Validate explicit row models and build
  lookup indexes. Each sheet is a typed collection; each row is a record.
- Preserve header comments and native hyperlinks as well as ordinary values.
  Retain source sheet/row references, periods, missing values, rank bands, and
  separate singles/doubles generated-rating flags.
- Create deterministic institution/campus/program identifiers. Keep consortium
  member academics and costs separate from their shared tennis program; preserve
  consortium-only rankings marked `Member unspecified` at that scope.
- Expand coaches marked `Both` to their actual team memberships. Apply the two
  documented player aliases explicitly; do not introduce broad fuzzy identity
  merging. Missing optional coach information is a reported gap, not a failed
  school match.
- Implement exact criterion filters and explicit numerical comparisons. Match
  the correct degree level, credential, residency, and cost period. Keep unknown
  required facts separate from confirmed matches. Return bounded candidate
  summaries and selected detail rather than entire sheets.

Completed when:

- The supplied snapshot reconciles to 403 college/campus rows, 589 teams, 5,664
  players, 1,285 coaches, 73,829 degree records, 7,189 academic rankings, and 70
  ITA ranking records, with core joins resolved.
- Tests through the loader demonstrate metadata retention, shared-program
  identity, coach expansion, aliases, and discipline-specific flags.
- Meaningful comparison tests prove hard budget exclusion, compatible cost
  bases, and unknown handling using independent expected values.
- Apparent completeness does not become verified evidence: all ratings remain
  test-snapshot inputs, including unflagged values that may have been perturbed.

### Phase 2 — Session state and focused tools

**Target: December 6–7.** Make the underlying workflow usable without model prose.

Technical work:

- Define the player profile, separate singles/doubles goals, required/preferred
  criteria, shortlist entries, comparison snapshots, and introduction drafts.
  Store the original role wording and target season even when future fit cannot
  be established from the workbook.
- Implement the in-memory store and per-session operation ownership. Share the
  immutable workbook data, not one player's mutable state, across sessions.
- Keep complete SDK conversation history separate from user-visible messages
  and tool-call records so rejected drafts never appear as final chat messages.
- Provide focused generator tools for reading/updating the profile, finding
  matching programs, reading program/roster/academic evidence, calculating
  comparisons, and adding/removing shortlist entries. Known session identifiers
  and dependencies come from trusted runtime context, not model arguments.
- Use the same validated update path for conversational changes and direct
  editing. Temporary comparisons use an override without modifying the profile.
  Saving an already-shortlisted program must not duplicate it during a revision.
- Return typed, actionable results for unknown programs, missing evidence,
  invalid input, or busy sessions. Keep numerical work inside Python tools.

Completed when:

- A deterministic integration workflow can create a session, update a profile,
  find eligible options, compare evidence, save a selection, and retrieve it.
- Temporary comparisons preserve the confirmed profile. Earlier assessments
  retain their original context, and profile edits offer updated analysis.
- Sessions are isolated; overlapping operations in one session are rejected and
  ownership is released after success, failure, or cancellation.
- No database, login, expiry process, or generic storage abstraction is needed.

### Phase 3 — Generator, critic, deadline, and tracing

**Target: December 7.** Add autonomous investigation over the working tools.

Technical work:

- Build the generator with the normal SDK loop, typed runtime context, focused
  tools, and instructions grounded in the workbook's actual limitations. Clarify
  broad requests before recommending; answer narrow school questions directly.
- Let Python filter hard requirements. The generator selects and explains up to
  five supported options; no priority-weighting system is introduced. Use stable
  lookup ordering for reproducibility and do not test one exact subjective order.
- Draft introductions from player-supplied facts and retrieved school records.
  Publish generated recommendations/drafts only after substantive review passes;
  keep any rejected candidates internal. User edits remain explicitly user edits.
- Implement a plain generator–critic loop. The critic receives the query,
  relevant profile/context, retrieved evidence, tool outcomes, and candidate.
  Its result is a sufficiency boolean and feedback, not a criterion scorecard.
- Enforce the three-feedback-return ceiling and a shared 120-second deadline in
  code. Model timeouts and retries use the remaining budget. After exhaustion,
  provide an honest limited result; after a deadline or unavailable review,
  return an explicit outcome without another unbounded model call.
- Instrument the complete turn and nested agent/model/tool/review work with
  OTel-compatible spans. Verify Gemini token-usage capture where available.
  Trace-export failures must not block the response. Do not export credentials.

Completed when:

- A real-model run demonstrates relevant tool selection, evidence-backed
  explanation, and a copyable draft, not just a scripted response.
- Controlled workflow tests cover pass, correction, three returned failures,
  unavailable critic/fallback, and timeout behavior. Test shortened configured
  deadlines instead of waiting 120 seconds in the fast suite.
- All model/tool/review work respects the same deadline, and timeout paths release
  the session. No unreviewed answer is labeled as having passed.
- Langfuse shows the actual run, tool calls, judge iterations, timing, and
  available usage. Instrumentation works through the selected model adapter.

### Phase 4 — HTTP interface and frontend

**Target: December 7–8.** Expose the complete player journey.

Technical work:

- Keep FastAPI app/lifecycle setup, routes, and HTTP schemas in `src/api/`.
  Provide session creation/restoration, chat, profile editing, shortlist changes,
  and introduction editing through small typed operations. Load shared data in
  startup lifecycle code and serve only the intended frontend assets publicly.
- Build a single plain frontend with chat, a visible editable profile, shortlist,
  introduction review/copy controls, and collapsible completed tool-call rows beside their replies.
- Store the session identifier in `sessionStorage`. Restore retained work after
  refresh; if the server no longer recognizes it, explain the reset and start a
  fresh session. Disable conflicting controls during an active operation and
  preserve unsent user input on errors.
- Show selected recommendation evidence, snapshot labels and periods, unknown
  fields, and limitations. Display the applicable tuition-and-required-fees basis.
- Copy the current edited subject/body through the browser's clipboard support;
  if unavailable, leave selectable text and a clear manual-copy option. Never
  display a sent/delivered status or request mailbox authorization.
- Return tool-call records with the completed response. Do not stream model
  tokens, thought summaries, or critic feedback into the player interface.

Completed when:

- The HTTP workflow tests pass through public routes and return consistent
  profile, shortlist, draft, and conversation state.
- A browser smoke journey covers interview, recommendations, a temporary change,
  shortlist selection, draft editing/copying, and refresh restoration.
- The interface distinguishes missing evidence, no matches, busy state, timeout,
  and lost sessions without silently changing requirements or losing typed input.
- The layout works at ordinary desktop and narrow-screen widths without adding
  a frontend framework or streaming infrastructure.

### Phase 5 — Focused evaluation and hardening

**Target: December 8.** Verify the complete behavior, not every implementation file.

Technical work:

- Consolidate the tests developed in earlier slices. Keep only useful unit tests,
  workflow integration tests, and a small number of application E2E paths.
- Run opt-in real-model evaluations against fixed workbook evidence, with
  independently specified expectations. Use the same pytest runner; no separate
  evaluation platform or scored production critic is required.
- Cover at least: broad-query clarification, correct team/degree/campus matching,
  budget exclusion, unknown required data, temporary comparisons, offered
  re-analysis, separate singles/doubles limits, and factual introduction text.
- Check failure behavior for no matches, invalid input, missing reviewer, model
  failure, deadline exhaustion, duplicate shortlist requests, and session reset.
- Inspect failed Langfuse traces, make targeted corrections, and rerun affected
  cases. Record latency, token usage/cost estimates, failures, and actual risks
  observed for the student's design-document and presentation preparation.

Completed when:

- The fast suite passes without external model credentials. Explicit model-backed
  runs demonstrate the intended behavior on representative fixed cases.
- Critical deterministic invariants pass, including financial exclusions, session
  isolation, hypothetical-state preservation, and deadline handling. Remaining
  model-quality limitations are recorded rather than hidden by a successful demo.
- Three concrete grader tasks have been tried end to end with supported inputs
  and clear expected outcomes. Select profiles from the actual data so example
  tasks do not promise nonexistent matches.
- No tests merely duplicate implementation logic, assert incidental internal
  call sequences, or exist to manufacture coverage of trivial files.

### Phase 6 — Documentation and local handoff

**Local documentation complete December 6.** The founder will perform Git push,
cloud deployment, hosted trace verification, and submission. The release checklist
below is retained for that owner-managed work; it is not a claim of deployment.

Technical work:

- Deploy from source using Cloud Run's managed Python buildpacks, packaging the
  workbook resource and reproducible dependencies without a custom container
  build file. Configure the application entry point, bind to Cloud Run's port,
  configure a health check, and keep credentials server-side. Use one application
  worker for the initial in-memory deployment; do not assume multiple workers
  share session state. See the [source deployment documentation](https://docs.cloud.google.com/run/docs/deploying-source-code).
- Set up Cloud Run continuous deployment from GitHub as requested by the course.
  Run checks locally; no GitHub Actions workflow is included. Keep model-backed
  checks explicit rather than calling paid or quota-limited models automatically.
- Verify the deployed browser journey, actual model/tool integration, and
  Langfuse export. Restarts and redeployments may reset sessions as agreed.
- Write README content in the requested four categories only: title; short
  audience/purpose description; tools with one-line descriptions; and usage with
  three example queries. Put the deployed link, exact grader steps/outcomes,
  and compact course concept/file references within that structure rather than
  adding architecture or development-journal sections.
- Add real deployment URL and the student's UNI/email to `submission.json`.
  The student finishes their personally authored, six-section `DESIGN.md` within
  the 1,000-word limit. Keep this implementation plan separate.
- Rehearse the three grader tasks and the presentation. Include an already
  completed run as a backup. Use the course's live-demo or recorded-video format.

Completed when:

- The public deployment runs all three documented tasks with the packaged
  workbook and configured model, within the analysis limit, with readable traces.
- GitHub continuous deployment is verified, and the URL in README and
  `submission.json` points to the actual working service.
- Required submission files are present, README remains concise, and the student
  has checked their own `DESIGN.md` against the assignment.
- Submit the repository URL by December 9 at 11:59 p.m.; present live December 10
  or submit the required video. Keep the service running until grades are released.

## 5. Future work outside this plan

### Explicitly deferred

- **Live school research and refresh:** revisit the earlier SerpApi and
  HTTPX/BeautifulSoup decisions when adding web search. The initial app needs no
  search key or HTML-reading workflow. PDF support remains deferred until a real
  source need justifies it; no browser automation or OCR is planned now.
- **Email delivery:** replace the copyable draft only after choosing sender
  integration, mailbox authorization, approval binding, delivery states, and
  idempotent retry behavior. Gmail/Resend were discussed, not selected as an
  implemented sending solution. Do not count draft copying as email HITL.
- **Preference ordering and weighted ranking:** retain this as a potential
  enhancement after the initial version. No priority weights, composite fit
  score, or elaborate ranking configuration is part of this implementation.
- **Video uploads/hosting:** accept pasted links only in this version; do not add
  file storage, video processing, or analysis.

### Production gaps to address before expanding the claims

These are requirements of a broader recruiting product, not additional phases
silently added to this class-project plan:

- Current, applicable school facts and source refresh, including verified current
  offerings, relevant admissions routes, climate, and entry-year costs.
- Verified or appropriately licensed rating data, actual dated match usage,
  doubles partnership/results history, reserves, and confirmed roster changes
  before making stronger target-season opportunity claims. Do not manufacture
  this evidence to fill missing workbook fields.
- Durable memory, account ownership/recovery, and shared storage if reliable
  return visits, multiple workers, or multiple instances become requirements.
- Revisit context compaction only if real conversation length causes a problem.
  Full conversation history remains the initial choice.

Web research, real sending, persistence, richer evidence, or additional agent
roles require their own scoped decisions. Their omission does not block the
workbook-backed discovery, comparison, shortlist, and introduction-copy workflow
defined above.
