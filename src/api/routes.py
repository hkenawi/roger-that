"""Serve validated session operations and completed chat turns over HTTP.

Every mutation participates in the same per-session ownership rule. Stable
program IDs are checked against the shared workbook before shortlist writes;
profile updates reuse the exact validation path used by the agent tools."""

from typing import cast
from fastapi import (
    Request,
    APIRouter,
    HTTPException,
)

from src.config.constants import RUNTIME
from src.agents.models import TurnOutcome
from src.memory.models import ChatMessage
from src.memory.store import PlayerSession
from src.agents.generator.tools import TOOLS
from src.observability.constants import TRACE
from src.memory.models import AssessmentSnapshot
from src.observability import (
    trace_span,
    record_event,
)
from src.observability.tracing import trace_session_key
from src.recruiting_data.lookups import ProgramComparison
from src.recruiting_data.lookups import compare_recruit_with_program
from src.recruiting_data.shortlist import calculate_shortlist_details
from src.api.models import (
    ChatRequest,
    SessionView,
    ChatResponse,
    ProfileUpdate,
    ShortlistUpdate,
    SavedProgramView,
    ApplicationResources,
)

ROUTER: APIRouter = APIRouter(prefix="/api/sessions")


def _read_resources(request: Request) -> ApplicationResources:
    """Resolve startup-owned dependencies from the trusted application object."""
    return cast(ApplicationResources, request.app.state.resources)


def _create_session_view(
    resources: ApplicationResources,
    session: PlayerSession,
) -> SessionView:
    """Serialize confirmed state and the original profile of the last assessment."""
    programs: list[ProgramComparison] = []
    if session.assessments:
        assessment: AssessmentSnapshot = session.assessments[-1]
        recorded: dict[str, ProgramComparison] = {}
        for call in assessment.evidence:
            if call.name == TOOLS.names.COMPARE_PROGRAM and call.succeeded:
                comparison: ProgramComparison = ProgramComparison.model_validate(
                    call.result
                )
                recorded[comparison.program.id] = comparison
        programs = [
            recorded[program_id]
            if program_id in recorded
            else compare_recruit_with_program(
                resources.dataset,
                assessment.profile,
                program_id,
            )
            for program_id in assessment.program_ids
        ]
    comparisons_by_id: dict[str, ProgramComparison] = {
        comparison.program.id: comparison for comparison in programs
    }
    shortlist: list[SavedProgramView] = []
    for entry in session.shortlist.values():
        comparison: ProgramComparison = (
            comparisons_by_id[entry.program_id]
            if entry.program_id in comparisons_by_id
            and comparisons_by_id[entry.program_id].temporary
            else compare_recruit_with_program(
                resources.dataset, session.profile, entry.program_id
            )
        )
        shortlist.append(
            SavedProgramView(
                program_id=entry.program_id,
                notes=entry.notes,
                comparison=comparison,
                details=calculate_shortlist_details(
                    resources.dataset, session.profile, entry.program_id, comparison
                ),
                college=resources.dataset.programs[entry.program_id].college,
                team=resources.dataset.programs[entry.program_id].team,
            )
        )
    shortlist.sort(
        key=lambda entry: (
            not entry.details.athletic_fit.eligible,
            -(
                entry.details.recommendation.score
                if entry.details.recommendation.score is not None
                else -1
            ),
            entry.college.casefold(),
            entry.team,
        )
    )
    return SessionView(
        id=session.id,
        profile=session.profile,
        messages=session.messages,
        activity=session.activity,
        programs=programs,
        analysis_stale=session.analysis_stale,
        busy=session.busy,
        shortlist=shortlist,
    )


@ROUTER.post("", response_model=SessionView, status_code=201)
async def create_session(request: Request) -> SessionView:
    """Start a new anonymous session without login or automatic expiry."""
    resources: ApplicationResources = _read_resources(request)
    return _create_session_view(resources, resources.store.create_session())


@ROUTER.get("/{session_id}", response_model=SessionView)
async def restore_session(session_id: str, request: Request) -> SessionView:
    """Restore memory retained by this process, or report a lost session."""
    with trace_span(
        TRACE.spans.SESSION_RESTORE,
        {TRACE.attributes.SESSION: trace_session_key(session_id)},
    ):
        resources: ApplicationResources = _read_resources(request)
        session: PlayerSession = resources.store.read_session(session_id)
        record_event(TRACE.events.SESSION_RESTORED)
        return _create_session_view(resources, session)


@ROUTER.post("/{session_id}/chat", response_model=ChatResponse)
async def complete_chat_turn(
    session_id: str,
    body: ChatRequest,
    request: Request,
) -> ChatResponse:
    """Await a complete deadline-bounded analysis and return actual tool calls."""
    if not body.query.strip():
        raise HTTPException(422, "Enter a message")
    resources: ApplicationResources = _read_resources(request)
    outcome: TurnOutcome = await resources.runner.run_turn(
        resources.dataset,
        resources.store,
        session_id,
        body.query,
    )
    return ChatResponse(
        outcome=outcome,
        session=_create_session_view(
            resources, resources.store.read_session(session_id)
        ),
    )


@ROUTER.patch("/{session_id}/profile", response_model=SessionView)
async def update_profile(
    session_id: str,
    body: ProfileUpdate,
    request: Request,
) -> SessionView:
    """Validate a direct edit and offer reanalysis without automatically running it."""
    resources: ApplicationResources = _read_resources(request)
    with resources.store.own_operation(session_id) as session:
        resources.store.update_profile(session_id, body.changes)
        acknowledgment: str = (
            "Great, now I know your preferences. Ask me a specific question about "
            "a school, compare your options, or ask me to find matching programs."
        )
        if session.analysis_stale:
            acknowledgment += " Would you like an updated analysis?"
        session.messages.append(
            ChatMessage(
                role=RUNTIME.roles.ASSISTANT,
                content=acknowledgment,
            )
        )
        session.history.append(
            {
                "role": RUNTIME.roles.ASSISTANT.value,
                "content": acknowledgment,
            }
        )
    return _create_session_view(resources, session)


@ROUTER.put("/{session_id}/shortlist/{program_id}", response_model=SessionView)
async def save_shortlist_entry(
    session_id: str,
    program_id: str,
    body: ShortlistUpdate,
    request: Request,
) -> SessionView:
    """Save a selected real program and notes idempotently."""
    resources: ApplicationResources = _read_resources(request)
    if program_id not in resources.dataset.programs:
        raise HTTPException(404, "Unknown program")
    with resources.store.own_operation(session_id) as session:
        resources.store.save_shortlist_entry(session_id, program_id, body.notes)
    return _create_session_view(resources, session)


@ROUTER.delete("/{session_id}/shortlist/{program_id}", response_model=SessionView)
async def remove_shortlist_entry(
    session_id: str,
    program_id: str,
    request: Request,
) -> SessionView:
    """Remove the selected saved program without affecting another session."""
    resources: ApplicationResources = _read_resources(request)
    with resources.store.own_operation(session_id) as session:
        resources.store.remove_shortlist_entry(session_id, program_id)
    return _create_session_view(resources, session)
