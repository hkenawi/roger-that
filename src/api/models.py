"""Describe the small public HTTP interface and startup-owned application state.

Browser responses expose confirmed player data and completed tool calls. They do
not expose SDK history, rejected candidates, hidden reasoning, or critic feedback."""

from dataclasses import dataclass
from pydantic import (
    Field,
    BaseModel,
    JsonValue,
)

from src.agents.models import TurnOutcome
from src.memory.store import SessionStore
from src.agents.runner import RecruitingTurnRunner
from src.recruiting_data.models import RecruitingDataset
from src.recruiting_data.lookups import ProgramComparison
from src.memory.models import (
    ChatMessage,
    PlayerProfile,
    ToolCallRecord,
    IntroductionDraft,
)


@dataclass
class ApplicationResources:
    """Own one workbook, in-memory store, and configured turn runner per process."""

    dataset: RecruitingDataset
    store: SessionStore
    runner: RecruitingTurnRunner


class ChatRequest(BaseModel):
    """Accept one bounded, nonempty user message without a model override."""

    query: str = Field(min_length=1, max_length=12000)


class ProfileUpdate(BaseModel):
    """Carry only explicitly changed profile fields for atomic validation."""

    changes: dict[str, JsonValue]


class ShortlistUpdate(BaseModel):
    """Accept a simple player note for one program selected through its URL."""

    notes: str = Field(default="", max_length=4000)


class DraftUpdate(BaseModel):
    """Accept explicit user edits without claiming another model review."""

    subject: str = Field(max_length=500)
    body: str = Field(max_length=20000)


class SavedProgramView(BaseModel):
    """Add human-readable labels to a saved stable program identity."""

    program_id: str
    college: str
    team: str
    notes: str


class SessionView(BaseModel):
    """Return restorable player state and the most recent supported comparisons."""

    id: str
    profile: PlayerProfile
    shortlist: list[SavedProgramView]
    draft: IntroductionDraft | None
    messages: list[ChatMessage]
    activity: list[ToolCallRecord]
    programs: list[ProgramComparison]
    analysis_stale: bool
    busy: bool


class ChatResponse(BaseModel):
    """Combine a completed turn with its authoritative server-side state."""

    outcome: TurnOutcome
    session: SessionView
