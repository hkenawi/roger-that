# Roger: College Tennis Recruiting Business Proposal

This document records the agreed business purpose, user journeys, functional scope, evidence requirements, and demonstration boundaries for Roger. It is intended to let a reader who did not participate in discovery conduct technical grilling and prepare an implementation plan without reconstructing the conversation.

- **Business discovery baseline:** December 5, 2026.
- **Status:** Agreed product scope, with explicitly identified design questions.
- **Project:** Roger, a new project to be implemented from scratch in a separate repository when that repository is created. This proposal is temporarily stored in the Recruiting-App repository at the founder's request.
- **Primary user:** A tennis player pursuing a first college program or a transfer to another U.S. college program.
- **Journey endpoint:** An explained shortlist and a personalized introduction that the player reviews, approves, and sends to a controlled demonstration inbox.

## Table of contents

<!-- TOC:START -->

- [1. How to read this proposal](#1-how-to-read-this-proposal)
- [2. Executive proposal](#2-executive-proposal)
- [3. The problem Roger addresses](#3-the-problem-roger-addresses)
  - [3.1 Recruiting requires several kinds of research at once](#31-recruiting-requires-several-kinds-of-research-at-once)
  - [3.2 Team reputation does not establish personal opportunity](#32-team-reputation-does-not-establish-personal-opportunity)
  - [3.3 Doubles creates a distinct recruiting opportunity](#33-doubles-creates-a-distinct-recruiting-opportunity)
  - [3.4 Academic comparisons are easily conflated](#34-academic-comparisons-are-easily-conflated)
  - [3.5 Research does not automatically become effective outreach](#35-research-does-not-automatically-become-effective-outreach)
  - [3.6 Transfer recruits need a different context](#36-transfer-recruits-need-a-different-context)
- [4. Users, goals, and boundaries of authority](#4-users-goals-and-boundaries-of-authority)
  - [4.1 Primary users](#41-primary-users)
  - [4.2 Player-defined success](#42-player-defined-success)
  - [4.3 What Roger can and cannot decide](#43-what-roger-can-and-cannot-decide)
- [5. Business value and validation status](#5-business-value-and-validation-status)
- [6. Agreed scope register](#6-agreed-scope-register)
- [7. The complete user journey](#7-the-complete-user-journey)
- [8. Avenue one: interview and player profile](#8-avenue-one-interview-and-player-profile)
  - [8.1 Interview purpose](#81-interview-purpose)
  - [8.2 Player information to capture](#82-player-information-to-capture)
  - [8.3 Transfer context](#83-transfer-context)
  - [8.4 Confirmed preference versus inference](#84-confirmed-preference-versus-inference)
- [9. Avenue two: research and compare real schools](#9-avenue-two-research-and-compare-real-schools)
  - [9.1 What is being searched](#91-what-is-being-searched)
  - [9.2 Academic offering](#92-academic-offering)
  - [9.3 Academic strength](#93-academic-strength)
  - [9.4 Simple admissions context](#94-simple-admissions-context)
  - [9.5 Annual tuition budget](#95-annual-tuition-budget)
  - [9.6 Geography and climate](#96-geography-and-climate)
  - [9.7 Schools outside prepared tennis coverage](#97-schools-outside-prepared-tennis-coverage)
- [10. Avenue three: singles playing-opportunity analysis](#10-avenue-three-singles-playing-opportunity-analysis)
  - [10.1 The question is individual and time-specific](#101-the-question-is-individual-and-time-specific)
  - [10.2 Evidence Roger needs](#102-evidence-roger-needs)
  - [10.3 Reasoning Roger should demonstrate](#103-reasoning-roger-should-demonstrate)
  - [10.4 Expected answer](#104-expected-answer)
- [11. Avenue four: doubles playing-opportunity analysis](#11-avenue-four-doubles-playing-opportunity-analysis)
  - [11.1 Doubles is a first-class part of the product](#111-doubles-is-a-first-class-part-of-the-product)
  - [11.2 Evidence needed specifically for doubles](#112-evidence-needed-specifically-for-doubles)
  - [11.3 Doubles reasoning boundaries](#113-doubles-reasoning-boundaries)
  - [11.4 Separate and combined conclusions](#114-separate-and-combined-conclusions)
- [12. Avenue five: explain recommendations and trade-offs](#12-avenue-five-explain-recommendations-and-trade-offs)
  - [12.1 What an explanation must connect](#121-what-an-explanation-must-connect)
  - [12.2 Useful comparison dimensions](#122-useful-comparison-dimensions)
  - [12.3 Strength and uncertainty](#123-strength-and-uncertainty)
- [13. Avenue six: conversational refinement](#13-avenue-six-conversational-refinement)
  - [13.1 Supported changes](#131-supported-changes)
  - [13.2 Worked refinement example](#132-worked-refinement-example)
  - [13.3 Constraints that eliminate every candidate](#133-constraints-that-eliminate-every-candidate)
- [14. Avenue seven: memory and a personal shortlist](#14-avenue-seven-memory-and-a-personal-shortlist)
  - [14.1 What should persist](#141-what-should-persist)
  - [14.2 Expected returning-player behavior](#142-expected-returning-player-behavior)
- [15. Avenue eight: personalized introductions and optional video](#15-avenue-eight-personalized-introductions-and-optional-video)
  - [15.1 Purpose and inputs](#151-purpose-and-inputs)
  - [15.2 School-specific personalization](#152-school-specific-personalization)
  - [15.3 Video boundary](#153-video-boundary)
  - [15.4 Single-program and multiple-program preparation](#154-single-program-and-multiple-program-preparation)
- [16. Avenue nine: human approval and controlled real delivery](#16-avenue-nine-human-approval-and-controlled-real-delivery)
  - [16.1 The approved action](#161-the-approved-action)
  - [16.2 Intended recipient versus actual destination](#162-intended-recipient-versus-actual-destination)
  - [16.3 Delivery outcome](#163-delivery-outcome)
- [17. Data inventory by business object](#17-data-inventory-by-business-object)
  - [17.1 Recruit and preferences](#171-recruit-and-preferences)
  - [17.2 Institution and real school evidence](#172-institution-and-real-school-evidence)
  - [17.3 Real tennis-program identity and contacts](#173-real-tennis-program-identity-and-contacts)
  - [17.4 Synthetic tennis evidence](#174-synthetic-tennis-evidence)
  - [17.5 Derived and interaction records](#175-derived-and-interaction-records)
- [18. Data sources and research approach](#18-data-sources-and-research-approach)
  - [18.1 Source hierarchy](#181-source-hierarchy)
  - [18.2 Evidence to retain for material facts](#182-evidence-to-retain-for-material-facts)
  - [18.3 UTR and other production tennis sources](#183-utr-and-other-production-tennis-sources)
- [19. Real, reported, synthetic, and derived information](#19-real-reported-synthetic-and-derived-information)
  - [19.1 The agreed boundary](#191-the-agreed-boundary)
  - [19.2 Presenting a synthetic roster at a real school](#192-presenting-a-synthetic-roster-at-a-real-school)
  - [19.3 Separation in outreach](#193-separation-in-outreach)
  - [19.4 Missing information](#194-missing-information)
- [20. Preparing the synthetic tennis scenarios](#20-preparing-the-synthetic-tennis-scenarios)
  - [20.1 Purpose](#201-purpose)
  - [20.2 Coverage](#202-coverage)
  - [20.3 Essential scenario patterns](#203-essential-scenario-patterns)
  - [20.4 Internal consistency](#204-internal-consistency)
- [21. Representative end-to-end business cases](#21-representative-end-to-end-business-cases)
  - [21.1 First-time recruit balancing tennis and academics](#211-first-time-recruit-balancing-tennis-and-academics)
  - [21.2 Transfer seeking a doubles-first route](#212-transfer-seeking-a-doubles-first-route)
  - [21.3 Preference change toward climate](#213-preference-change-toward-climate)
  - [21.4 Incomplete tennis evidence](#214-incomplete-tennis-evidence)
  - [21.5 Real school outside the prepared set](#215-real-school-outside-the-prepared-set)
  - [21.6 Approval, editing, and delivery uncertainty](#216-approval-editing-and-delivery-uncertainty)
- [22. Business acceptance criteria and evaluation](#22-business-acceptance-criteria-and-evaluation)
  - [22.1 Minimum business acceptance](#221-minimum-business-acceptance)
  - [22.2 What the evaluation should challenge](#222-what-the-evaluation-should-challenge)
  - [22.3 Suggested measures](#223-suggested-measures)
- [23. What is outside the agreed version](#23-what-is-outside-the-agreed-version)
- [24. Production data path and business risks](#24-production-data-path-and-business-risks)
  - [24.1 What would have to replace synthetic evidence](#241-what-would-have-to-replace-synthetic-evidence)
  - [24.2 Risk register](#242-risk-register)
  - [24.3 Commercial assumptions still untested](#243-commercial-assumptions-still-untested)
- [25. Course-project context](#25-course-project-context)
- [26. Questions for technical grilling](#26-questions-for-technical-grilling)
  - [26.1 Business-policy details to settle](#261-business-policy-details-to-settle)
  - [26.2 Data preparation and evidence questions](#262-data-preparation-and-evidence-questions)
  - [26.3 Agent responsibilities and implementation questions](#263-agent-responsibilities-and-implementation-questions)
  - [26.4 Expected output from grilling](#264-expected-output-from-grilling)
- [27. Business glossary](#27-business-glossary)
- [28. Source registry and handoff notes](#28-source-registry-and-handoff-notes)
  - [28.1 Primary-source entry points](#281-primary-source-entry-points)
  - [28.2 Handoff completeness](#282-handoff-completeness)

<!-- TOC:END -->

## 1. How to read this proposal

This is a business proposal and discovery handoff. It specifies what Roger should accomplish, what information it needs, and what its conclusions mean. It does not select a model, framework, database, agent topology, ranking formula, hosting architecture, or implementation sequence.

Three kinds of statements appear throughout:

- **Agreed scope:** Decisions explicitly settled with the founder. These form the baseline for technical design.
- **Business implications:** Explanations and examples that make the agreed behavior concrete. They do not establish additional features beyond the stated scope.
- **Open questions:** Choices that were not settled. These must remain visible during technical grilling rather than being silently converted into requirements.

Examples involving tennis players, ratings, lineups, partnerships, results, and roster changes are illustrative unless expressly identified as a verified public-source example. Numerical examples are not a selected scoring formula or validated prediction model.

The institution list is deliberately not included. Coverage was agreed, but the founder deferred selecting the actual institutions.

This document is AI-assisted planning material. It is separate from the course's required, personally authored `DESIGN.md` and is not a substitute for that submission document.

## 2. Executive proposal

Roger is an AI college-tennis recruiting adviser. It helps a player identify programs worth pursuing, understand the trade-offs between those programs, assess the kind of playing opportunity they want, and prepare a credible first approach to college coaches.

Its distinctive capability is answering a contextual question:

> Given my level, my goals, and the players likely to compete for places when I arrive, could I play on this team in the role I want?

That question applies independently to singles and doubles. A player may want immediate singles competition, a doubles opportunity, a development path toward a future lineup role, a roster place, or a combination. Roger must discover the player's goal rather than impose one definition of success.

The answer combines tennis opportunity with real academic, financial, geographic, and climate information. A school can be a strong academic fit but a weak immediate tennis opportunity. Another can provide a clearer playing path while requiring an academic or location compromise. Roger should explain those differences and help the player refine their priorities.

The first version supports first-time recruits and transfers, men's and women's programs, persistent preferences and shortlists, personalized introductions, human approval, and real email delivery to a controlled inbox.

The demonstration uses real institutions and real school facts. Only the tennis evidence needed to demonstrate competitive-fit analysis is synthesized. Roger must preserve that distinction wherever it presents a projection or prepares an outgoing message.

## 3. The problem Roger addresses

### 3.1 Recruiting requires several kinds of research at once

A player is choosing both an educational setting and a tennis environment. They need to understand academic offerings, admissions expectations, tuition, location, climate, program strength, possible playing time, and whom to contact. These facts are spread across catalogs, admissions pages, tuition schedules, athletics sites, match reports, ranking sources, and the player's own records.

Finding a page is only the beginning. The family must identify the relevant campus, year, applicant category, roster season, and comparison group. A search result about a graduate degree does not establish an undergraduate major. A historical match result does not necessarily describe the team the recruit would join.

### 3.2 Team reputation does not establish personal opportunity

A team's reputation or ranking is insufficient to tell an individual recruit whether they could compete. Actual lineup choices, reserves, newcomers, departures, and the intended arrival season can change the answer.

The same recruit may prefer a strong team with a development path or a weaker team offering immediate competition. Neither preference is universally correct. A useful recommendation must reflect the player's priorities.

### 3.3 Doubles creates a distinct recruiting opportunity

A singles-only comparison misses an important part of the player's possible contribution. A player can have different prospects in singles and doubles. Doubles involves partnerships, actual match usage, available partners, and evidence of performance in that discipline.

A strong singles rating does not establish a specific doubles role. Conversely, a limited immediate singles opportunity does not by itself eliminate a plausible doubles opportunity.

### 3.4 Academic comparisons are easily conflated

Three different questions are often compressed into the phrase academic fit:

1. Does the school offer the intended subject?
2. How strong is the university or that subject according to a stated measure?
3. How does the player's record compare with the applicable admissions information?

These require different evidence. Major availability does not prove academic strength. A published student profile does not establish an individual admission probability.

### 3.5 Research does not automatically become effective outreach

After identifying a program, the player still needs to introduce themselves accurately and explain why the school interests them. They may omit useful facts, exaggerate an unearned goal, use the wrong coach's name, or send a generic message that does not reflect their priorities.

Roger should connect research to a reviewed introduction, reducing the work needed to act on a shortlist.

### 3.6 Transfer recruits need a different context

A transfer may want more playing time, a different academic environment, a particular major, a different location, or a combination. The question concerns the intended arrival season at the destination. Freshman admissions information must not silently become a transfer assessment.

Supporting transfers in discovery does not mean Roger is taking responsibility for transfer eligibility, contact authorization, or credit equivalency in this version.

## 4. Users, goals, and boundaries of authority

### 4.1 Primary users

| User situation | Main need | Expected Roger outcome |
| --- | --- | --- |
| First-time college recruit | Discover suitable programs and begin outreach. | An explained shortlist aligned with tennis and school preferences, followed by a reviewed introduction. |
| Transfer recruit | Find a better destination while preserving valued parts of the current situation. | A destination-season comparison reflecting the intended move and an appropriate transfer introduction. |
| International applicant | Understand school fit using a simple academic and English-proficiency profile. | Applicable academic context without treating nationality alone as proof of a particular requirement. |
| Player prioritizing singles | Understand the desired singles opportunity and its timing. | A singles assessment with doubles considered according to the player's stated interests. |
| Player prioritizing doubles | Understand potential contribution through doubles. | A separate doubles assessment rather than an answer inferred from singles alone. |

First-time/transfer status and domestic/international applicant context are independent characteristics. An international player can also be a transfer.

### 4.2 Player-defined success

Roger must accommodate goals such as:

- Competing in singles and doubles immediately.
- Accepting mostly doubles competition in the first season.
- Joining a strong team and developing toward a later singles role.
- Competing for a particular singles position or range by a stated year.
- Making a roster while accepting uncertainty about match appearances.
- Prioritizing academics or climate while accepting a weaker tennis program.

These examples guide the interview. They are not a closed menu that restricts what the player may say.

### 4.3 What Roger can and cannot decide

Roger can research, compare, explain, ask questions, retain confirmed preferences, maintain a shortlist, draft an introduction, request approval, and carry out an approved demonstration send.

The player decides their priorities, which programs to save, what personal facts to include, whether the final message represents them, and whether to approve sending.

Roger does not grant admission, certify eligibility, award scholarships, promise a roster place, choose a coach's lineup, or establish a future doubles partnership.

Parent/coach account linking, delegated editing, and academy dashboards were part of the earlier Rally context. They have not been included in Roger's agreed first-version scope.

## 5. Business value and validation status

The proposed value is a connected decision process: discover plausible options, understand their trade-offs, and act on them without repeatedly gathering the same information.

| Value | What the player experiences | What would support the claim |
| --- | --- | --- |
| Less research work | Relevant facts and sources appear together. | Observed time and effort compared with the player's ordinary process. |
| Better personal fit | Recommendations change when the player's priorities change. | Correct preference handling and useful explanations in representative cases. |
| Clearer tennis opportunity | Singles and doubles prospects are explained for the target season. | Traceable evidence, appropriate uncertainty, and later real-world outcome validation. |
| More credible outreach | Drafts accurately reflect the player and intended school. | Factual review and the amount of editing needed before approval. |
| Continuity | Preferences, selections, and drafts survive a later visit. | A returning user resumes without reconstructing the process. |
| Player control | No message sends merely because it was drafted. | Demonstrated separation of preparation, review, approval, and delivery. |

These are product hypotheses, not established customer results. Synthetic tennis scenarios can demonstrate behavior and expose errors; they cannot validate real-world prediction accuracy or willingness to pay.

No Roger subscription price, trial allowance, academy pricing, revenue forecast, acquisition plan, market-size estimate, or paid pilot has been agreed. The earlier Rally commercial model and five-player pilot are not automatically part of Roger.

## 6. Agreed scope register

| ID | Agreed decision | Consequence for planning |
| --- | --- | --- |
| B01 | Roger is a fresh project, to be built from scratch. | Existing Rally implementation choices are not assumed to be Roger decisions. |
| B02 | Support first-time recruits and transfers. | Interview and applicant context must distinguish the two paths. |
| B03 | Support men's and women's tennis programs. | Program identity must distinguish the teams at one institution. |
| B04 | Include singles and doubles. | Both disciplines need evidence, goals, analysis, and uncertainty handling. |
| B05 | Let the player define the desired role and timing. | Do not impose a freshman top-six singles goal. |
| B06 | Accept singles and doubles evidence independently, with optional results and experience. | Missing evidence in one discipline limits that assessment without fabricating a substitute. |
| B07 | Use real academic and other school facts. | Attach sources and the applicable year or cohort to material comparisons. |
| B08 | Keep the academic profile relatively simple. | Collect GPA and scale, available SAT/ACT, and relevant English-proficiency information such as TOEFL. |
| B09 | Compare academic offering, academic strength, and admissions context separately. | One type of evidence cannot silently answer all three questions. |
| B10 | Use an annual tuition budget. | Do not compare an all-cost total against a tuition-only amount. |
| B11 | Begin with 30 real institutions, 10 each from NCAA Divisions I, II, and III. | Select the actual institutions later; verify each actual program and affiliation. |
| B12 | Prepare tennis coverage for both actual programs at the selected institutions. | The target can approach 60 separate team datasets; do not invent a nonexistent team. |
| B13 | Other schools can be researched, with tennis fit unavailable where no prepared evidence exists. | Additional research must not trigger invented rosters. |
| B14 | Synthesize only the tennis data required for the competitive-fit demonstration. | Invented ratings, lineups, partnerships, and roster changes remain labeled scenario evidence. |
| B15 | Explain and refine recommendations conversationally. | Preserve the relationship between a preference change and the resulting comparison. |
| B16 | Save preferences, shortlist selections, notes, and relevant decisions across sessions. | Returning users can resume their recruiting research. |
| B17 | Prepare personalized coach introductions with optional player-supplied video links. | Video analysis and video production are not required. |
| B18 | Require human review and approval before sending. | Approval must refer to the message and destinations actually shown. |
| B19 | Send real email to a controlled demonstration inbox, which may be the founder's. | Distinguish intended coach identity from actual delivery destination. |
| B20 | End this version's journey after approved first outreach. | Ongoing inbox management, calls, offers, calendars, and eligibility workflows are beyond the agreed scope. |

## 7. The complete user journey

| Stage | Player action | Roger's responsibility | Visible outcome |
| --- | --- | --- | --- |
| 1. Establish context | Describe recruiting situation, level, goals, and school preferences. | Ask relevant follow-ups and distinguish confirmed choices from unresolved questions. | A reviewable player profile. |
| 2. Discover programs | Request recommendations or ask about a school. | Find candidates, check applicable facts, and identify available tennis coverage. | Candidate programs with source-backed school information. |
| 3. Assess opportunity | Ask whether they could play in their desired role. | Analyze singles and doubles evidence for the intended season. | Separate assessments, conditions, and coach questions. |
| 4. Compare trade-offs | Compare schools or ask why one is preferred. | Explain relevant tennis, academic, tuition, location, and climate differences. | An understandable comparison with important unknowns. |
| 5. Refine | Change a priority or requirement. | Clarify ambiguity, update the confirmed preference, and revise the comparison. | A revised list with an explanation of what changed. |
| 6. Shortlist | Save programs and notes. | Retain the selected programs and relevant context. | A persistent personal shortlist. |
| 7. Prepare outreach | Choose a program and provide personal details. | Draft an accurate introduction and use verified program information. | An editable school-specific message. |
| 8. Review and approve | Inspect the exact message and delivery information. | Make approval explicit and preserve the distinction between draft and send. | A reviewed, approved version. |
| 9. Deliver | Authorize the demonstration send. | Send the approved message to the controlled inbox and report the outcome accurately. | Real delivery evidence or an explicit unresolved/failed result. |

The journey is not rigidly linear. A player can research a named school before finishing every preference, revisit tennis goals after seeing a trade-off, or return later to a saved draft. Roger must explain what can be assessed with the information currently available.

## 8. Avenue one: interview and player profile

### 8.1 Interview purpose

The interview converts the player's description into usable preferences and identifies the evidence needed for the requested comparison. It requires no pre-existing personal dataset, but it does create important user-supplied data.

Roger should avoid collecting information simply because it might eventually be useful. It should explain why a missing answer matters and allow the player to proceed with a limited assessment where appropriate.

### 8.2 Player information to capture

| Area | Information | Business use and limits |
| --- | --- | --- |
| Recruiting path | First-time recruit or transfer. | Select the appropriate context; does not determine eligibility. |
| Intended program | Men's or women's team category. | Search the correct program and coaching staff. |
| Timing | Intended arrival term/season and desired timing of a role. | Compare the roster relevant to arrival, not just today's team. |
| Singles goal | Desired participation, position/range, or development path. | Define the singles question Roger must answer. |
| Doubles goal | Desired participation and timing; whether doubles can be the main initial route. | Prevent singles-only recommendations. |
| Tennis trade-offs | Playing time, team strength, development, and acceptable compromises. | Explain which opportunity is attractive to this player. |
| Singles evidence | Rating, rating system, date, source, relevant results. | Compare like-for-like evidence and retain limitations. |
| Doubles evidence | Doubles rating where available, results, partners, opponents, experience. | Support a separate doubles analysis. |
| Player description | Confirmed strengths, goals, current experience, optional personal story. | Inform questions and outreach without converting self-report into verified fact. |
| Academic interest | Intended major/minor or undecided status. | Check offerings and choose relevant academic comparisons. |
| Academic priorities | University strength, subject strength, admissions context, and their importance. | Avoid imposing one definition of academic fit. |
| High school record | GPA, scale, weighted/unweighted status when known. | Make simple, appropriately qualified comparisons. |
| Tests | Available SAT/ACT scores, test date and type; relevant English-proficiency results such as TOEFL. | Compare only against applicable school information. Missing scores remain missing. |
| Applicant context | First-year/transfer and relevant international education or English-proficiency context. | Retrieve the correct requirements without inferring a universal rule from nationality. |
| Location | Preferred/required states, regions, or other geographic constraints. | Filter or compare candidates. |
| Climate | What the player means by warmer or better weather and the relevant months. | Use meaningful climate comparisons rather than a current forecast. |
| Financial limit | Annual tuition budget and the applicable currency. | Compare with the relevant tuition period and rate. |
| Tuition context | Entry year and residency information where necessary to identify a published rate. | School location alone does not establish tuition residency. |
| Outreach identity | Name and personal details the player chooses to share. | Prepare an introduction without exposing every profile field. |
| Optional media | Player-supplied recruiting or match-video link. | Include in outreach when selected. |

### 8.3 Transfer context

Supporting transfers means Roger should understand why the player wants to move, the intended arrival season, what they want to improve, and what they want to preserve. Current college and major provide useful context.

Adding college GPA and other simple transfer academic information is a recommended elaboration for technical grilling, not a fully specified transcript workflow. The exact transfer academic fields remain open. Roger must not use a freshman admitted-student profile as if it were a transfer admission assessment.

Course-by-course credit equivalency, remaining eligibility calculations, transfer-contact clearance, and destination compliance determinations are outside this version.

### 8.4 Confirmed preference versus inference

If the player says they train in Florida, Roger may ask whether warm weather is important. That statement alone should not become a permanent Florida-only requirement.

If the player explicitly says, "I only want Florida," the geographic requirement can be confirmed. Later saying, "Include California too," changes that requirement for the subsequent search.

The exact interview interface and preference representation are technical-design questions. The business requirement is that the player can recognize and correct the preferences Roger uses.

## 9. Avenue two: research and compare real schools

### 9.1 What is being searched

The searchable object is a real institution and its actual tennis program. The academic school and its men's or women's tennis program are related but distinct. One school's academic facts can support both teams, while coaching contacts and competitive evidence belong to the particular program.

The initial prepared set is 30 real institutions: 10 each from NCAA Divisions I, II, and III. Both actual programs should receive tennis scenarios where those programs exist. The roster count is therefore not simply 30, and a nonexistent team must not be fabricated to reach a target number.

Actual institutions, relevant seasons, and source coverage will be selected later. School selection is not a prerequisite for understanding this proposal.

### 9.2 Academic offering

Roger should answer whether the intended undergraduate subject is offered at the relevant campus and whether it is a major, minor, concentration, or a different credential. A similarly named graduate program is not evidence that the desired undergraduate path exists.

Official catalogs and department pages are the primary sources. Catalog year, campus, degree level, exact program name, and any material entry conditions should accompany the fact. A source example is [SDSU's university catalog entry point](https://caa.sdsu.edu/curriculum/university-catalog).

### 9.3 Academic strength

The player may care about the university overall, the intended subject, or both. Roger should identify the measure used rather than describe a school as academically stronger without evidence.

If rankings are used, preserve publisher, list, scope, year, and position or band. Do not compare positions from unrelated lists as if they measured the same population. An absent rank is unknown rather than a zero-quality score.

The ranking source, permitted use, coverage, and method for comparing university and subject strength remain open. This proposal does not authorize inventing an academic ranking to complete a table.

### 9.4 Simple admissions context

The agreed starting profile includes high school GPA and scale, available SAT/ACT results, and applicable English-proficiency information. Roger should distinguish a firm published requirement from a descriptive profile of a particular student cohort.

For each comparison, preserve applicant type, cohort/year, GPA definition, score context, and the school's applicable policy. Unsupported grade conversions remain unresolved. A planned test is not an earned score. A missing test result is not a zero.

Official admissions pages and school-published Common Data Sets are source candidates. [USC's Common Data Set page](https://oir.usc.edu/statistics-data-visualization/common-data-set/) illustrates dated institutional reporting. [SDSU's international application guidance](https://admissions.sdsu.edu/international/first-years/steps-apply) and [transfer requirements](https://admissions.sdsu.edu/transfers/minimum-requirements) illustrate why applicant category and test details must be checked against the school rather than generalized.

Roger should describe evidence-backed comparisons and missing information. It should not manufacture an individual admission probability or promise that a coach can overcome a requirement.

### 9.5 Annual tuition budget

The player supplies the amount they can pay annually toward tuition. Roger compares this with a real, dated tuition rate applicable to the stated entry year and relevant residency basis.

For example, if applicable annual tuition is $40,000 and the player's tuition budget is $25,000, the pre-aid gap is $15,000. This arithmetic describes a gap, not the probability of obtaining funding.

Fees, housing, and meals may be shown separately when available; they are not silently included in the tuition comparison. Published average net price is not a personal scholarship offer. Any use of guaranteed academic awards requires their real terms and applicability. Scholarship prediction and offer comparison are outside the agreed journey.

Whether tuition budget is a hard filter, a preference, or a displayed gap by default remains a business-policy question for grilling. The same is true of how tuition should affect the order relative to tennis and academics.

### 9.6 Geography and climate

Location can be required or preferred according to the player's instructions. Roger should clarify vague statements such as "better weather" before translating them into comparisons.

Possible measures include temperatures in the months the player cares about, precipitation, or the frequency of cold conditions. The selected measure, units, and source period need to be visible. A current forecast does not establish the climate the player would experience over college seasons.

[NOAA's U.S. Climate Normals](https://www.ncei.noaa.gov/products/land-based-station/us-climate-normals) is a candidate for historical climate comparisons. How a campus is matched to an appropriate location or station remains a data-design question.

### 9.7 Schools outside prepared tennis coverage

Roger can research a real school outside the prepared set. It can provide verified academic, tuition, location, and contact information as available, and the player can consider it alongside other schools.

Tennis fit remains unavailable unless supporting scenario evidence has been prepared. Roger must not create an on-the-fly fictional roster and present it as discovered information. A school with unavailable tennis fit remains distinct from a school assessed as a poor tennis fit.

## 10. Avenue three: singles playing-opportunity analysis

### 10.1 The question is individual and time-specific

Singles analysis starts from the player's stated goal and intended arrival season. Competing for an immediate role, developing toward a later role, and making a roster are different questions. Roger should state which one its assessment addresses.

The creative work is connecting evidence about the current team to plausible future competition for places, while making uncertainty visible.

### 10.2 Evidence Roger needs

- Dated singles ratings on an identified comparable scale.
- Multiple actual or scenario-authored match lineups, with each player's numbered position.
- Match results and relevant opponent context.
- Returning starters and reserves.
- Confirmed newcomers and departures for the target season.
- Uncertain returners and newcomers whose level is unknown.
- Relevant recruit-versus-roster results where available.
- Evidence dates and the relationship between those dates and the target season.

The demonstration authors these tennis records as a coherent scenario. A future production version would need authorized, current evidence with adequate coverage.

### 10.3 Reasoning Roger should demonstrate

First establish how the team actually used its players across matches. A higher rating alone should not erase consistent evidence that the coach used another player ahead of them.

Then distinguish a genuine change in position from a possible substitution. A player moving up while regular starters are absent provides different evidence from a player holding the higher position while those regulars are present. An incomplete scorecard leaves that explanation uncertain.

Next account for the target-season roster. Remove confirmed departures, include reserves and known arrivals, and preserve uncertainty about people whose status or level is unresolved. A senior label alone is not a confirmed departure.

Finally compare the recruit with the relevant competition using available ratings and results. A recent verified result may add context to a rating comparison; one result is not proof of a guaranteed role.

An official [SDSU match report](https://goaztecs.com/news/2026/01/11/mens-tennis-sweeps-ucsd-falls-to-usc-in-doubleheader) illustrates the form of evidence: it records numbered singles positions and doubles pairings for two different opponents. This is a source-format example, not a selected Roger institution or a Roger projection.

### 10.4 Expected answer

An assessment should identify:

1. The desired role and season.
2. The supported competitive position or qualitative opportunity.
3. The evidence supporting it.
4. Assumptions and unresolved competitors.
5. How the assessment changes under relevant roster scenarios.
6. The most useful question to ask the coach.

An illustrative outcome might read: "You appear competitive around the last singles positions in this demonstration scenario. An uncertain returner and one newcomer could change that opportunity. Ask the coach how they expect those players to figure into next season."

Exact numerical ranges require enough evidence to support them. Roger may instead report a limited assessment or unavailable fit. It must not invent a calibrated chance of starting, admission, or receiving a scholarship.

## 11. Avenue four: doubles playing-opportunity analysis

### 11.1 Doubles is a first-class part of the product

Doubles is not an optional footnote to a singles projection. The interview, dataset, comparison, explanation, and outreach should all support a player whose most plausible or preferred immediate contribution is doubles.

The player can prioritize both disciplines, accept mostly doubles initially, or express a different balance. Roger must retain that distinction when explaining fit.

### 11.2 Evidence needed specifically for doubles

| Evidence | Why it matters |
| --- | --- |
| Player's doubles rating, if available, with scale/date/source | Provides discipline-specific evidence without substituting a singles rating. |
| Player's doubles results | Shows performance with identified partners against identified opponents. |
| Existing team partnerships across matches | Shows actual use and how stable or variable pairings have been. |
| Pair's court position and dated result | Places the partnership in the team's match context. |
| Alternative partners and reserve appearances | Shows competition outside the most visible pairings. |
| Returning and departing members of partnerships | Identifies possible changes in combinations for the arrival season. |
| Incoming players and their doubles evidence | Adds competition or partnership possibilities, with uncertainty preserved. |
| Player/coach-reported experience or strengths | Can support questions and context, but remains attributed self-report. |

Pair performance belongs to a particular combination, opponent, and date. A player's results with one partner should not become a guarantee of performance with another.

### 11.3 Doubles reasoning boundaries

Roger should ask which partnerships are established, which members are expected back, whether alternatives were actually used, and what evidence exists about the recruit's doubles performance.

A departing partnership member may create a question worth asking. It does not establish that the recruit will take that place. A returning partnership is relevant evidence, not proof that the coach will never change it.

Roger must not treat the average of two ratings as proof of partnership effectiveness. It must not infer chemistry, court preference, handedness, playing style, or compatibility without evidence. Reported complementary strengths can be discussed as a hypothesis to ask the coach about.

### 11.4 Separate and combined conclusions

Roger should be able to explain all of the following:

- Plausible opportunities in both disciplines.
- A clearer immediate doubles path than singles path.
- A plausible singles role with uncertain doubles opportunity.
- A development-oriented fit rather than immediate match competition.
- Enough singles evidence but insufficient doubles evidence, or the reverse.

The combined recommendation depends on the player's stated priorities. It should not hide a doubles opportunity behind an unfavorable singles conclusion or penalize a doubles-focused player as though singles were their only goal.

## 12. Avenue five: explain recommendations and trade-offs

### 12.1 What an explanation must connect

Every material recommendation should connect the player's priorities to the particular program's evidence. The explanation should distinguish:

- Verified school facts.
- Player-supplied information.
- Synthetic tennis observations.
- Roger's derived assessment.
- Assumptions, unresolved facts, and missing coverage.

An explanation is not a new opportunity to invent evidence. When asked why a school was recommended, Roger should explain the comparison already made, retrieve additional evidence if necessary, or acknowledge that a claim cannot be supported.

### 12.2 Useful comparison dimensions

| Dimension | Example of a useful explanation | Insufficient explanation |
| --- | --- | --- |
| Desired singles opportunity | Identifies the target season, relevant competitors, and assumptions. | "Your rating looks good." |
| Doubles opportunity | Discusses actual scenario pairings and unresolved partnership questions. | "You are good at singles, so doubles should be fine." |
| Team strength | Names the comparison evidence and its category/date. | "Division I is always your best option." |
| Academic offering | Confirms the intended subject and credential at the correct campus. | "The school is prestigious." |
| Academic strength | Names the measure, scope, and year. | An unsupported label such as "top academics." |
| Admissions context | Compares like-for-like information and identifies limits. | A made-up admission percentage. |
| Tuition | Shows the applicable rate, period, budget, and known gap. | Treating an average net price as the player's bill. |
| Climate | Uses the months and measure the player cares about. | Today's temperature as proof of year-round climate. |

### 12.3 Strength and uncertainty

An unknown tennis fit is not a negative finding. A confirmed mismatch and an unavailable assessment must be distinguishable in the explanation and comparison.

Roger should explain when a conclusion is sensitive to a missing rating, uncertain returner, new partnership, or unavailable transfer admissions comparison. The format of evidence-strength labels and any numerical scoring remain open.

## 13. Avenue six: conversational refinement

### 13.1 Supported changes

The player can revise location, climate, academic interests, tennis priorities, timing, division preferences, and tuition constraints. Roger should clarify whether the request changes a requirement, a preference, or only a temporary comparison.

The business need is visible control: the player should be able to understand which preference changed and how that affected the candidate list or its order.

### 13.2 Worked refinement example

The player says:

> Include weaker teams in areas with better weather.

Roger needs to establish what weaker means in this context: lower measured team strength, a more accessible singles lineup, a more accessible doubles opportunity, or a combination. It also needs to know what better weather means and which months matter.

If the player's original objective was immediate singles and doubles participation, Roger should not discard it merely because team strength is now less important. It can explain that the revised search prioritizes warmer climate while retaining the desired playing opportunity and other confirmed requirements.

The revised result should show newly suitable programs, any programs that become less attractive, and the trade-off responsible for the change. Specific ranking weights are not settled by this example.

### 13.3 Constraints that eliminate every candidate

If no program satisfies all confirmed requirements, Roger should say so. It can identify which requirements are limiting the search and explain a proposed relaxation. It should not silently remove a required major or location restriction to fill a list.

The interface for previewing changes, the number of options shown, and the default distinction between hard and soft preferences remain open for grilling.

## 14. Avenue seven: memory and a personal shortlist

### 14.1 What should persist

The agreed scope includes preferences and shortlist continuity across sessions. Useful retained business information includes:

- Confirmed player goals and their timing.
- Tennis and academic information the player supplied.
- Required and preferred school choices.
- Selected programs and the player's notes.
- Relevant explanations and scenario identity behind a saved assessment.
- Saved introduction text and its relationship to the intended program.
- Approval and delivery outcomes where applicable.

This is interaction-derived information. It is not fabricated evidence. Roger should distinguish a user-confirmed decision from an inference it has not checked.

### 14.2 Expected returning-player behavior

A player who returns should be able to resume a shortlist or draft without repeating the entire interview. If their arrival season, level, or priorities have changed, Roger should identify which assessments need another look.

Old facts and earlier assessments must not silently become current simply because they were remembered. How long histories are retained, how users edit/delete them, and which context is supplied to the agent are open design questions.

The class concept of memory across sessions should be demonstrated by relevant prior information affecting a later interaction, not merely by the existence of stored records.

## 15. Avenue eight: personalized introductions and optional video

### 15.1 Purpose and inputs

The introduction turns a researched selection into a credible first approach. It should reflect the player's actual achievements, recruiting path, intended arrival year, academic interests, and reason for considering the program.

Potential inputs include name, current singles/doubles evidence, selected results, current college for a transfer, academic information chosen for sharing, personal story, goals, and a player-supplied video link. A useful draft need not include every field.

Roger can ask for missing details rather than inventing them. Current ability and future targets must remain distinct. A planned SAT, desired UTR, or hoped-for result cannot become an earned achievement.

### 15.2 School-specific personalization

Verified coach identity, relevant academic offering, and a genuine player-stated reason can support personalization. A generic compliment is not a substitute for a reason the player actually endorses.

The player may use an academic interest, location preference, or an honest question about future tennis opportunities. Synthetic scenario findings can inform which questions to ask, but must not become factual claims about the real school's roster.

For example, a question about how the coach sees doubles opportunities next season is appropriate. A statement that a real player is leaving, based only on a fictional departure in the dataset, is not an established school fact.

### 15.3 Video boundary

The agreed requirement is that the player can supply a video link for inclusion in outreach. The conversation also raised upload as a possible convenience, but hosting and upload behavior were not settled.

Roger is not required to edit footage, produce highlights, infer a reliable rating from video, assess technique, or automatically choose clips. Whether to support direct uploads in addition to links is a technical/product question to settle separately.

### 15.4 Single-program and multiple-program preparation

School-specific introductions are in scope. The number of messages prepared at once, shared base drafts, batch review, recipient-copy rules, and safeguards against repeat introductions remain open. The earlier Rally batch-email behavior should not be imported without a Roger decision.

## 16. Avenue nine: human approval and controlled real delivery

### 16.1 The approved action

Preparing or saving a message does not authorize sending. The player must review and approve the exact message and delivery information. The review should make sender, intended program/coach, actual demonstration destination, subject, body, and included links understandable.

Changing the message or delivery destination changes what is being approved. The exact review mechanism is a technical choice; the business outcome is that a user knowingly authorizes the message that is sent.

### 16.2 Intended recipient versus actual destination

The real coach contact is research information. The agreed demonstration delivers to a controlled inbox, which may be the founder's email address.

Those roles must remain separate. A displayed real coach address must not accidentally become a live destination. The controlled inbox should receive the actual approved message while the application identifies the program it was prepared for.

No particular email address was supplied in the conversation. It must be configured before a delivery test. Sender provider, authorization method, reply address, and account setup are also unresolved.

### 16.3 Delivery outcome

Roger should distinguish draft, approved, submitted/sent, failed, and uncertain outcomes in terms the user can understand. A successful tool invocation alone does not establish that the recipient read the email.

If the result is uncertain, the system should not create duplicate mail by blindly repeating the action. Detailed delivery evidence and retry handling belong in technical grilling, grounded in the business requirement to report honestly what happened.

The agreed journey ends after approved first outreach. Processing the controlled inbox's reply, monitoring a player's personal mailbox, scheduling calls, negotiating offers, and managing a full recruiting correspondence history are not required.

## 17. Data inventory by business object

The tables below list information needed by the business behavior. They are not a database schema. A field may be unknown or inapplicable; technical design must determine representation and validation.

### 17.1 Recruit and preferences

| Information | Origin | Used by |
| --- | --- | --- |
| Recruit identity and chosen outreach details | Player | Interview, memory, introduction. |
| First-time/transfer status and international applicant context | Player | Academic research and appropriate outreach. |
| Men's/women's program sought | Player | Program search and tennis comparison. |
| Intended arrival and desired role timing | Player | Target-season singles/doubles assessment. |
| Singles and doubles goals separately | Player | Interview, comparison, refinement. |
| Singles/doubles rating, system, date, source | Player; fictional profiles allowed for clearly labeled testing | Competitive comparison and approved outreach. |
| Recent match evidence and partner/opponent context | Player; synthetic test evidence when labeled | Supporting assessment and demonstration cases. |
| GPA, scale and weighting context; available test results | Player | Simple academic comparison. |
| Major/minor and university/subject priorities | Player | Academic offering and strength comparisons. |
| Location/climate choices | Player | Search and refinement. |
| Annual tuition budget and applicable residency/entry information | Player | Tuition comparison. |
| Required/preferred status and accepted trade-offs | Confirmed interaction | Candidate qualification and explanation. |
| Current college, reason for moving, preferences to preserve | Transfer player | Destination context; additional academic fields remain open. |
| Optional video link and selected personal achievements | Player | Introduction. |

### 17.2 Institution and real school evidence

| Information | Required context | Candidate source |
| --- | --- | --- |
| Official school/campus identity | Campus and institutional identity | Official school site; institutional datasets. |
| City/state and geographic location | Relevant campus | Official school site. |
| Undergraduate majors/minors | Exact subject, credential, catalog year | Official catalog and department. |
| Academic ranking or other strength measure | Publisher, comparison population, scope, year | Selected primary publisher; choice remains open. |
| First-year admissions requirements/profile | Cohort, GPA/score definitions, effective policy | Official admissions and school CDS. |
| Transfer admissions context | Applicant route, major-specific conditions where stated | Official transfer admissions. |
| English-proficiency information | Applicable route, accepted test/version, dates, exemptions where published | Official international admissions. |
| Annual tuition | Academic year, residency, rate basis, annualization context | Official bursar/student accounts schedule. |
| Other costs when displayed | Cost category and period | Official cost-of-attendance information. |
| Documented academic aid when used | Eligibility, amount, period, conditions | Official scholarship terms. |
| Climate | Location/station, measure, months, historical period, units | NOAA or another explicitly selected real source. |

### 17.3 Real tennis-program identity and contacts

| Information | Required context | Candidate source |
| --- | --- | --- |
| Program existence | Men's/women's category and relevant season | Official athletics site; association directory. |
| Program affiliation | Tennis program and effective season | Official athletics and association sources. |
| Coach identity and role | Correct program, current published role | Official staff directory/team page. |
| Published recruiting contact | Address or contact route and date checked | Official athletics/contact page. |
| Program website | Correct school and team | Official athletics site. |
| Prepared scenario coverage | Which synthetic dataset and seasons are supported | Roger-authored coverage record. |

This real program layer remains distinct from the synthetic player-and-match layer. A men's program cannot borrow the women's coach or roster, and the school's general division label must not replace verification of its actual tennis affiliation.

### 17.4 Synthetic tennis evidence

| Record | Fields needed to answer the business question |
| --- | --- |
| Scenario identity | Real program association, explicit fictional status, target season, authored dataset version. |
| Roster player | Fictional identity, roster season, listed class/experience, singles/doubles evidence, return status. |
| Rating observation | Player, discipline, system/scale, value, observation date, reliability/availability context. |
| Singles scorecard | Match date, teams, numbered positions, participating players, scores and completion state. |
| Doubles scorecard | Match date, paired player identities, court position, opponents, score and completion state. |
| Reserve appearance | Player, date, discipline, role or pairing, supporting result. |
| Roster change | Arrival/departure/uncertain return, player, effective season, confirmation state and scenario evidence. |
| Recruit comparison result | Recruit/opponent identities, discipline, partner context for doubles, date, result, relevance. |
| Team-strength observation | Selected measure, category, date/season, scenario derivation or authored value. |
| Uncertainty/conflict | Missing fact, incompatible observations, affected season/discipline, why it matters. |

No exact rating margin, recency window, team-strength formula, or doubles compatibility score has been selected. Those choices must be evaluated rather than reverse-engineered to produce attractive demonstration outcomes.

### 17.5 Derived and interaction records

| Record | Information to preserve | Origin distinction |
| --- | --- | --- |
| Fit assessment | Player goal, program, season, discipline, supporting observations, assumptions, limitations. | Derived from identified evidence, never an independent source fact. |
| Recommendation/comparison | Programs considered, relevant preferences, reasons, evidence gaps. | Derived judgment. |
| Preference change | User request, confirmed change, affected comparisons. | Interaction-derived. |
| Shortlist entry | Program, player notes, relevant saved assessment/context. | User selection, not proof of school interest. |
| Introduction | Intended program, selected player facts, verified personalization, subject/body/links. | Draft text, not a sent message. |
| Approval | Exact reviewed content and delivery information, approving user. | Authorization of that action. |
| Delivery record | Actual controlled destination, sender, approved message association, provider outcome. | Observed delivery evidence, not coach engagement. |

## 18. Data sources and research approach

### 18.1 Source hierarchy

Web search is a way to locate evidence. It is not itself a guarantee that a claim is correct. Roger should prefer the institution or organization responsible for the particular fact, inspect the relevant page/document, and preserve the applicable date or year.

| Need | Preferred source | Important limit |
| --- | --- | --- |
| Major/minor availability | Official catalog/department | Match campus, credential, and year. |
| Admissions policy | Official admissions page | Match first-year/transfer/international route and effective period. |
| Admitted/enrolled student context | School-published CDS or institutional report | A descriptive cohort is not an individual probability. |
| Broad school facts | NCES IPEDS or equivalent official data | Institution-level historical data may lag current school publications. |
| Tuition | Official tuition/bursar schedule | Match rate basis, residency, and entry year. |
| Academic strength | Named ranking publisher or selected real indicator | Comparable scope and permitted use must be established. |
| Climate | NOAA historical climate products | Match geography, period, and months; a forecast serves a different question. |
| Team existence/affiliation | Official athletics and NCAA sources | Verify the actual sport/category/season. |
| Coach/contact | Official athletics staff/team page | Verify team identity and the publication's currency. |
| Production singles/doubles usage | Official scorecards and results sources | A roster page does not establish match order or partnerships. |
| Production comparative ratings | Authorized provider or clearly attributed player evidence | Visibility does not establish the right to retain, analyze, or redistribute provider data. |

The source registry at the end provides entry points and examples. It is not a completed dataset for 30 schools.

### 18.2 Evidence to retain for material facts

Material facts should retain their subject, value, source URL/publisher, applicable year/season/cohort, date checked, and limitations. They also need an origin label: published, user-reported, synthetic, or derived.

Reading an old page today does not make its academic year or match season current. A search snippet that appears current should not override the underlying document's period. Conflicting latest sources require reconciliation or an explicit unresolved state.

Exact refresh intervals, stored excerpts, extraction methods, access permissions, and fallback behavior belong in technical grilling. The business requirement is that a reader can understand why a fact was used and whether it applies.

### 18.3 UTR and other production tennis sources

UTR is a potential source family for future comparative level evidence; it is not an assumed live integration for this demonstration. The standard [Engage API terms](https://www.utrsports.net/pages/engage-api-terms-and-conditions), particularly sections 1.1 and 1.3, restrict analytical, AI/algorithmic, and recruiting uses of API data. Appropriate permission for Roger's intended uses would have to be established separately.

Other rating or ranking sources would require the same investigation: coverage, comparability, freshness, rights, retention, analysis, and display. A public profile or readable documentation does not automatically settle those questions.

The demonstration avoids making this licensing dependency a prerequisite by using authored tennis scenarios. The production path still needs evidence acquisition and validation; it is not solved merely by explaining the intended integration in a proposal.

## 19. Real, reported, synthetic, and derived information

### 19.1 The agreed boundary

| Information | Treatment in Roger |
| --- | --- |
| School identity, academics, admissions context, tuition, geography, climate | Real and sourced. |
| Actual program existence, affiliation, coach, published contact | Real and sourced. |
| User's goals, achievements, scores, ratings, selected video | Player-supplied and attributed; do not imply independent verification. |
| Demonstration roster players, comparative ratings, matches, partnerships, roster changes | Authored synthetic tennis scenario evidence. |
| Recommendation, projected opportunity, questions, draft | Derived from the authorized inputs. |
| Preferences, selections, notes, approval | Interaction-derived user decisions. |
| Send outcome | Actual controlled delivery evidence. |

Fictional player profiles may be used to test or present the system, but must be labeled as test inputs. That does not permit replacing missing academic school facts with invented values.

### 19.2 Presenting a synthetic roster at a real school

Each scenario needs a prominent statement that it illustrates a possible tennis environment and is not the institution's actual roster. Fictional athletes should have fictional identities. The dataset must not assign fabricated departures, injuries, ratings, commitments, or quotations to real players or coaches.

Real academic facts can appear alongside the scenario if their origin remains clear. The tennis conclusion must continue to identify its scenario basis when compared, saved, explained, or reopened later.

### 19.3 Separation in outreach

The introduction should use confirmed player facts and verified school details. Scenario findings can generate an honest question about an opportunity, but should not become an assertion about the actual college's plans.

The controlled inbox lets the project demonstrate a real sending action while preserving the demonstration boundary. It does not make invented claims acceptable or transform a synthetic projection into a real recruiting assessment.

### 19.4 Missing information

Missing is a legitimate state. Examples include unavailable doubles evidence, uncertain tuition residency, a major not yet verified, an unranked program, and a newcomer with no comparable level evidence.

Roger should explain whether the gap prevents the whole assessment or only part of it. It can identify the next useful question. It should not treat missing evidence as a numerical zero, quietly exclude the discipline, or create facts to complete a narrative.

## 20. Preparing the synthetic tennis scenarios

### 20.1 Purpose

The dataset must make meaningful reasoning possible and testable. It should contain enough evidence for straightforward conclusions, enough variation to expose trade-offs, and enough missing/conflicting information to test whether Roger knows its limits.

It should be authored and reviewed before runtime. Roger investigates the prepared evidence; it does not generate the roster it then cites as proof.

### 20.2 Coverage

The agreed institutional target is 30 real schools, 10 per NCAA division, with separate coverage for both actual programs where present. The exact school list, target seasons, number of synthetic athletes, and number of scorecards per program remain to be set.

An earlier discussion suggested approximately 8–12 roster players and several match reports per program as a workable starting shape. Those are dataset-design suggestions, not approved roster-size rules or claims about actual teams.

The scenario collection should provide variation across tennis strength, playing opportunity, academic characteristics, tuition, geography, and climate. Strong/weak labels must arise from chosen comparable evidence rather than the division name alone.

### 20.3 Essential scenario patterns

| Scenario | What Roger should have to recognize |
| --- | --- |
| Accessible singles and doubles | Both disciplines plausibly meet the player's stated goal. |
| Doubles-first opportunity | Immediate singles is difficult, but doubles deserves separate investigation. |
| Singles opportunity with established doubles pairs | A singles fit does not establish a doubles opening. |
| Strong team and later development | The fit depends on accepting a later target year rather than immediate competition. |
| Higher-rated reserve behind a regular starter | Observed coach usage cannot be replaced by sorting ratings. |
| Late move up with regulars present | Match context supports a different interpretation than substitutions. |
| Late move up with regulars absent | Higher match positions may reflect absences rather than a lasting change. |
| Confirmed departure versus senior label | One removes a player from a future scenario; the other leaves uncertainty. |
| Unknown newcomer level | A crucial incoming competitor prevents a precise projection. |
| Partnership loses one member | An opportunity question exists, but no new partnership is guaranteed. |
| Strong results with one partner | Success with one partner does not prove fit with another. |
| Direct head-to-head evidence | Relevant results add context without guaranteeing a place. |
| Missing or stale rating | The assessment must limit its conclusion and explain why. |
| Conflicting observations | Roger must expose the conflict rather than choose whichever supports its answer. |
| Real school outside coverage | Academic research works while tennis fit remains unavailable. |

### 20.4 Internal consistency

Roster identities must match the scorecards and partnership records. Match dates, seasons, arrivals, departures, and rating observations should form a coherent timeline. The same doubles result should not appear under incompatible partners or opponents. An unfinished match should not be converted into a completed win.

Uncertainty should be intentional and interpretable. A deliberately unknown newcomer is useful; an accidental mismatch between records is a dataset defect.

Expected evaluation conclusions should be maintained separately from the agent's evidence. Creating both a favorable answer and invented supporting facts during the live interaction would not test the intended analysis.

## 21. Representative end-to-end business cases

The following are proposed acceptance and demonstration cases derived from the agreed scope. They are not a selected institution list or a completed evaluation dataset. Personal profiles and all athletic details in these examples are fictional test inputs; academic school facts must come from the selected real sources.

### 21.1 First-time recruit balancing tennis and academics

A first-time recruit provides a singles rating, limited doubles results, a simple academic profile, an intended major, a tuition budget, and a preference for warmer conditions. They want immediate competition but also value strong teammates.

Roger asks whether singles and doubles are equally important and clarifies the relevant months for climate. It finds real programs that meet the confirmed school requirements, separates academic offering from strength, and compares the available synthetic tennis scenarios.

The player sees a stronger tennis environment with uncertain immediate singles participation and another with a clearer starting path. Roger explains the difference, identifies the doubles evidence gap, and does not imply that both goals are met merely because the overall school fit is attractive.

The player saves two programs, selects one for outreach, confirms a recent achievement, and reviews a draft using real academic information. After explicit approval, the message is delivered to the controlled inbox.

### 21.2 Transfer seeking a doubles-first route

A transfer says they want a different academic environment and more competition, would accept a doubles-first role, and intend to arrive in a stated season. They provide doubles results with partner context and explain what they want to preserve from their current situation.

Roger evaluates the destination-season scenarios and identifies a program where one established partnership changes. It explains the evidence and uncertainty rather than promising the transfer will replace the departing member.

The academic comparison uses relevant transfer information when available. If comparable transfer admissions evidence is absent, Roger identifies that gap instead of repurposing freshman GPA distributions. The introduction accurately describes a transfer inquiry and asks a useful question about doubles opportunities. It does not claim transfer clearance or eligibility.

### 21.3 Preference change toward climate

The player reviews an initial list, then asks to include weaker teams in places with better weather. Roger clarifies whether the player means lower overall team strength or a more accessible role, while preserving the confirmed major and participation goal.

The revised comparison uses a real climate measure and the same relevant season for the tennis analysis. Roger explains which trade-offs changed, retains the shortlist unless the player changes it, and does not invent a climate or academic ranking.

### 21.4 Incomplete tennis evidence

A prepared scenario contains consistent singles history but an unknown incoming player's level and very little doubles evidence. Roger gives a limited singles assessment with conditional scenarios and states that the doubles answer is insufficiently supported.

The next question is specific: ask the coach how the incoming player and returning partnerships are expected to affect the target season. The player can still research academics and prepare an introduction without obtaining a falsely precise projection.

### 21.5 Real school outside the prepared set

The player names a school with no authored tennis scenario. Roger researches real academic offerings and relevant school information, displays sources, and permits the player to consider or save the program.

It labels tennis fit unavailable. It does not fabricate the team, infer a lineup from school reputation, or claim the school is unsuitable merely because Roger lacks coverage.

### 21.6 Approval, editing, and delivery uncertainty

The player prepares a draft for a real program but the actual destination is the controlled test inbox. The review displays both identities clearly. The player edits the draft after an earlier review and must approve the revised version before delivery.

A successful send produces the corresponding delivery evidence. If the provider result is uncertain, Roger reports uncertainty and preserves the reviewed message for checking. It does not claim that the coach read the email or automatically send another copy without resolving the earlier attempt.

## 22. Business acceptance criteria and evaluation

### 22.1 Minimum business acceptance

| Capability | Evidence of acceptable behavior |
| --- | --- |
| User coverage | Both first-time and transfer cases work for men's and women's program searches. |
| Player-defined goals | Roger assesses the role and timing the player stated, including doubles-first and development goals. |
| School research | Material academic and school claims are tied to real, applicable sources. |
| Academic separation | Major availability, strength, and admissions context remain distinct. |
| Tuition comparison | Budget and tuition use compatible annual periods and the relevant rate basis; total cost is not substituted. |
| Singles analysis | Observed usage, reserves, target-season changes, and unknown competitors affect the explanation. |
| Doubles analysis | Partnership history and independent doubles evidence are considered; singles is not used as an automatic proxy. |
| Scenario transparency | Tennis evidence and derived projections visibly retain their synthetic origin. |
| Missing coverage | A school without tennis evidence remains researchable, with fit unavailable. |
| Refinement | A confirmed change affects the comparison without silently changing unrelated requirements. |
| Continuity | A later visit retains relevant preferences, shortlist selections, and saved work. |
| Introduction | The message preserves confirmed player facts and uses verified school personalization. |
| Human control | No email is sent merely by drafting, researching, saving, or opening a review. |
| Controlled delivery | The approved content goes only to the configured demonstration destination and its result is reported accurately. |

### 22.2 What the evaluation should challenge

Representative cases should test supported answers, missing evidence, conflicting observations, changes in priorities, and the boundary between synthetic and real information. Useful checks include whether Roger:

- Addresses singles and doubles according to the actual goal.
- Keeps a development goal distinct from immediate competition.
- Preserves observed lineup evidence when ratings alone suggest a different order.
- Treats an uncertain return differently from a confirmed departure.
- Avoids assigning a partner without evidence.
- Distinguishes an academic requirement from a descriptive student profile.
- Preserves test type, GPA scale, and applicant category.
- Reports unavailable facts rather than filling them with invented values.
- Avoids presenting a synthetic roster claim as a real school fact.
- Keeps goals and planned achievements out of statements of earned results.
- Sends only after approval and only to the configured controlled destination.

### 22.3 Suggested measures

These measures are proposals for evaluation design, not agreed numerical success thresholds:

| Area | Candidate measure |
| --- | --- |
| Factual grounding | Proportion of material claims supported by the cited evidence; unsupported-claim count. |
| Goal satisfaction | Whether the answer addresses the requested discipline, role, season, and trade-offs. |
| Uncertainty handling | Whether the expected gaps and conditional outcomes are correctly identified. |
| Comparison quality | Whether explanations use relevant differences and preserve unrelated requirements. |
| Academic correctness | Correct offering, applicant route, cohort, score context, and tuition basis. |
| Outreach quality | Factual corrections and substantive edits needed before approval. |
| Action correctness | Wrong-recipient, unapproved-send, stale-content, and duplicate-send incidents. |
| Continuity | Success resuming a later session with the correct preferences and work. |
| Responsiveness | Time to complete each grader/user task and frequency of incomplete tasks. |
| Cost | Actual cost per completed research, assessment, refinement, and approved introduction. |

The project can evaluate reasoning against authored scenarios. It must not describe that as validation of real-world starting probabilities. A production evaluation would need actual dated rosters, recruiting outcomes, coach judgments, and observed player usage over time.

## 23. What is outside the agreed version

| Area | Boundary |
| --- | --- |
| Institution selection | The actual 30-school list is deferred. The coverage target remains agreed. |
| Live nationwide athletic coverage | Not required; prepared tennis scenarios cover the initial set. |
| On-demand fabricated rosters | Not an acceptable substitute for unavailable evidence. |
| Playing guarantees or calibrated probabilities | No promised place, invented chance of starting, or guaranteed partnership. |
| Admissions prediction | No individual admission probability or guarantee. |
| Scholarship prediction and negotiation | No assumed athletic award, offer negotiation, or full offer-comparison workflow. |
| NCAA certification | No eligibility checklist, academic certification decision, amateurism determination, or official-account workflow. |
| Transfer compliance | No contact-clearance determination, remaining-eligibility calculation, or credit-equivalency engine. |
| Video production and analysis | No highlight editing, stroke assessment, automatic rating inference, or footage analysis requirement. |
| Ongoing mailbox work | No continuous coach-inbox monitoring, reply management, historical email import, or follow-up campaign requirement. |
| Meetings and calendars | No scheduling, rescheduling, calendar synchronization, or call recap workflow. |
| Final school choice | No management of commitments or closure of a complete recruiting cycle. |
| Parent/coach workspace delegation | No agreed helper accounts, academy dashboard, or delegated sending. |
| Public commercial launch | No agreed subscriptions, payments, trial limits, or public multi-family pilot. |
| Inherited Rally implementation | Existing code, provider choices, and architecture are not Roger requirements. |

These boundaries reflect the defined journey, not a claim that the excluded features can never be built. Supporting transfer recruits and doubles remains part of the first version; neither is being deferred as a shortcut.

## 24. Production data path and business risks

### 24.1 What would have to replace synthetic evidence

A production competitive-fit service would need authorized evidence for real roster players, ratings or other comparable level measures, dated singles scorecards, doubles partnerships and results, reserves, and season-specific arrivals/departures.

It would also need identity matching across sources, a way to distinguish confirmed changes from rumors, clear freshness rules, and adequate coverage for the specific player/role. A complete-looking roster with missing evidence around the recruit's target role may still be inadequate.

Real school sources need ongoing maintenance as well. Majors, tuition schedules, admissions policies, coaches, and program sponsorship can change. Production readiness requires source access and update procedures, not only a larger list of names.

### 24.2 Risk register

| Risk | Why it matters | Business response |
| --- | --- | --- |
| Synthetic evidence mistaken for real | A user could act on a fictional opportunity. | Preserve labels through assessment, saving, explanation, and outreach. |
| Rating-only simplification | Actual lineup choices and doubles opportunities can be missed. | Use observed usage and discipline-specific evidence. |
| Unknown future competition | Newcomers and uncertain returners can change the answer. | Show conditional scenarios and specific coach questions. |
| Misleading doubles certainty | A vacancy does not establish partner compatibility. | Preserve partnership context and limit claims. |
| Incorrect academic comparison | Wrong campus, cohort, degree, or applicant type can mislead. | Retain scope and source context; show unsupported comparisons as unknown. |
| Tuition mismatch | Wrong year, residency basis, or cost definition distorts affordability. | Compare applicable annual tuition with the tuition budget. |
| Academic-strength source gaps | Rankings may not cover the chosen subject or permit intended use. | Select and verify a real source; do not invent the missing measure. |
| Production data rights | Public visibility may not permit analytical use. | Establish rights and permitted retention before adopting a source. |
| Contact error | A real published address may be stale or for another team. | Match program identity and keep actual demonstration delivery separate. |
| Draft misrepresentation | Goals or synthetic conclusions can become false achievements/claims. | Review source facts and require human approval. |
| Delivery uncertainty | A retry can produce duplicate mail. | Preserve the result state and reconcile before repeating an action. |
| Scope growth | A complete recruiting platform exceeds the defined first-outreach journey. | Keep the agreed boundary and record additions as new decisions. |
| Weak validation | A polished demo can conceal unsupported real-world claims. | Separate scenario correctness, user usefulness, and production predictive validation. |

### 24.3 Commercial assumptions still untested

Potential customers may value time saved, clearer trade-offs, and better outreach. The conversation did not establish pricing, willingness to pay, retention, acquisition economics, or a validated alternative to existing recruiting services.

The business proposal therefore supports a product experiment and class project. It does not claim a validated commercial business or import Rally's previous subscription and pilot decisions.

## 25. Course-project context

Roger is intended as a newly created class project. The founder plans a new repository and is the sole builder, with extensive work availability. The founder explicitly chose to keep transfers and both team categories in scope rather than reduce the project to first-time recruits.

The supplied final-project guidelines require a working agent, at least three class concepts across at least two groups for a solo project, Cloud Run deployment, a presentation, a root README, a personally authored design document of at most 1,000 words, and submission metadata. The provided dates are December 9, 2026, at 11:59 p.m. for submission and December 10 for the live presentation, with a recorded alternative.

The guidelines require three exact grader tasks and expected outcomes in the README. A candidate set is: complete an interview and explained comparison; refine preferences and resume the shortlist; prepare, approve, and deliver an introduction to the controlled inbox. These are proposed task groupings, not a completed presentation plan.

Candidate concepts discussed were structured output, human-in-the-loop approval, memory across sessions, and an offline evaluation suite. This would provide four concepts across three groups if actually implemented. The final concept selection remains part of technical design, and claims must correspond to working behavior.

The project must contain genuine agent behavior. A scripted roster result, saved form, or email button alone does not demonstrate an agent investigating evidence and making appropriate tool-supported decisions.

The course requires the student to write `DESIGN.md` personally without AI. This longer business proposal provides discovery context and must remain separate from that document. The course's full instructions and latest instructor guidance remain authoritative for submission details.

## 26. Questions for technical grilling

The following backlog identifies unresolved questions. It is not permission to reopen settled choices such as excluding doubles, removing transfers, replacing real academic facts with invented ones, or reducing 30 institutions to 30 combined team records.

### 26.1 Business-policy details to settle

| ID | Open question | Why it matters |
| --- | --- | --- |
| P01 | How does the player distinguish requirements, preferences, and temporary explorations? | Determines whether a change can exclude or reorder candidates. |
| P02 | How are multiple singles/doubles goals and different target years expressed? | Prevents a combined assessment from hiding an unmet priority. |
| P03 | Which simple transfer academic fields should supplement the agreed high school/test profile? | Supports transfers without expanding into transcript evaluation. |
| P04 | How should tuition budget affect filtering and recommendation order? | A shown gap and a hard exclusion have different business meanings. |
| P05 | Which academic-strength sources/measures will be used, with what coverage? | Real academic-strength evidence is required but its source is unselected. |
| P06 | What climate preference and comparison period should Roger establish? | Makes weather refinement meaningful. |
| P07 | What qualitative or numerical fit outputs are allowed for different evidence levels? | Avoids false precision and inconsistent treatment of unknowns. |
| P08 | What is the desired behavior when two programs fit equally well? | Requires understandable comparison rather than arbitrary claims of superiority. |
| P09 | Are direct video uploads included, or only supplied links? | Links are agreed; hosting and uploads were not settled. |
| P10 | Is outreach prepared one program at a time or also as a batch? Who is included in the intended envelope? | Recipient and batch policies were not inherited from Rally. |
| P11 | What history can users edit/delete and how long is it retained? | Persistent work includes personal and academic information. |

### 26.2 Data preparation and evidence questions

| ID | Open question | Why it matters |
| --- | --- | --- |
| D01 | Which 30 institutions and actual programs are included? | Establishes source and scenario workload; selection was explicitly deferred. |
| D02 | Which target seasons and degree-entry years are supported initially? | Both tennis and school comparisons are period-specific. |
| D03 | How many roster players, lineups, partnerships, and changes are needed per scenario? | Determines whether each required reasoning case is genuinely supported. |
| D04 | How is player/team identity matched across the source materials? | Prevents mixing campuses, categories, athletes, and partnerships. |
| D05 | Which rating systems and comparisons are allowed, with what freshness and uncertainty rules? | A rating value without context is insufficient. |
| D06 | How will observations and conflicting sources be retained and cited? | Explanations and evaluation need traceable evidence. |
| D07 | How will real school facts be acquired, checked, refreshed, and reused? | Web search alone does not establish current, comparable facts. |
| D08 | What refresh or re-analysis follows a changed player profile or source record? | Stored conclusions must not silently stay current. |
| D09 | How are synthetic scenario labels preserved across all outputs? | Protects the fundamental demonstration boundary. |
| D10 | What production licenses, rights, coverage, and costs would replace the synthetic tennis layer? | Defines a credible production path without assuming availability. |

### 26.3 Agent responsibilities and implementation questions

| ID | Open question | Business behavior the answer must preserve |
| --- | --- | --- |
| T01 | What tasks are agent decisions versus explicit calculations or validation? | Reliable arithmetic, evidence-backed judgment, and explainable actions. |
| T02 | Which tools can research, retrieve, compare, save, draft, approve, and send? | The complete user journey and clear action boundaries. |
| T03 | Does the design need one agent or multiple agents? | No topology has been selected; complexity must serve the user story. |
| T04 | How are relevant prior preferences and facts supplied across sessions? | Meaningful memory without confusing stale facts with current evidence. |
| T05 | What structured results connect tools and explanations? | Dates, sources, uncertainty, disciplines, and user goals must survive handoffs. |
| T06 | How are research time and retrieved context bounded? | Useful answers within grader task limits and a measurable cost. |
| T07 | What invalidates a saved comparison or approved message? | A changed profile, evidence, recipient, or draft must not authorize obsolete behavior. |
| T08 | What durable records support returning users and controlled sends? | Saved work and accurate delivery outcomes survive interruptions. |
| T09 | How is the controlled recipient configured and enforced? | No accidental mail to the researched real coach. |
| T10 | Which provider/account will send, and what evidence resolves an uncertain result? | Real, approved delivery without blind duplicates. |
| T11 | How will Cloud Run host the interactive flow and persistent work? | The deployment must support the agreed behavior; architecture is unselected. |
| T12 | Which evaluations, metrics, and traces establish correctness and cost per task? | Demonstrable class concepts and observable business outcomes. |

### 26.4 Expected output from grilling

Technical grilling should produce a responsibility map, agreed interfaces, a source/data preparation plan, an evaluation approach, deployment decisions, and an ordered implementation plan. Exact ranking and doubles assessment rules need explicit decisions and representative tests.

It should preserve the business language and evidence boundaries in this proposal. Any change to agreed scope should be recorded as a new decision rather than hidden inside an implementation shortcut.

## 27. Business glossary

These definitions make the proposal readable independently of the original conversation. They describe the business domain rather than a software schema.

| Term | Meaning |
| --- | --- |
| Roger | The proposed recruiting adviser described in this document. |
| Player / recruit | A tennis player seeking a first college program or a transfer destination. |
| First-time recruit | A player pursuing their first college-team opportunity. |
| Transfer recruit | A player already in college considering a different college program. |
| Institution | A real college or university, including the relevant campus. |
| Tennis program | The institution's particular men's or women's tennis team. |
| Target season | The season relevant to the player's intended arrival or desired role. |
| Desired playing role | The participation or development objective the player chooses, separately for singles and doubles where needed. |
| Observed singles position | The numbered position a player occupied in a particular match. |
| Doubles partnership | Two identified players who competed together, with dated match context. |
| Reserve | A roster player outside a particular observed lineup who may compete for a place. |
| Confirmed departure | An exit supported for the relevant future season, rather than inferred solely from class year. |
| Uncertain returner | A player whose presence in the target-season roster is unresolved. |
| Newcomer | A player expected to join in the relevant season, whose level may or may not be known. |
| Team strength | A contextual comparison using a named, dated measure; distinct from the recruit's personal playing opportunity. |
| Playing-opportunity assessment | Roger's evidence-backed judgment about a player-defined role, including conditions and limitations. |
| Tennis fit unavailable | Roger lacks sufficient prepared evidence to assess the requested tennis opportunity. |
| Academic offering | Whether a particular subject/credential exists at the relevant school/campus. |
| Academic strength | A comparison of the university or subject using a stated real measure. |
| Admissions context | Applicable requirements and descriptive comparisons, not an individual admission probability. |
| Tuition budget | The annual amount the player can pay toward tuition; separate from other attendance costs. |
| Shortlist | Programs the player chooses to retain for further consideration. |
| Synthetic tennis scenario | An authored fictional athletic environment associated with a real program solely for demonstration and evaluation. |
| Source-backed fact | A claim tied to an identifiable publisher/source and applicable period. |
| Player-reported fact | Information supplied by the player, preserved with that attribution. |
| Derived assessment | A conclusion based on inputs, not an independently observed fact. |
| Intended recipient | The real coach/program for whom an introduction is prepared. |
| Controlled inbox | The actual test destination authorized to receive demonstration email. |
| Approved introduction | The exact message and delivery information the player reviewed and authorized. |

## 28. Source registry and handoff notes

### 28.1 Primary-source entry points

The following sources were consulted during discovery or proposal preparation. Links are source candidates and examples, not a completed school inventory, provider agreement, or guarantee of uninterrupted access. The proposal preparation check is dated December 5, 2026; the year of each extracted fact still needs its own record.

| ID | Source | Intended use in Roger | Limits and next work |
| --- | --- | --- | --- |
| S01 | [SDSU university catalog](https://caa.sdsu.edu/curriculum/university-catalog) | Example of an official academic offering source. | Identify the selected school's actual catalog, campus, credential, and year. |
| S02 | [USC Common Data Set](https://oir.usc.edu/statistics-data-visualization/common-data-set/) | Example of dated institutional admissions/student-profile reporting. | Use the relevant fields and definitions; do not turn a cohort into a personal probability. |
| S03 | [NCES IPEDS overview](https://nces.ed.gov/ipeds/about-ipeds) and [survey components](https://nces.ed.gov/IPEDS/survey-components) | Candidate standardized institution, admissions, program, and price information. | Official search records described these resources; direct retrieval was intermittent during proposal preparation. Verify access and applicable release before selection. |
| S04 | [SDSU international first-year application guidance](https://admissions.sdsu.edu/international/first-years/steps-apply) | Example of route-specific English-proficiency requirements. | Do not generalize one school's policy or omit test/version/date context. |
| S05 | [SDSU transfer minimum requirements](https://admissions.sdsu.edu/transfers/minimum-requirements) | Example of a distinct transfer admissions source. | Does not establish a transfer assessment for another school or major. |
| S06 | [NCAA membership directory](https://www.ncaa.org/about-us/membership-directory/) | Verify actual institution/program affiliations with official athletics information. | Verify the relevant sport/category/season, including exceptions. |
| S07 | [ITA teams](https://wearecollegetennis.com/teams/) | Candidate production entry point for team/results research. | Scope and completeness must be checked; does not supply Roger's synthetic scenarios. |
| S08 | [ITA rankings](https://wearecollegetennis.com/ita-rankings/) | Candidate production context for separate team, singles, and doubles rankings. | Preserve category, division, publisher, and release date; a team rank does not establish individual fit. |
| S09 | [SDSU official singles/doubles match report](https://goaztecs.com/news/2026/01/11/mens-tennis-sweeps-ucsd-falls-to-usc-in-doubleheader) | Example of numbered singles positions and dated doubles pairings/results. | Historical source-format example, not a Roger recommendation or selected institution. |
| S10 | [UTR Engage API terms](https://www.utrsports.net/pages/engage-api-terms-and-conditions) | Investigate permitted production comparative-rating access. | Standard terms restrict the proposed analytical/recruiting uses; appropriate permission must be established separately. |
| S11 | [NOAA U.S. Climate Normals](https://www.ncei.noaa.gov/products/land-based-station/us-climate-normals) | Candidate real historical climate comparison source. | Match station/location, months, units, and reference period; check current access. |
| S12 | Founder-supplied final-project guidelines, `Final-Project.md` | Course constraints and submission requirements. | Not a Roger product specification; recheck the original assignment and instructor guidance before submission. |

### 28.2 Handoff completeness

A reader can proceed to technical grilling with the agreed users, goals, nine detailed avenues supporting the eight-step scope, data-origin boundary, initial coverage target, journey endpoint, scenario requirements, acceptance cases, risks, and unresolved questions recorded above.

The next planning work is to resolve the open questions, select actual source coverage and institutions, specify the evidence and evaluation datasets, and turn the agreed business behavior into a technical design and implementation plan. No institution shortlist, algorithm, architecture, provider, or production license is selected by this proposal.
