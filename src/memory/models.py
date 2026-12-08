"""Define the player's confirmed recruiting context and session-owned records.

Unknown fields stay explicit. Temporary comparisons copy these records, and
historical assessments retain the exact profile used rather than changing when
the player edits their current preferences."""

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


class ProfileField(StrEnum):
    """Constrain profile-tool edits to the exact supported field names."""

    NAME = "name"
    RECRUITING_PATH = "recruiting_path"
    TEAM = "team"
    ARRIVAL_SEASON = "arrival_season"
    SINGLES_GOAL = "singles_goal"
    DOUBLES_GOAL = "doubles_goal"
    SINGLES_RATING = "singles_rating"
    DOUBLES_RATING = "doubles_rating"
    DEGREE_LEVEL = "degree_level"
    CREDENTIAL = "credential"
    MAJOR = "major"
    MAJOR_STRENGTH = "major_strength"
    ANNUAL_BUDGET = "annual_budget"
    BUDGET_CONFIRMED = "budget_confirmed"
    RESIDENCY_STATE = "residency_state"
    STATES = "states"
    LOCATION_STRENGTH = "location_strength"
    LOCATION_CONFIRMED = "location_confirmed"
    DIVISIONS = "divisions"


@dataclass(frozen=True)
class ProfileVocabulary:
    """Expose domain choices without repeating shared string literals."""

    fields: type[ProfileField] = ProfileField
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

    @field_validator(
        PROFILE.fields.RECRUITING_PATH,
        PROFILE.fields.TEAM,
        PROFILE.fields.DEGREE_LEVEL,
        mode="before",
    )
    @classmethod
    def normalize_profile_choices(cls, value: object) -> object:
        """Accept casing differences while retaining the same supported choices."""
        if isinstance(value, str):
            choices: tuple[type[StrEnum], ...] = (
                PROFILE.paths,
                PROFILE.teams,
                PROFILE.degrees,
            )
            for group in choices:
                for choice in group:
                    if value.strip().casefold() == choice.value.casefold():
                        return choice.value
        return value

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
            PROFILE.fields.RECRUITING_PATH,
            PROFILE.fields.TEAM,
            PROFILE.fields.ARRIVAL_SEASON,
            PROFILE.fields.SINGLES_GOAL,
            PROFILE.fields.DOUBLES_GOAL,
            PROFILE.fields.DEGREE_LEVEL,
            PROFILE.fields.MAJOR,
        )
        missing: list[str] = [key for key in required if not getattr(self, key)]
        if not self.budget_confirmed:
            missing.append(PROFILE.fields.ANNUAL_BUDGET)
        if not self.location_confirmed:
            missing.append(PROFILE.fields.STATES)
        return missing


class ShortlistEntry(BaseModel):
    """Keep an explicitly saved program and editable player note."""

    program_id: str
    notes: str = ""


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
    provenance: str = "Program records with retained source references and periods"
