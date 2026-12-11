# Roger

## Table of contents

1. [Application and deployed agent](#application-and-deployed-agent)
2. [Codebase layout](#codebase-layout)
3. [Agent tools](#agent-tools)
4. [Course concepts](#course-concepts)
5. [Grader walkthrough](#grader-walkthrough)

## Application and deployed agent

**Deployed app:** https://roger-that-git-605731216879.europe-west1.run.app/
(deployment URL recorded in [submission.json](submission.json)).

Roger is a college-tennis recruiting agent. Recruits set a profile, discover
programs matching their academic, financial, and athletic requirements, compare
schools, and maintain a shortlist. 

Evidence comes from a fixed recruiting workbook. Facts are historical and some player ratings are generated. 
Costs cover tuition and required fees rather than total cost of
attendance. Athletic opportunity scores are heuristics, not probabilities or
promises of admission, scholarships, or playing time. Roger does not perform live
web research or send email. State survives a refresh in the same browser tab while
the backend session remains alive; it is lost on backend restart.

## Codebase layout

```text
roger-that/
├── submission.json              # Deployment URL and author
├── data/                        # Fixed recruiting workbook
├── src/
│   ├── main.py                  # ASGI entry point
│   ├── api/                     # FastAPI composition, routes, request/response models
│   ├── agents/
│   │   ├── generator/           # Agent, instructions, and recruiting tools
│   │   ├── critic/              # Independent reviewer and review instructions
│   │   ├── models.py            # Structured candidates, verdicts, and turn outcomes
│   │   └── runner.py            # Generation, validation, review, and revision loop
│   ├── recruiting_data/         # Workbook loading, evidence, ranking, and fit math
│   ├── memory/                  # Session profile, history, shortlist, assessments
│   ├── observability/           # OpenTelemetry spans and SDK lifecycle hooks
│   ├── config/                  # Typed settings and shared constants
│   └── frontend/                # HTML, CSS, JavaScript, and bobblehead asset
├── test/                        # Unit, integration, browser, and real-model checks
└── docs/                        # Architecture decisions and planning documents
```

## Agent tools

All seven tools are declared in
[generator/tools.py](src/agents/generator/tools.py). The SDK executes the
model-selected calls with trusted session context. Completed calls appear below
chat responses with arguments, results, duration, and success status.

| Tool | Purpose |
| --- | --- |
| `read_player_state` | Read the confirmed profile, saved shortlist, and whether prior analysis is stale. |
| `update_player_profile` | Validate and save explicit changes such as ratings, budget, major, location, or playing requirements. |
| `find_matching_programs` | Find eligible programs and rank them using academic/tennis preferences and athletic fit; also supports named-school lookups. Returns up to five per page. |
| `read_program_evidence` | Retrieve stored institution, coach, roster, subject, and ranking evidence for a program. |
| `compare_recruit_with_program` | Calculate cost eligibility, separate singles/doubles comparisons, and athletic opportunity; supports temporary what-if inputs without changing the saved profile. |
| `save_shortlist_entry` | Save a program and notes, updating an existing entry without creating a duplicate. |
| `remove_shortlist_entry` | Remove a saved program from the current session's shortlist. |

## Course concepts

### 1. Structured output

Both agents have explicit Pydantic output types. The generator returns
`AgentCandidate` with an answer kind, message, and program IDs. The critic returns
`CriticVerdict` with a sufficiency decision and feedback. These are declared using
`Agent(output_type=...)` and validated by the runner before use.

**Code:** [schemas](src/agents/models.py),
[generator configuration](src/agents/generator/agent.py),
[critic configuration](src/agents/critic/agent.py), and
[runner validation](src/agents/runner.py).

### 2. RunContext/State

`RecruitingContext` carries the dataset, session store, current session ID, and
completed tool evidence. Tools receive it through `RunContextWrapper`, so a request
such as "Compare me with Baylor" can use the recruit's saved ratings and budget.
The server selects the session; model tool arguments do not select another user's
session. The store retains confirmed profile data, conversation history, shortlist
entries, and assessment snapshots. Temporary comparisons use a copy of the profile.
This is in-memory session state, not durable memory across independent sessions.

**Code:** [RecruitingContext and tool wrappers](src/agents/generator/tools.py),
[session store](src/memory/store.py), [state models](src/memory/models.py), and
[temporary comparisons](src/recruiting_data/comparisons.py).

### 3. Hooks

`AgentTraceHooks` subclasses the SDK's `RunHooks`. Its `on_llm_end` hook records
actual model-selected tool names and call IDs. Its `on_tool_start` hook attaches
invocation arguments and call IDs to the active span. The runner supplies these
hooks to both generator and critic runs.

Roger also removes em dashes from generated messages through the
`AgentCandidate.remove_response_em_dashes` Pydantic field validator. This is an
output-validation hook, distinct from the SDK lifecycle hooks above; it runs
before review and storage and preserves the user's original messages.

**Code:** [SDK hooks](src/observability/hooks.py),
[hook registration](src/agents/runner.py), and
[message validator](src/agents/models.py).

### 4. Observability: OpenTelemetry, without Langfuse integration

OpenTelemetry and OpenInference instrument HTTP requests, agent/model/tool
execution, validation, critic reviews, and profile/shortlist mutations. Traces
include timing, token usage where supplied, tool call metadata, and review
outcomes. A shared trace links operations within a turn.

**Limitation: traces are exported as JSON lines to backend stdout. Roger is not
connected to Langfuse or another dedicated observability backend.** This implements
standard tracing but does not fully satisfy a requirement for connection to an
observability tool. The browser's completed tool entries are a separate inspection
feature, not a Langfuse dashboard.

Tracing is enabled by default and can be disabled with
`ROGER_TRACING_ENABLED=false`. With access to backend logs, inspect `roger.turn`,
`roger.generate`, `roger.validate`, and `roger.review` spans. Events such as
`critic.passed`, `critic.insufficient`, and `revision.requested` explain review
outcomes; revisions occur only when needed. Full messages and model reasoning are
not exported.

**Code:** [export and instrumentation](src/observability/tracing.py),
[HTTP tracing](src/observability/http.py), [SDK hooks](src/observability/hooks.py),
and [span/event vocabulary](src/observability/constants.py).

### 5. Generator/Critic pattern

The generator uses tools and proposes a structured answer. Deterministic checks
first validate retrieved IDs, confirmed requirements, recommendation order, and
claims that a profile change was saved. A separate critic then reviews substantive
answers against the user's request, confirmed profile, and tool evidence. If the
critic finds the answer insufficient, feedback returns to the generator for up to
three revisions. Only accepted substantive answers are published. Interview-only
clarifications can skip critic review. Deadline and reviewer failures produce an
explicit failure response rather than an unreviewed recommendation.

**Code:** [review loop](src/agents/runner.py),
[generator](src/agents/generator/agent.py),
[critic](src/agents/critic/agent.py), and
[critic instructions](src/agents/critic/instructions.md).

## Grader walkthrough

Start by setting the profile, then complete the three tasks below in the same
browser tab. Send each quoted prompt using the chat box and wait for the response.
Exact wording varies across model runs; the expected facts and state changes are
the checks. A turn has a configured deadline of at most 120 seconds.

### Start: set the recruit's profile

1. [Open Roger](https://roger-that-git-605731216879.europe-west1.run.app/).
   If reusing an existing session, click **New session** and confirm.
2. Click **Set profile** in the header and enter:

   | Field | Value |
   | --- | --- |
   | Name | <WHATEVER YOU WANT> |
   | Team | Men |
   | Arrival season | Fall 2027 |
   | Singles UTR | 11 |
   | Doubles UTR | 12 |
   | Academics vs tennis strength | Leave at 50% / 50% |
   | Athletic-fit weight | Leave at 50% |
   | Subject / major | Computer Science |
   | Annual tuition + required fees ceiling | 60000 |
   | Residency state | TX |
   | Preferred / required states | TX |
   | Location preference | Required |
   | Required divisions | Leave all unchecked (any division) |

3. Click **Save profile**. The dialog closes and a **Profile saved.** notice
   appears. Playing goals and the precise degree credential will be supplied in
   the first chat prompt because the form does not expose those fields.

### Task 1: discover matching programs

Send:

> Using my saved profile, find up to five matching men's tennis programs. I am a
> freshman recruit seeking an undergraduate bachelor's degree in Computer Science.
> My singles goal is to compete for a roster place; my doubles goal is undecided.
> Rank singles and doubles equally, and neither is a must-play requirement. Keep
> my saved Texas requirement and $60,000 annual tuition-and-required-fees ceiling.

**Expected:** Roger saves the additional profile details and returns eligible
programs in recommendation-score order, with evidence and limitations. Results
should respect the men's team, Texas, bachelor's/Computer Science, and budget
requirements. The fixed evaluation scenario includes eligible options such as
Baylor and Abilene Christian; the exact prose can vary. Recommendations show an
overall recommendation score rather than presenting athletic fit as a probability.

Click **View schools** to inspect results, then **Shortlist**. Eligible matching
programs are automatically saved after an approved recommendation, so the shortlist
can contain more than the five displayed results. Expand a completed **Tool call**
entry to inspect actual arguments and results, including profile updates and
`find_matching_programs`.

### Task 2: compare Baylor with a temporary budget

Close any dialog and send:

> Compare my singles and doubles evidence with Baylor University's men's tennis
> program. What if my annual tuition-and-required-fees ceiling were $50,000? Keep
> this hypothetical and do not update my profile. Explain the budget result and
> compare singles and doubles separately.

**Expected:** The snapshot tuition and required fees are $58,100, exceeding the
hypothetical ceiling by **$8,100**. Roger separates singles and doubles evidence
and avoids guaranteeing playing time. Expand the comparison tool entry to inspect
the temporary inputs and calculated results. Click **Set profile**: the confirmed
budget must still be **$60,000**. Press **Escape** to close without editing.

### Task 3: save notes, update the profile, and request fresh analysis

1. Send:

   > Save Baylor University's men's tennis program to my shortlist with the note
   > "Ask about Computer Science".

   **Expected:** **Shortlist** shows Baylor once with that note, even if task 1
   already saved it. Refresh the same tab and check that the note, chat history,
   and profile remain while the backend session is alive.

2. Close the shortlist and send:

   > Change my confirmed budget to $45,000 and my singles UTR to 11.2. Just save
   > these changes for now; do not run a new search or comparison yet.

   **Expected:** Roger saves both changes through `update_player_profile`,
   acknowledges them, and offers fresh analysis without automatically running it.
   Open **Set profile** to confirm **45000** and **11.2**, then press **Escape**.

3. Send:

   > Now find matching programs again using my updated confirmed profile.

   **Expected:** Roger uses the $45,000 ceiling and singles UTR 11.2. Baylor must
   not be recommended as an eligible match because its $58,100 snapshot fees exceed
   that ceiling by **$13,100**. Saved shortlist entries are retained, so Baylor may
   remain there with its note; shortlist membership does not mean current
   eligibility. Inspect the new search's tool results and answer to verify the
   updated recommendations.

These tasks exercise structured outputs and reviewed answers, trusted state,
SDK hooks, inspectable tool calls, and confirmed versus hypothetical updates.
Backend logs provide the separate OpenTelemetry trace evidence described above.
