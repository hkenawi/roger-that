"""Run one complete generator–critic turn under a single shared deadline.

The SDK handles each agent loop; plain Python controls holistic revisions. Only
accepted substantive answers are published. Explicit profile/shortlist
tool mutations persist even if review fails, while operation ownership always
releases. Full SDK history is retained separately from visible chat messages."""

import re
import json
import time
import asyncio
import logging

from opentelemetry.trace import StatusCode
from agents import (
    Agent,
    Runner,
    RunConfig,
    RunResult,
)

from src.config.constants import RUNTIME
from src.observability.constants import TRACE
from src.observability.hooks import AgentTraceHooks
from src.memory.store import (
    SessionStore,
    PlayerSession,
)
from src.recruiting_data.models import RecruitingDataset
from src.memory.models import (
    ChatMessage,
    AssessmentSnapshot,
)
from src.agents.generator.tools import (
    TOOLS,
    RecruitingContext,
)
from src.agents.models import (
    TurnOutcome,
    CriticVerdict,
    AgentCandidate,
)
from src.observability.tracing import (
    trace_span,
    record_event,
    trace_session_key,
)
from src.recruiting_data.lookups import (
    ProgramSearch,
    ProgramCandidate,
    find_matching_programs,
)

LOGGER: logging.Logger = logging.getLogger(__name__)


class RecruitingTurnRunner:
    """Own configured agents and the small code-controlled review policy."""

    def __init__(
        self,
        generator: Agent[RecruitingContext],
        critic: Agent[None],
        fallback_critic: Agent[None] | None = None,
        analysis_seconds: float = RUNTIME.maximum_analysis_seconds,
    ) -> None:
        """Accept explicit model seams and enforce the 120-second maximum."""
        if not 0 < analysis_seconds <= RUNTIME.maximum_analysis_seconds:
            raise ValueError(RUNTIME.deadline_error)
        self.generator: Agent[RecruitingContext] = generator
        self.critic: Agent[None] = critic
        self.fallback_critic: Agent[None] | None = fallback_critic
        self.analysis_seconds: float = analysis_seconds

    def _validate_candidate(
        self,
        context: RecruitingContext,
        candidate: AgentCandidate,
    ) -> str | None:
        """Reject invented identities and deterministic hard-criterion violations."""
        claims_update: bool = (
            re.search(
                r"\bi(?:\s+have|['’]ve)?\s+(?:updated|saved|changed|set)\s+your\s+"
                r"(?:profile|preferences|(?:singles|doubles)\s+(?:UTR|rating)|UTR|budget|"
                r"major|location|residency|arrival\s+season|ranking\s+balance)\b",
                candidate.message,
                flags=re.IGNORECASE,
            )
            is not None
        )
        saved_update: bool = any(
            call.name == TOOLS.names.UPDATE_PROFILE and call.succeeded
            for call in context.tool_calls
        )
        if claims_update and not saved_update:
            return (
                "You claimed a profile update without a successful update_player_profile call. "
                "Save the user's explicit changes using that tool before acknowledging them. "
                "If the save fails, explain that it was not saved."
            )
        identifiers: set[str] = set(candidate.program_ids)
        if identifiers - context.retrieved_program_ids:
            return (
                "Use only program IDs actually retrieved through the tools this turn."
            )
        if candidate.kind == RUNTIME.answers.RECOMMENDATION:
            eligible: set[str] = set()
            ranked: list[ProgramCandidate] = []
            page: int = 0
            while True:
                matches: ProgramSearch = find_matching_programs(
                    context.dataset,
                    context.session.profile,
                    offset=page,
                )
                eligible.update(item.program_id for item in matches.programs)
                ranked.extend(matches.programs)
                if matches.next_offset is None:
                    break
                page = matches.next_offset
            if not identifiers:
                searched: bool = any(
                    call.name == TOOLS.names.FIND_PROGRAMS
                    and call.succeeded
                    and not call.arguments.get(RUNTIME.fields.SCHOOL_QUERY)
                    for call in context.tool_calls
                )
                if (
                    searched
                    and not eligible
                    and not context.session.profile.list_missing_interview_fields()
                ):
                    return None
                return "Use the discovery tool and explain its actual eligible results."
            if len(identifiers) > RUNTIME.recommendation_limit:
                return "Present at most five eligible program IDs, with more available on request."
            if identifiers - eligible:
                return "These IDs fail confirmed requirements or the interview is incomplete."
            selected: list[ProgramCandidate] = [
                item for item in ranked if item.program_id in identifiers
            ]
            if candidate.program_ids != [item.program_id for item in selected]:
                return "Return the selected program IDs in the tool's best-to-worst recommendation score order."
            warnings: list[str] = [
                f"{item.college}: {warning}"
                for item in selected
                for warning in item.athletic_fit.development_warnings
            ]
            if warnings:
                candidate.message += "\n\nDevelopment requirements:\n" + "\n".join(
                    warnings
                )
        return None

    async def run_turn(
        self,
        dataset: RecruitingDataset,
        store: SessionStore,
        session_id: str,
        query: str,
    ) -> TurnOutcome:
        """Publish one reviewed answer or explicit failure without leaking rejected candidates."""
        with store.own_operation(session_id) as session:
            context: RecruitingContext = RecruitingContext(dataset, store, session_id)
            session.messages.append(ChatMessage(role=RUNTIME.roles.USER, content=query))
            session.history.append({"role": RUNTIME.roles.USER.value, "content": query})
            outcome: TurnOutcome = TurnOutcome(
                message="The analysis could not complete. Please try again.",
                review_status=RUNTIME.review.FAILED,
            )
            with trace_span(
                TRACE.spans.TURN,
                {
                    TRACE.attributes.SESSION: trace_session_key(session_id),
                },
            ) as span:
                record_event(
                    TRACE.events.REQUEST_PREPARED,
                    {
                        TRACE.attributes.MESSAGE_COUNT: len(session.messages),
                        TRACE.attributes.CHARACTER_COUNT: len(query),
                    },
                )
                try:
                    async with asyncio.timeout(self.analysis_seconds):
                        outcome = await self._complete_turn(context, query, outcome)
                except TimeoutError:
                    span.set_status(StatusCode.ERROR)
                    record_event(
                        TRACE.events.TIMED_OUT,
                        {TRACE.attributes.STAGE: outcome.last_stage.value},
                    )
                    LOGGER.warning(
                        "Turn timed out stage=%s reviews=%d feedback_returns=%d tools=%d",
                        outcome.last_stage.value,
                        outcome.reviews,
                        outcome.feedback_returns,
                        len(context.tool_calls),
                    )
                    outcome.message = (
                        f"The analysis reached its time limit while {outcome.last_stage.value}. "
                        "Your saved profile and shortlist remain available. "
                        "Please retry this request; your saved profile does not need to be re-entered."
                    )
                    outcome.review_status = RUNTIME.review.TIMED_OUT
                    outcome.candidate = None
                except Exception as error:
                    span.set_status(StatusCode.ERROR)
                    record_event(
                        TRACE.events.FAILED,
                        {TRACE.attributes.ERROR_TYPE: type(error).__name__},
                    )
                    LOGGER.warning("Agent turn failed: %s", type(error).__name__)
                    outcome.candidate = None
                    outcome.review_status = RUNTIME.review.FAILED
                if outcome.review_status not in (
                    RUNTIME.review.PASSED,
                    RUNTIME.review.NOT_REQUIRED,
                ):
                    span.set_status(StatusCode.ERROR)
                span.set_attribute(TRACE.attributes.REVISIONS, outcome.feedback_returns)
                span.set_attribute(TRACE.attributes.STATUS, outcome.review_status.value)
                span.set_attribute(TRACE.attributes.REVIEWS, outcome.reviews)
                span.set_attribute(TRACE.attributes.TOOL_COUNT, len(context.tool_calls))
                outcome.tool_calls = context.tool_calls
                session.activity.extend(context.tool_calls)
                session.messages.append(
                    ChatMessage(
                        role=RUNTIME.roles.ASSISTANT,
                        content=outcome.message,
                        tool_calls=list(context.tool_calls),
                    )
                )
                record_event(TRACE.events.RESPONSE_PUBLISHED)
                return outcome

    async def _complete_turn(
        self,
        context: RecruitingContext,
        query: str,
        outcome: TurnOutcome,
    ) -> TurnOutcome:
        """Allow the initial candidate and at most three feedback-driven revisions."""
        session: PlayerSession = context.session
        normalized_query: str = " ".join(query.split()).rstrip("?").strip().casefold()
        if normalized_query == RUNTIME.dialogue.HASSAN_QUESTION:
            outcome.message = RUNTIME.dialogue.HASSAN_REPLY.value
            outcome.review_status = RUNTIME.review.NOT_REQUIRED
            session.history.append(
                {
                    "role": RUNTIME.roles.ASSISTANT.value,
                    "content": outcome.message,
                },
            )
            return outcome
        for iteration in range(RUNTIME.feedback_limit + 1):
            outcome.last_stage = RUNTIME.stages.GENERATING
            started: float = time.monotonic()
            with trace_span(
                TRACE.spans.GENERATE, {TRACE.attributes.ITERATION: iteration + 1}
            ):
                result: RunResult = await Runner.run(
                    self.generator,
                    session.history,
                    context=context,
                    max_turns=20,
                    hooks=AgentTraceHooks[RecruitingContext](),
                    run_config=RunConfig(
                        workflow_name=TRACE.generator_workflow,
                        group_id=trace_session_key(context.session_id),
                    ),
                )
                record_event(TRACE.events.CANDIDATE_GENERATED)
            LOGGER.info(
                "Generator completed iteration=%d seconds=%.2f tools=%d",
                iteration + 1,
                time.monotonic() - started,
                len(context.tool_calls),
            )
            outcome.last_stage = RUNTIME.stages.VALIDATING
            session.history = result.to_input_list()
            with trace_span(TRACE.spans.VALIDATE):
                candidate: AgentCandidate = AgentCandidate.model_validate(
                    result.final_output
                )
                feedback: str | None = self._validate_candidate(context, candidate)
                record_event(
                    TRACE.events.CANDIDATE_VALIDATED
                    if feedback is None
                    else TRACE.events.CANDIDATE_REJECTED,
                    {TRACE.attributes.VALIDATION_FEEDBACK: feedback}
                    if feedback
                    else None,
                )
            if feedback is None and (
                candidate.kind == RUNTIME.answers.INTERVIEW
                and not candidate.program_ids
            ):
                outcome.message = candidate.message
                outcome.candidate = candidate
                record_event(TRACE.events.CRITIC_SKIPPED)
                outcome.review_status = RUNTIME.review.NOT_REQUIRED
                return outcome
            if feedback is None:
                payload: str = json.dumps(
                    {
                        "query": query,
                        "conversation": [
                            {"role": message.role.value, "content": message.content}
                            for message in session.messages
                        ],
                        RUNTIME.fields.PROFILE: session.profile.model_dump(
                            mode=RUNTIME.serialization.JSON.value
                        ),
                        "candidate": candidate.model_dump(
                            mode=RUNTIME.serialization.JSON.value
                        ),
                        "tool_evidence": [
                            call.model_dump(mode=RUNTIME.serialization.JSON.value)
                            for call in context.tool_calls
                        ],
                    }
                )
                verdict: CriticVerdict | None = None
                reviewers: list[Agent[None]] = [self.critic]
                if self.fallback_critic is not None:
                    reviewers.append(self.fallback_critic)
                for reviewer in reviewers:
                    outcome.last_stage = RUNTIME.stages.REVIEWING
                    started = time.monotonic()
                    try:
                        with trace_span(
                            TRACE.spans.REVIEW,
                            {
                                TRACE.attributes.ITERATION: iteration + 1,
                                TRACE.attributes.ACTOR: reviewer.name,
                            },
                        ):
                            record_event(TRACE.events.CRITIC_STARTED)
                            if reviewer is not self.critic:
                                record_event(TRACE.events.CRITIC_FALLBACK)
                            review: RunResult = await Runner.run(
                                reviewer,
                                payload,
                                max_turns=1,
                                hooks=AgentTraceHooks[None](),
                                run_config=RunConfig(
                                    workflow_name=TRACE.critic_workflow,
                                    group_id=trace_session_key(context.session_id),
                                ),
                            )
                            verdict = CriticVerdict.model_validate(review.final_output)
                            record_event(
                                TRACE.events.CRITIC_PASSED
                                if verdict.sufficient
                                else TRACE.events.CRITIC_INSUFFICIENT,
                                {
                                    TRACE.attributes.SUFFICIENT: verdict.sufficient,
                                    TRACE.attributes.CRITIC_FEEDBACK: verdict.feedback,
                                },
                            )
                        outcome.reviews += 1
                        LOGGER.info(
                            "Reviewer completed iteration=%d seconds=%.2f sufficient=%s",
                            iteration + 1,
                            time.monotonic() - started,
                            verdict.sufficient,
                        )
                        break
                    except Exception as error:
                        record_event(
                            TRACE.events.CRITIC_FAILED,
                            {TRACE.attributes.ERROR_TYPE: type(error).__name__},
                        )
                        LOGGER.warning("Reviewer unavailable: %s", type(error).__name__)
                if verdict is None:
                    outcome.message = (
                        "The reviewer is unavailable, so I could not complete this answer. "
                        "Your saved information is retained. Please try again."
                    )
                    outcome.review_status = RUNTIME.review.UNAVAILABLE
                    return outcome
                if verdict.sufficient:
                    if candidate.kind == RUNTIME.answers.RECOMMENDATION:
                        matching_ids: list[str] = list(candidate.program_ids)
                        offset: int | None = 0
                        while offset is not None:
                            matching: ProgramSearch = find_matching_programs(
                                context.dataset,
                                session.profile,
                                offset=offset,
                            )
                            matching_ids.extend(
                                program.program_id for program in matching.programs
                            )
                            offset = matching.next_offset
                        for program_id in dict.fromkeys(matching_ids):
                            if program_id not in session.shortlist:
                                context.store.save_shortlist_entry(
                                    context.session_id,
                                    program_id,
                                    "",
                                )
                    outcome.message = candidate.message
                    outcome.candidate = candidate
                    outcome.review_status = RUNTIME.review.PASSED
                    session.assessments.append(
                        AssessmentSnapshot(
                            profile=session.profile.model_copy(deep=True),
                            answer=candidate.message,
                            program_ids=candidate.program_ids,
                            evidence=list(context.tool_calls),
                        )
                    )
                    if candidate.kind in (
                        RUNTIME.answers.RECOMMENDATION,
                        RUNTIME.answers.COMPARISON,
                    ):
                        session.analysis_stale = False
                    return outcome
                feedback = verdict.feedback
            if iteration == RUNTIME.feedback_limit:
                record_event(TRACE.events.REVISION_LIMIT)
                break
            record_event(TRACE.events.REVISION_REQUESTED)
            outcome.feedback_returns += 1
            session.history.append(
                {
                    "role": RUNTIME.roles.USER.value,
                    "content": (
                        "Internal review feedback on the candidate, not a new user request: "
                        f"{feedback} Revise to answer the original query."
                    ),
                }
            )
        outcome.review_status = RUNTIME.review.INSUFFICIENT
        outcome.message = (
            "I could not produce a sufficiently supported answer within the review limit. "
            "Your saved information remains available. Try narrowing the request."
        )
        return outcome
