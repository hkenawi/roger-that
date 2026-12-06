"""Define the player's confirmed recruiting context and session-owned records.

Unknown fields stay explicit. Temporary comparisons copy these records, and
historical assessments retain the exact profile used rather than changing when
the player edits their current preferences."""

from enum import StrEnum
from typing import Literal
from dataclasses import dataclass
from pydantic import Field, BaseModel, ConfigDict


class DegreeLevel(StrEnum):
    UNDERGRADUATE = "Undergraduate"
    GRADUATE = "Graduate"


class TeamCategory(StrEnum):
    MEN = "Men"
    WOMEN = "Women"


class CriterionStrength(StrEnum):
    REQUIRED = "required"
    PREFERRED = "preferred"


@dataclass(frozen=True)
class ProfileVocabulary:
    """Expose domain choices without repeating shared string literals."""

    degrees: type[DegreeLevel] = DegreeLevel
    teams: type[TeamCategory] = TeamCategory
    strengths: type[CriterionStrength] = CriterionStrength


PROFILE: ProfileVocabulary = ProfileVocabulary()


class PlayerProfile(BaseModel):
    """Own explicit profile facts, restrictions, and independent tennis goals."""

    model_config: ConfigDict = ConfigDict(extra="forbid", validate_assignment=True)
    name: str | None = None
    recruiting_path: Literal["first-time", "transfer", "undecided"] | None = None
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
    major_strength: CriterionStrength = CriterionStrength.REQUIRED
    annual_budget: float | None = Field(default=None, ge=0)
    budget_confirmed: bool = False
    residency_state: str | None = None
    states: list[str] = Field(default_factory=list)
    location_strength: CriterionStrength = CriterionStrength.REQUIRED
    location_confirmed: bool = False
    divisions: list[str] = Field(default_factory=list)
    video_links: list[str] = Field(default_factory=list)
    additional_notes: str | None = None

    def list_missing_interview_fields(self) -> list[str]:
        """Identify unanswered broad-discovery topics; explicit unknowns count."""
        required: tuple[str, ...] = (
            "recruiting_path", "team", "arrival_season", "singles_goal",
            "doubles_goal", "tennis_background", "degree_level", "major",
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


class ToolCallRecord(BaseModel):
    """Expose completed tool input/output only, never private model reasoning."""

    name: str
    arguments: dict[str, object]
    result: object
    duration_ms: float
    succeeded: bool = True


class ChatMessage(BaseModel):
    """Describe a message actually visible in the browser conversation."""

    role: Literal["user", "assistant"]
    content: str


class AssessmentSnapshot(BaseModel):
    """Retain the profile and supported evidence underlying an accepted answer."""

    profile: PlayerProfile
    answer: str
    program_ids: list[str]
    evidence: list[ToolCallRecord]
    provenance: str = "Workbook test snapshot; not live verification"
