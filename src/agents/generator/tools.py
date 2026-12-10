"""Expose focused recruiting operations as typed SDK function tools.

Trusted runtime context supplies the dataset and current session. Each completed
call records actual input/output for the activity tab and reviewer; exceptions
become actionable tool errors without leaking credentials or private reasoning."""

import json
import time
import hashlib

import src.recruiting_data.lookups as recruiting

from enum import StrEnum
from typing import (
    cast,
    Callable,
)
from dataclasses import (
    field,
    dataclass,
)
from pydantic import (
    BaseModel,
    JsonValue,
)
from opentelemetry.trace import StatusCode
from opentelemetry import trace as telemetry
from agents import (
    FunctionTool,
    function_tool,
    RunContextWrapper,
)

from src.config.constants import RUNTIME
from src.observability.constants import TRACE
from src.observability.tracing import record_event
from src.memory.store import (
    SessionStore,
    PlayerSession,
)
from src.recruiting_data.models import RecruitingDataset
from src.memory.models import (
    ProfileField,
    ToolCallRecord,
)
from src.recruiting_data.opportunity import (
    SCORING,
    ScoreDiscipline,
)


class RecruitingToolName(StrEnum):
    READ_STATE = "read_player_state"
    UPDATE_PROFILE = "update_player_profile"
    FIND_PROGRAMS = "find_matching_programs"
    READ_EVIDENCE = "read_program_evidence"
    COMPARE_PROGRAM = "compare_recruit_with_program"
    SAVE_SHORTLIST = "save_shortlist_entry"
    REMOVE_SHORTLIST = "remove_shortlist_entry"


@dataclass(frozen=True)
class ToolVocabulary:
    """Share tool identities with evidence validation and the runner."""

    names: type[RecruitingToolName] = RecruitingToolName


TOOLS: ToolVocabulary = ToolVocabulary()


class ProfileChange(BaseModel):
    """Carry an explicit profile field/value; full validation occurs atomically."""

    field: ProfileField
    value: str | float | bool | list[str] | None


@dataclass
class RecruitingContext:
    """Carry trusted state and completed calls for one whole generator turn."""

    dataset: RecruitingDataset
    store: SessionStore
    session_id: str
    tool_calls: list[ToolCallRecord] = field(default_factory=list)
    retrieved_program_ids: set[str] = field(default_factory=set)

    @property
    def session(self) -> PlayerSession:
        """Resolve only the server-selected session."""
        return self.store.read_session(self.session_id)


def _record_operation(
    context: RecruitingContext,
    name: RecruitingToolName,
    arguments: dict[str, JsonValue],
    operation: Callable[[], JsonValue],
) -> str:
    """Record the same completed operation supplied to the model and browser."""
    span: telemetry.Span = telemetry.get_current_span()
    span.set_attribute(TRACE.attributes.TOOL_SEQUENCE, len(context.tool_calls) + 1)
    span.set_attribute(
        TRACE.attributes.PROFILE_FINGERPRINT,
        hashlib.sha256(context.session.profile.model_dump_json().encode()).hexdigest()[
            :16
        ],
    )
    started: float = time.monotonic()
    succeeded: bool = True
    result: JsonValue
    try:
        result = operation()
    except (KeyError, ValueError) as error:
        succeeded = False
        telemetry.get_current_span().set_status(StatusCode.ERROR)
        record_event(
            TRACE.events.TOOL_FAILED,
            {TRACE.attributes.ERROR_TYPE: type(error).__name__},
        )
        result = {
            "error": str(error),
            "action": "Check the supplied fields or program ID",
        }
    telemetry.get_current_span().set_attribute(
        TRACE.attributes.TOOL_SUCCEEDED, succeeded
    )
    context.tool_calls.append(
        ToolCallRecord(
            name=name,
            arguments=arguments,
            result=result,
            duration_ms=round((time.monotonic() - started) * 1000, 2),
            succeeded=succeeded,
        )
    )
    return json.dumps(result, ensure_ascii=False)


def _read_state(context: RecruitingContext) -> dict[str, JsonValue]:
    """Return the relevant player state without exposing SDK history."""
    session: PlayerSession = context.session
    missing_fields: list[JsonValue] = list(
        session.profile.list_missing_interview_fields()
    )
    return {
        RUNTIME.fields.PROFILE: session.profile.model_dump(
            mode=RUNTIME.serialization.JSON.value
        ),
        "shortlist": [
            entry.model_dump(mode=RUNTIME.serialization.JSON.value)
            for entry in session.shortlist.values()
        ],
        "missing_recommendation_fields": missing_fields,
        "offer_updated_analysis": session.analysis_stale,
    }


@function_tool
def read_player_state(wrapper: RunContextWrapper[RecruitingContext]) -> str:
    """Read the confirmed profile, shortlist and reanalysis flag."""
    return _record_operation(
        wrapper.context,
        TOOLS.names.READ_STATE,
        {},
        lambda: _read_state(wrapper.context),
    )


@function_tool
def update_player_profile(
    wrapper: RunContextWrapper[RecruitingContext],
    changes: list[ProfileChange],
) -> str:
    """Save only explicit user profile changes. Clarify ambiguous facts first.

    Use exact PlayerProfile field names from read_player_state. Saving annual_budget
    or states automatically marks that topic as answered. Explicit null budget
    and empty states mean no restriction; no confirmation flag is needed.
    Set athletic_priority to singles, doubles, or both. Save singles_required and
    doubles_required only for explicit must-play requirements; otherwise keep them
    false. For required disciplines capture singles_start_year/doubles_start_year
    as freshman, sophomore, or junior. Ask when timing is unspecified. Keep free-text
    singles_goal/doubles_goal only as context, and preserve explicit credentials."""
    context: RecruitingContext = wrapper.context

    def apply_profile_changes() -> JsonValue:
        """Validate the whole edit before replacing the confirmed profile."""
        context.store.update_profile(
            context.session_id,
            {change.field: cast(JsonValue, change.value) for change in changes},
        )
        return _read_state(context)

    return _record_operation(
        context,
        TOOLS.names.UPDATE_PROFILE,
        {
            "changes": [
                change.model_dump(mode=RUNTIME.serialization.JSON.value)
                for change in changes
            ]
        },
        apply_profile_changes,
    )


@function_tool
def find_matching_programs(
    wrapper: RunContextWrapper[RecruitingContext],
    school_query: str = "",
    offset: int = 0,
) -> str:
    """Find up to five eligible programs after interview, with more via offset.

    school_query resolves a direct school name even before interview completion;
    these lookup-only results may FAIL criteria and are not eligible recommendations.
    Empty query applies academic/budget/location requirements and independent
    required-discipline UTR gates, then returns best-to-worst goal-weighted scores.
    Preserve this order in recommendations. Include each development warning.
    A named lookup remains available even for schools failing these requirements."""
    context: RecruitingContext = wrapper.context

    def find_programs() -> JsonValue:
        """Return only a bounded selected page and remember its actual IDs."""
        result: recruiting.ProgramSearch = recruiting.find_matching_programs(
            context.dataset,
            context.session.profile,
            school_query,
            offset,
        )
        context.retrieved_program_ids.update(
            item.program_id for item in result.programs
        )
        return result.model_dump(mode=RUNTIME.serialization.JSON.value)

    return _record_operation(
        context,
        TOOLS.names.FIND_PROGRAMS,
        {RUNTIME.fields.SCHOOL_QUERY: school_query, "offset": offset},
        find_programs,
    )


@function_tool
def read_program_evidence(
    wrapper: RunContextWrapper[RecruitingContext],
    program_id: str,
    subject_query: str = "",
) -> str:
    """Read roster, coaches, school facts and bounded academic evidence by ID.

    Use subject_query to focus the subject and ranking results. Source links are
    historical leads, not live research. Never treat senior labels as departures."""
    context: RecruitingContext = wrapper.context

    def read_evidence() -> JsonValue:
        """Remember only a successfully resolved program."""
        result: dict[str, JsonValue] = recruiting.read_program_evidence(
            context.dataset,
            program_id,
            subject_query,
        )
        context.retrieved_program_ids.add(program_id)
        return result

    return _record_operation(
        context,
        TOOLS.names.READ_EVIDENCE,
        {RUNTIME.fields.PROGRAM_ID: program_id, "subject_query": subject_query},
        read_evidence,
    )


@function_tool
def compare_recruit_with_program(
    wrapper: RunContextWrapper[RecruitingContext],
    program_id: str,
    temporary_changes: list[ProfileChange],
    discipline: ScoreDiscipline = SCORING.disciplines.BOTH,
) -> str:
    """Calculate cost eligibility and separate singles/doubles rating differences.

    Pass an empty temporary_changes list for confirmed-profile analysis. For a
    what-if pass only explicit overrides; they NEVER modify the saved profile.
    Select singles or doubles when explicitly requested; otherwise select both.
    The opportunity result is a 0–100 heuristic score, never a probability.
    Seniors are assumed to leave; disclose this assumption and the component math."""
    context: RecruitingContext = wrapper.context

    def compare_program() -> JsonValue:
        """Calculate typed differences and keep the effective profile attached."""
        result: recruiting.ProgramComparison = recruiting.compare_recruit_with_program(
            context.dataset,
            context.session.profile,
            program_id,
            {
                change.field: cast(JsonValue, change.value)
                for change in temporary_changes
            },
            discipline=discipline,
        )
        context.retrieved_program_ids.add(program_id)
        return result.model_dump(mode=RUNTIME.serialization.JSON.value)

    return _record_operation(
        context,
        TOOLS.names.COMPARE_PROGRAM,
        {
            RUNTIME.fields.PROGRAM_ID: program_id,
            "discipline": discipline.value,
            "temporary_changes": [
                change.model_dump(mode=RUNTIME.serialization.JSON.value)
                for change in temporary_changes
            ],
        },
        compare_program,
    )


@function_tool
def save_shortlist_entry(
    wrapper: RunContextWrapper[RecruitingContext],
    program_id: str,
    notes: str = "",
) -> str:
    """Save a program only when explicitly requested by the user; upsert notes."""
    context: RecruitingContext = wrapper.context

    def save_selection() -> JsonValue:
        """Validate a real program before mutating this player's shortlist."""
        if program_id not in context.dataset.programs:
            raise ValueError("Unknown program ID")
        return context.store.save_shortlist_entry(
            context.session_id,
            program_id,
            notes,
        ).model_dump(mode=RUNTIME.serialization.JSON.value)

    return _record_operation(
        context,
        TOOLS.names.SAVE_SHORTLIST,
        {RUNTIME.fields.PROGRAM_ID: program_id, "notes": notes},
        save_selection,
    )


@function_tool
def remove_shortlist_entry(
    wrapper: RunContextWrapper[RecruitingContext],
    program_id: str,
) -> str:
    """Remove a saved program only when the player explicitly requests removal."""
    context: RecruitingContext = wrapper.context

    def remove_selection() -> JsonValue:
        """Remove idempotently and return the remaining confirmed state."""
        context.store.remove_shortlist_entry(context.session_id, program_id)
        return _read_state(context)

    return _record_operation(
        context,
        TOOLS.names.REMOVE_SHORTLIST,
        {RUNTIME.fields.PROGRAM_ID: program_id},
        remove_selection,
    )


def create_generator_tools() -> list[FunctionTool]:
    """Expose the seven focused operations to one autonomous generator."""
    return [
        read_player_state,
        update_player_profile,
        find_matching_programs,
        read_program_evidence,
        compare_recruit_with_program,
        save_shortlist_entry,
        remove_shortlist_entry,
    ]
