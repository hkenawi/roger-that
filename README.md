# Roger

## Table of contents

1. [Application and deployed agent](#application-and-deployed-agent)
2. [Codebase layout](#codebase-layout)
3. [Agent tools](#agent-tools)
4. [Course concepts](#course-concepts)
5. [Grader walkthrough](#grader-walkthrough)

## Application and deployed agent

**Deployed app:** https://roger-that-git-605731216879.europe-west1.run.app/
(It takes some time to load due to a hevay dataset. Please be patient.)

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

**Code**

- [`src/agents/models.py`](src/agents/models.py)
- [`src/agents/generator/agent.py`](src/agents/generator/agent.py)
- [`src/agents/critic/agent.py`](src/agents/critic/agent.py)
- [`src/agents/runner.py`](src/agents/runner.py)

### 2. RunContext/State

`RecruitingContext` carries the dataset, session store, current session ID, and
completed tool evidence. Tools receive it through `RunContextWrapper`, so a request
such as "Compare me with Baylor" can use the recruit's saved ratings and budget.
The server selects the session; model tool arguments do not select another user's
session. The store retains confirmed profile data, conversation history, shortlist
entries, and assessment snapshots. Temporary comparisons use a copy of the profile.
This is in-memory session state, not durable memory across independent sessions.

**Code**

- [`src/agents/generator/tools.py`](src/agents/generator/tools.py)
- [`src/memory/store.py`](src/memory/store.py)
- [`src/memory/models.py`](src/memory/models.py)
- [`src/recruiting_data/comparisons.py`](src/recruiting_data/comparisons.py)

### 3. Hooks

`AgentTraceHooks` subclasses the SDK's `RunHooks`. Its `on_llm_end` hook records
actual model-selected tool names and call IDs. Its `on_tool_start` hook attaches
invocation arguments and call IDs to the active span. The runner supplies these
hooks to both generator and critic runs.

Roger also removes em dashes from generated messages through the
`AgentCandidate.remove_response_em_dashes` Pydantic field validator. This is an
output-validation hook, distinct from the SDK lifecycle hooks above; it runs
before review and storage and preserves the user's original messages.

**Code**

- [`src/observability/hooks.py`](src/observability/hooks.py)
- [`src/agents/runner.py`](src/agents/runner.py)
- [`src/agents/models.py`](src/agents/models.py)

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

**Code**

- [`src/observability/tracing.py`](src/observability/tracing.py)
- [`src/observability/http.py`](src/observability/http.py)
- [`src/observability/hooks.py`](src/observability/hooks.py)
- [`src/observability/constants.py`](src/observability/constants.py)

### 5. Generator/Critic pattern

The generator uses tools and proposes a structured answer. Deterministic checks
first validate retrieved IDs, confirmed requirements, recommendation order, and
claims that a profile change was saved. A separate critic then reviews substantive
answers against the user's request, confirmed profile, and tool evidence. If the
critic finds the answer insufficient, feedback returns to the generator for up to
three revisions. Only accepted substantive answers are published. Interview-only
clarifications can skip critic review. Deadline and reviewer failures produce an
explicit failure response rather than an unreviewed recommendation.

**Code**

- [`src/agents/runner.py`](src/agents/runner.py)
- [`src/agents/generator/agent.py`](src/agents/generator/agent.py)
- [`src/agents/critic/agent.py`](src/agents/critic/agent.py)
- [`src/agents/critic/instructions.md`](src/agents/critic/instructions.md)

## Grader walkthrough

Complete all seven steps in the same browser tab. Send each quoted prompt using
the chat box and wait for the response.
Exact wording varies across model runs; the expected facts and state changes are
the checks. A turn has a configured deadline of at most 120 seconds.

### Step 1: set the recruit's profile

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
   | Preferred / required states | TX, CA, FL, NY |
   | Location preference | Required |
   | Required divisions | Leave all unchecked (any division) |

3. Click **Save profile**. The dialog closes and a **Profile saved.** notice
   appears. The form omits the degree credential and playing goals. You'll
   supply both in step 2.

### Step 2: discover matching programs

**First prompt**

> I'm an incoming freshman pursuing a bachelor's degree. Can you find me up to
> five schools that match my saved profile?

**Expected:** Roger asks which matters more to you, singles or doubles.
You shouldn't need to repeat anything you entered in the profile form.

**Reply to Roger's question**

> Singles and doubles matter equally to me. I want to compete for a singles
> roster spot, but I'm undecided about doubles. Neither is a must-play requirement.

**Expected:** Roger saves your answers and resumes the search without another
prompt. Click **View schools** to see up to five men's tennis programs ranked by
recommendation score. Each school should offer a bachelor's degree in Computer
Science, be in TX, CA, FL, or NY, and meet the $60,000 tuition and fees ceiling.

Expand the completed `find_matching_programs` **Tool call**. Note the first
school's name and the annual tuition and fees for each result. You'll use the
same top school in steps 3 and 4 and compare costs again in step 7.

### Step 3: assess athletic fit at the top school

> How do I compare with the men's tennis team at your first recommendation?
> Walk me through singles and doubles separately. How close am I to competing
> for a singles roster spot?

**Expected:** Check that `compare_recruit_with_program` uses the first school
from step 2. Roger compares your singles UTR of 11 and doubles UTR of 12 with
the available team benchmarks, explains any gaps, and flags missing evidence.
The comparison should avoid promising a roster spot or playing time.

### Step 4: explore the same school

> What else can you tell me about that school? Where is it, what do you know
> about its Computer Science program, and who coaches the men's tennis team?

**Expected:** Inspect `read_program_evidence` to confirm Roger looked up the
same school. Check the location, academic offerings, and coaching details
against the tool output. Roger should flag any details the dataset lacks.

### Step 5: lower the budget through chat

> Lower my annual tuition and required fees ceiling to $35,000. Save that
> change for now and wait before running another search.

**Expected:** Roger calls `update_player_profile` and offers to refresh the
analysis without running a search. Open **Set profile** and confirm the ceiling
is **35000** and the other fields are unchanged. Press **Escape** to close.

### Step 6: repeat the search with the updated profile

> Yes, please rerun the search and show me up to five matching schools.

**Expected:** Inspect the new `find_matching_programs` result. Every eligible
program must now cost **$35,000 or less** in annual tuition and required fees.

### Step 7: compare the two searches

> What changed from the first search?

**Expected:** Roger identifies which schools stayed, dropped out, or appeared
for the first time. Check the results from steps 2 and 6. Any school above the
new ceiling should drop out, even if it remains on the shortlist. If the results
are unchanged, Roger should explain how the original schools still fit the budget.
