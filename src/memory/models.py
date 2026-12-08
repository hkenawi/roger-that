"""Define the player's confirmed recruiting context and session-owned records.

Unknown fields stay explicit. Temporary comparisons copy these records, and
historical assessments retain the exact profile used rather than changing when
the player edits their current preferences."""

import re

from enum import StrEnum
from dataclasses import dataclass
from pydantic import (
    Field,
    BaseModel,
    JsonValue,
    ConfigDict,
    field_validator,
)

from src.config.constants import MessageRole
from src.recruiting_data.constants import WORKBOOK


class DegreeLevel(StrEnum):
    UNDERGRADUATE = WORKBOOK.labels.UNDERGRADUATE.value
    GRADUATE = WORKBOOK.labels.GRADUATE.value


class RecruitingPath(StrEnum):
    """Distinguish freshman and transfer recruiting without inferring a route."""

    FRESHMAN = "Freshman"
    TRANSFER = "Transfer"


class TeamCategory(StrEnum):
    MEN = WORKBOOK.labels.MEN.value
    WOMEN = WORKBOOK.labels.WOMEN.value


class CriterionStrength(StrEnum):
    REQUIRED = "required"
    PREFERRED = "preferred"


@dataclass(frozen=True)
class ProfileVocabulary:
    """Expose domain choices without repeating shared string literals."""

    paths: type[RecruitingPath] = RecruitingPath
    degrees: type[DegreeLevel] = DegreeLevel
    teams: type[TeamCategory] = TeamCategory
    strengths: type[CriterionStrength] = CriterionStrength


PROFILE: ProfileVocabulary = ProfileVocabulary()


class PlayerProfile(BaseModel):
    """Own explicit profile facts, restrictions, and independent tennis goals."""

    model_config: ConfigDict = ConfigDict(extra="forbid", validate_assignment=True)
    name: str | None = None
    recruiting_path: RecruitingPath | None = None
    team: TeamCategory | None = None
    arrival_season: str | None = None
    singles_goal: str | None = None
    doubles_goal: str | None = None
    singles_rating: float | None = Field(default=None, ge=0, le=16.5)
    doubles_rating: float | None = Field(default=None, ge=0, le=16.5)
    tennis_background: str | None = None
    degree_level: DegreeLevel | None = None
    credential: str | None = None
    major: str | None = None
    major_strength: CriterionStrength = PROFILE.strengths.REQUIRED
    annual_budget: float | None = Field(default=None, ge=0)
    budget_confirmed: bool = False
    residency_state: str | None = None
    states: list[str] = Field(default_factory=list)
    location_strength: CriterionStrength = PROFILE.strengths.REQUIRED
    location_confirmed: bool = False
    divisions: list[str] = Field(default_factory=list)
    video_links: list[str] = Field(default_factory=list)

    @field_validator("residency_state")
    @classmethod
    def normalize_residency_state(cls, value: str | None) -> str | None:
        """Normalize an explicit state without inferring residency from location."""
        return value.strip().upper() or None if value is not None else None

    @field_validator("states")
    @classmethod
    def normalize_state_codes(cls, values: list[str]) -> list[str]:
        """Normalize required/preferred state labels and remove duplicates."""
        return list(
            dict.fromkeys(value.strip().upper() for value in values if value.strip())
        )

    def list_missing_interview_fields(self) -> list[str]:
        """Identify unanswered broad-discovery topics; explicit unknowns count."""
        required: tuple[str, ...] = (
            "recruiting_path",
            "team",
            "arrival_season",
            "singles_goal",
            "doubles_goal",
            "degree_level",
            "major",
        )
        missing: list[str] = [key for key in required if not getattr(self, key)]
        if not self.budget_confirmed:
            missing.append("annual_budget")
        if not self.location_confirmed:
            missing.append("states")
        return missing


class ShortlistEntry(BaseModel):
    """Keep an explicitly saved program and editable player note."""

    program_id: str
    notes: str = ""


class IntroductionDraft(BaseModel):
    """Hold one accepted school-specific introduction ready for user editing."""

    program_id: str
    subject: str
    body: str
    user_edited: bool = False

    @field_validator("subject", "body")
    @classmethod
    def normalize_introduction_punctuation(cls, value: str) -> str:
        """Use commas instead of dash punctuation while preserving contact links."""
        parts: list[str] = re.split(
            r"(https?://[^\s]+|[^\s@]+@[^\s@]+\.[^\s@]+)",
            value,
        )
        for index in range(0, len(parts), 2):
            text: str = re.sub(r"(?<=\w)-(?=\w)", " ", parts[index])
            parts[index] = re.sub(r"[ \t]*[—–-][ \t]*", ", ", text)
        return "".join(parts)


class ToolCallRecord(BaseModel):
    """Expose completed tool input/output only, never private model reasoning."""

    name: str
    arguments: dict[str, JsonValue]
    result: JsonValue
    duration_ms: float
    succeeded: bool = True


class ChatMessage(BaseModel):
    """Describe a message actually visible in the browser conversation."""

    role: MessageRole
    content: str
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)


class AssessmentSnapshot(BaseModel):
    """Retain the profile and supported evidence underlying an accepted answer."""

    profile: PlayerProfile
    answer: str
    program_ids: list[str]
    evidence: list[ToolCallRecord]
    provenance: str = "Workbook test snapshot; not live verification"
