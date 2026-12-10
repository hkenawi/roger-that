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
from src.recruiting_data.divisions import normalize_division_group


class DegreeLevel(StrEnum):
    UNDERGRADUATE = WORKBOOK.labels.UNDERGRADUATE.value
    GRADUATE = WORKBOOK.labels.GRADUATE.value


class TeamCategory(StrEnum):
    MEN = WORKBOOK.labels.MEN.value
    WOMEN = WORKBOOK.labels.WOMEN.value


class AthleticPriority(StrEnum):
    """Choose which discipline drives athletic ranking, or weight both equally."""

    SINGLES = "singles"
    DOUBLES = "doubles"
    BOTH = "both"


class PlayingStartYear(StrEnum):
    """Identify when the recruit wants to begin playing for the program."""

    FRESHMAN = "freshman"
    SOPHOMORE = "sophomore"
    JUNIOR = "junior"


class CriterionStrength(StrEnum):
    REQUIRED = "required"
    PREFERRED = "preferred"


class ProfileField(StrEnum):
    """Constrain profile-tool edits to the exact supported field names."""

    NAME = "name"
    TEAM = "team"
    ARRIVAL_SEASON = "arrival_season"
    ACADEMIC_WEIGHT = "academic_weight"
    ATHLETIC_FIT_WEIGHT = "athletic_fit_weight"
    ATHLETIC_PRIORITY = "athletic_priority"
    SINGLES_REQUIRED = "singles_required"
    DOUBLES_REQUIRED = "doubles_required"
    SINGLES_START_YEAR = "singles_start_year"
    DOUBLES_START_YEAR = "doubles_start_year"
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
    priorities: type[AthleticPriority] = AthleticPriority
    start_years: type[PlayingStartYear] = PlayingStartYear
    degrees: type[DegreeLevel] = DegreeLevel
    teams: type[TeamCategory] = TeamCategory
    strengths: type[CriterionStrength] = CriterionStrength


PROFILE: ProfileVocabulary = ProfileVocabulary()


class PlayerProfile(BaseModel):
    """Own explicit profile facts, restrictions, and independent tennis goals."""

    model_config: ConfigDict = ConfigDict(extra="forbid", validate_assignment=True)
    name: str | None = None
    team: TeamCategory | None = None
    arrival_season: str | None = None
    athletic_priority: AthleticPriority | None = None
    academic_weight: float = Field(default=0.5, ge=0, le=1)
    athletic_fit_weight: float = Field(default=0.5, ge=0, le=1)
    singles_required: bool = False
    doubles_required: bool = False
    singles_start_year: PlayingStartYear | None = None
    doubles_start_year: PlayingStartYear | None = None
    singles_goal: str | None = None
    doubles_goal: str | None = None
    singles_rating: float | None = Field(default=None, ge=0, le=16)
    doubles_rating: float | None = Field(default=None, ge=0, le=16)
    degree_level: DegreeLevel = PROFILE.degrees.UNDERGRADUATE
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
        PROFILE.fields.TEAM,
        PROFILE.fields.DEGREE_LEVEL,
        PROFILE.fields.ATHLETIC_PRIORITY,
        PROFILE.fields.SINGLES_START_YEAR,
        PROFILE.fields.DOUBLES_START_YEAR,
        mode="before",
    )
    @classmethod
    def normalize_profile_choices(cls, value: object) -> object:
        """Accept casing differences while retaining the same supported choices."""
        if isinstance(value, str):
            choices: tuple[type[StrEnum], ...] = (
                PROFILE.teams,
                PROFILE.degrees,
                PROFILE.priorities,
                PROFILE.start_years,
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

    @field_validator(PROFILE.fields.DIVISIONS)
    @classmethod
    def normalize_division_choices(cls, values: list[str]) -> list[str]:
        """Store canonical division groups for form, chat, and legacy selections."""
        return list(dict.fromkeys(normalize_division_group(value) for value in values))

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
            PROFILE.fields.TEAM,
            PROFILE.fields.ARRIVAL_SEASON,
            PROFILE.fields.ATHLETIC_PRIORITY,
            PROFILE.fields.MAJOR,
        )
        missing: list[str] = [key for key in required if not getattr(self, key)]
        singles_needed: bool = self.singles_required or self.athletic_priority in (
            PROFILE.priorities.SINGLES,
            PROFILE.priorities.BOTH,
        )
        doubles_needed: bool = self.doubles_required or self.athletic_priority in (
            PROFILE.priorities.DOUBLES,
            PROFILE.priorities.BOTH,
        )
        if singles_needed and self.singles_rating is None:
            missing.append(PROFILE.fields.SINGLES_RATING)
        if doubles_needed and self.doubles_rating is None:
            missing.append(PROFILE.fields.DOUBLES_RATING)
        if self.singles_required and self.singles_start_year is None:
            missing.append(PROFILE.fields.SINGLES_START_YEAR)
        if self.doubles_required and self.doubles_start_year is None:
            missing.append(PROFILE.fields.DOUBLES_START_YEAR)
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
