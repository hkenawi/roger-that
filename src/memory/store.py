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

from src.config.constants import RUNTIME
from src.memory.models import (
    ChatMessage,
    PlayerProfile,
    ShortlistEntry,
    ToolCallRecord,
    IntroductionDraft,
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
    draft: IntroductionDraft | None = None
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
        session: PlayerSession = PlayerSession(id=uuid.uuid4().hex)
        self._sessions[session.id] = session
        return session

    def read_session(self, session_id: str) -> PlayerSession:
        """Return retained state or raise KeyError after a restart/unknown ID."""
        return self._sessions[session_id]

    def update_profile(
        self,
        session_id: str,
        changes: dict[str, JsonValue],
    ) -> PlayerProfile:
        """Apply explicit fields atomically after validating the complete profile."""
        session: PlayerSession = self.read_session(session_id)
        values: dict[str, JsonValue] = session.profile.model_dump(
            mode=RUNTIME.serialization.JSON.value
        )
        values.update(changes)
        profile: PlayerProfile = PlayerProfile.model_validate(values)
        if session.assessments and profile != session.profile:
            session.analysis_stale = True
        session.profile = profile
        return profile

    @contextmanager
    def own_operation(self, session_id: str) -> Iterator[PlayerSession]:
        """Reject concurrent operations and release ownership under all outcomes."""
        session: PlayerSession = self.read_session(session_id)
        if session.busy:
            raise SessionBusy("This session already has an active operation")
        session.busy = True
        try:
            yield session
        finally:
            session.busy = False

    def save_shortlist_entry(
        self,
        session_id: str,
        program_id: str,
        notes: str,
    ) -> ShortlistEntry:
        """Upsert one explicitly selected program without creating duplicates."""
        session: PlayerSession = self.read_session(session_id)
        entry: ShortlistEntry = ShortlistEntry(program_id=program_id, notes=notes)
        session.shortlist[program_id] = entry
        return entry

    def remove_shortlist_entry(self, session_id: str, program_id: str) -> None:
        """Remove an existing selection; repeated removal is harmless."""
        self.read_session(session_id).shortlist.pop(program_id, None)

    def edit_introduction(
        self,
        session_id: str,
        subject: str,
        body: str,
    ) -> IntroductionDraft:
        """Apply explicit user edits to the current accepted introduction."""
        session: PlayerSession = self.read_session(session_id)
        if session.draft is None:
            raise ValueError("No introduction has been prepared yet")
        session.draft = session.draft.model_copy(
            update={
                "subject": subject,
                "body": body,
                RUNTIME.fields.USER_EDITED: True,
            }
        )
        return session.draft
