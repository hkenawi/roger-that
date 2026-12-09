"""Manage anonymous per-player records in one process with small state operations.

Operation ownership is synchronous and set before the first await, so one event
loop can safely reject overlapping work for the same session. The finally block
releases ownership on errors and cancellation; no sessions expire automatically."""

import uuid

from pydantic import JsonValue
from typing import TYPE_CHECKING
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import (
    field,
    dataclass,
)

from src.memory.models import PROFILE
from src.config.constants import RUNTIME
from src.observability.constants import TRACE
from src.observability import (
    trace_span,
    record_event,
)
from src.observability.tracing import trace_session_key
from src.memory.models import (
    ChatMessage,
    PlayerProfile,
    ShortlistEntry,
    ToolCallRecord,
    AssessmentSnapshot,
)

if TYPE_CHECKING:
    from agents import TResponseInputItem


class SessionBusy(RuntimeError):
    """Signal that a session already has an active operation."""


@dataclass
class PlayerSession:
    """Own mutable state belonging to one anonymous browser session."""

    id: str
    profile: PlayerProfile = field(default_factory=PlayerProfile)
    shortlist: dict[str, ShortlistEntry] = field(default_factory=dict)
    messages: list[ChatMessage] = field(default_factory=list)
    history: list["TResponseInputItem"] = field(default_factory=list)
    activity: list[ToolCallRecord] = field(default_factory=list)
    assessments: list[AssessmentSnapshot] = field(default_factory=list)
    busy: bool = False
    analysis_stale: bool = False


class SessionStore:
    """Own the process-local map and validated explicit update operations."""

    def __init__(self) -> None:
        """Start with no player sessions and no shared mutable player records."""
        self._sessions: dict[str, PlayerSession] = {}

    def create_session(self) -> PlayerSession:
        """Create a server-issued unguessable session identifier."""
        with trace_span(TRACE.spans.SESSION_CREATE):
            session: PlayerSession = PlayerSession(id=uuid.uuid4().hex)
            self._sessions[session.id] = session
            record_event(
                TRACE.events.SESSION_CREATED,
                {TRACE.attributes.SESSION: trace_session_key(session.id)},
            )
            return session

    def read_session(self, session_id: str) -> PlayerSession:
        """Return retained state or raise KeyError after a restart/unknown ID."""
        try:
            return self._sessions[session_id]
        except KeyError:
            record_event(
                TRACE.events.SESSION_MISSING,
                {TRACE.attributes.SESSION: trace_session_key(session_id)},
            )
            raise

    def update_profile(
        self,
        session_id: str,
        changes: dict[str, JsonValue],
    ) -> PlayerProfile:
        """Apply explicit fields atomically after validating the complete profile."""
        with trace_span(
            TRACE.spans.PROFILE_UPDATE,
            {TRACE.attributes.SESSION: trace_session_key(session_id)},
        ):
            session: PlayerSession = self.read_session(session_id)
            previous_profile: PlayerProfile = session.profile
            values: dict[str, JsonValue] = session.profile.model_dump(
                mode=RUNTIME.serialization.JSON.value
            )
            values.update(changes)
            if PROFILE.fields.ANNUAL_BUDGET in changes:
                values[PROFILE.fields.BUDGET_CONFIRMED] = True
            if PROFILE.fields.STATES in changes:
                values[PROFILE.fields.LOCATION_CONFIRMED] = True
            profile: PlayerProfile = PlayerProfile.model_validate(values)
            if (
                session.profile.degree_level is not None
                and profile.degree_level != session.profile.degree_level
                and PROFILE.fields.CREDENTIAL not in changes
            ):
                profile = profile.model_copy(update={PROFILE.fields.CREDENTIAL: None})
            if session.assessments and profile != session.profile:
                session.analysis_stale = True
            session.profile = profile
            changed_fields: list[str] = [
                name
                for name in PlayerProfile.model_fields
                if getattr(previous_profile, name) != getattr(profile, name)
            ]
            record_event(
                TRACE.events.PROFILE_UPDATED,
                {
                    TRACE.attributes.FIELDS: changed_fields,
                    TRACE.attributes.ANALYSIS_STALE: session.analysis_stale,
                },
            )
            if session.analysis_stale and changed_fields:
                record_event(TRACE.events.ANALYSIS_STALE)
            return profile

    @contextmanager
    def own_operation(self, session_id: str) -> Iterator[PlayerSession]:
        """Reject concurrent operations and release ownership under all outcomes."""
        with trace_span(
            TRACE.spans.OPERATION,
            {TRACE.attributes.SESSION: trace_session_key(session_id)},
        ):
            session: PlayerSession = self.read_session(session_id)
            if session.busy:
                record_event(TRACE.events.SESSION_BUSY)
                raise SessionBusy("This session already has an active operation")
            session.busy = True
            record_event(TRACE.events.OPERATION_ACQUIRED)
            try:
                yield session
            finally:
                session.busy = False
                record_event(TRACE.events.OPERATION_RELEASED)

    def save_shortlist_entry(
        self,
        session_id: str,
        program_id: str,
        notes: str,
    ) -> ShortlistEntry:
        """Upsert one explicitly selected program without creating duplicates."""
        with trace_span(
            TRACE.spans.SHORTLIST_SAVE,
            {TRACE.attributes.SESSION: trace_session_key(session_id)},
        ):
            session: PlayerSession = self.read_session(session_id)
            entry: ShortlistEntry = ShortlistEntry(program_id=program_id, notes=notes)
            session.shortlist[program_id] = entry
            record_event(
                TRACE.events.SHORTLIST_SAVED,
                {TRACE.attributes.PROGRAM_COUNT: len(session.shortlist)},
            )
            return entry

    def remove_shortlist_entry(self, session_id: str, program_id: str) -> None:
        """Remove an existing selection; repeated removal is harmless."""
        with trace_span(
            TRACE.spans.SHORTLIST_REMOVE,
            {TRACE.attributes.SESSION: trace_session_key(session_id)},
        ):
            self.read_session(session_id).shortlist.pop(program_id, None)
            record_event(TRACE.events.SHORTLIST_REMOVED)
