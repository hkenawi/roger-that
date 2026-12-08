"""Run one complete generator–critic turn under a single shared deadline.

The SDK handles each agent loop; plain Python controls holistic revisions. Only
accepted substantive answers are published. Explicit profile/shortlist
tool mutations persist even if review fails, while operation ownership always
releases. Full SDK history is retained separately from visible chat messages."""

import json
import time
import asyncio
import logging

from opentelemetry import trace as telemetry
from agents import (
    Agent,
    trace,
    Runner,
    RunResult,
)

from src.config.constants import RUNTIME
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
from src.recruiting_data.lookups import (
    ProgramSearch,
    find_matching_programs,
)

LOGGER: logging.Logger = logging.getLogger(__name__)
TRACER: telemetry.Tracer = telemetry.get_tracer(__name__)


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
        identifiers: set[str] = set(candidate.program_ids)
        if identifiers - context.retrieved_program_ids:
            return (
                "Use only program IDs actually retrieved through the tools this turn."
            )
        if candidate.kind == RUNTIME.answers.RECOMMENDATION:
            eligible: set[str] = set()
            page: int = 0
            while True:
                matches: ProgramSearch = find_matching_programs(
                    context.dataset,
                    context.session.profile,
                    offset=page,
                )
                eligible.update(item.program_id for item in matches.programs)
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
            with (
                TRACER.start_as_current_span("roger.turn") as span,
                trace(
                    "Roger recruiting turn",
                    group_id=session_id,
                ),
            ):
                try:
                    async with asyncio.timeout(self.analysis_seconds):
                        outcome = await self._complete_turn(context, query, outcome)
                except TimeoutError:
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
                    LOGGER.warning("Agent turn failed: %s", type(error).__name__)
                    outcome.candidate = None
                    outcome.review_status = RUNTIME.review.FAILED
                span.set_attribute("roger.review_status", outcome.review_status.value)
                span.set_attribute("roger.reviews", outcome.reviews)
                span.set_attribute("roger.tool_calls", len(context.tool_calls))
            outcome.tool_calls = context.tool_calls
            session.activity.extend(context.tool_calls)
            session.messages.append(
                ChatMessage(
                    role=RUNTIME.roles.ASSISTANT,
                    content=outcome.message,
                    tool_calls=list(context.tool_calls),
                )
            )
            return outcome

    async def _complete_turn(
        self,
        context: RecruitingContext,
        query: str,
        outcome: TurnOutcome,
    ) -> TurnOutcome:
        """Allow the initial candidate and at most three feedback-driven revisions."""
        session: PlayerSession = context.session
        for iteration in range(RUNTIME.feedback_limit + 1):
            outcome.last_stage = RUNTIME.stages.GENERATING
            started: float = time.monotonic()
            result: RunResult = await Runner.run(
                self.generator,
                session.history,
                context=context,
                max_turns=20,
            )
            LOGGER.info(
                "Generator completed iteration=%d seconds=%.2f tools=%d",
                iteration + 1,
                time.monotonic() - started,
                len(context.tool_calls),
            )
            outcome.last_stage = RUNTIME.stages.VALIDATING
            session.history = result.to_input_list()
            candidate: AgentCandidate = AgentCandidate.model_validate(
                result.final_output
            )
            feedback: str | None = self._validate_candidate(context, candidate)
            if feedback is None and (
                candidate.kind == RUNTIME.answers.INTERVIEW
                and not candidate.program_ids
            ):
                outcome.message = candidate.message
                outcome.candidate = candidate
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
                        with TRACER.start_as_current_span("roger.review"):
                            review: RunResult = await Runner.run(
                                reviewer, payload, max_turns=1
                            )
                        verdict = CriticVerdict.model_validate(review.final_output)
                        outcome.reviews += 1
                        LOGGER.info(
                            "Reviewer completed iteration=%d seconds=%.2f sufficient=%s",
                            iteration + 1,
                            time.monotonic() - started,
                            verdict.sufficient,
                        )
                        break
                    except Exception as error:
                        LOGGER.warning("Reviewer unavailable: %s", type(error).__name__)
                if verdict is None:
                    outcome.message = (
                        "The reviewer is unavailable, so I could not complete this answer. "
                        "Your saved information is retained. Please try again."
                    )
                    outcome.review_status = RUNTIME.review.UNAVAILABLE
                    return outcome
                if verdict.sufficient:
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
                break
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
