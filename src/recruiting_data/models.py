"""Describe the workbook's immutable evidence and indexed in-memory dataset.

These records preserve unknowns, campus scope, source references, and synthetic
rating flags. Validation proves structure, never current real-world accuracy."""

from dataclasses import (
    field,
    dataclass,
)
from pydantic import (
    BaseModel,
    ConfigDict,
)


class SourceReference(BaseModel):
    """Locate an observation in the supplied workbook."""

    model_config: ConfigDict = ConfigDict(frozen=True)
    sheet: str
    row: int
    url: str | None = None


class CollegeRecord(BaseModel):
    """Own institution/member facts and the historical cost basis."""

    model_config: ConfigDict = ConfigDict(frozen=True)
    id: str
    college: str
    campus: str | None
    city: str | None
    state: str | None
    admit_rate: float | None
    undergraduate_in_state: float | None
    undergraduate_out_of_state: float | None
    graduate_in_state: float | None
    graduate_out_of_state: float | None
    food_and_housing: float | None
    gpa_policy: str | None
    test_policy: str | None
    sat_range: str | None
    act_range: str | None
    website: str | None
    catalog_url: str | None
    source: SourceReference


class ProgramRecord(BaseModel):
    """Own one team while retaining its associated academic institutions."""

    model_config: ConfigDict = ConfigDict(frozen=True)
    id: str
    college: str
    team: str
    division: str
    mascot: str | None
    institution_ids: list[str]
    player_count: int
    senior_count: int
    power_six: float | None
    first_rating: float | None
    third_rating: float | None
    sixth_rating: float | None
    team_rank: int | str | None
    ranking_division: str | None
    ranking_date: str | None
    coverage: str | None
    source: SourceReference


class PlayerRecord(BaseModel):
    """Keep player observations separate from any forecast of playing time."""

    model_config: ConfigDict = ConfigDict(frozen=True)
    id: str
    program_id: str
    name: str
    class_year: str | None
    senior: bool | None
    singles: float | None
    doubles: float | None
    singles_generated: bool
    doubles_generated: bool
    source: SourceReference


class CoachRecord(BaseModel):
    """Associate a listed coach with one or both actual programs."""

    model_config: ConfigDict = ConfigDict(frozen=True)
    name: str
    college: str
    team: str
    role: str | None
    email: str | None
    phone: str | None
    program_ids: list[str]
    source: SourceReference


class MajorRecord(BaseModel):
    """Retain a reported subject together with degree level and credential."""

    model_config: ConfigDict = ConfigDict(frozen=True)
    institution_id: str
    subject: str
    level: str
    credential: str
    source: SourceReference


class AcademicRankingRecord(BaseModel):
    """Preserve bands and list scope instead of inventing comparable scores."""

    model_config: ConfigDict = ConfigDict(frozen=True)
    institution_id: str | None
    college: str
    campus: str | None
    category: str
    level: str
    rank: int | str | None
    publisher: str
    scope: str | None
    edition: str | None
    source_url: str | None
    source: SourceReference


class PlayerRankingRecord(BaseModel):
    """Retain dated singles or pair rankings without implying match usage."""

    model_config: ConfigDict = ConfigDict(frozen=True)
    program_id: str
    player_id: str | None
    partner_id: str | None
    player_name: str
    partner_name: str | None
    event: str
    rank: int | None
    division: str | None
    ranking_date: str | None
    source: SourceReference


@dataclass
class RecruitingDataset:
    """Hold validated shared records and indexes loaded once at startup."""

    colleges: dict[str, CollegeRecord]
    programs: dict[str, ProgramRecord]
    players: list[PlayerRecord]
    coaches: list[CoachRecord]
    majors: list[MajorRecord]
    academic_rankings: list[AcademicRankingRecord]
    player_rankings: list[PlayerRankingRecord]
    metadata: dict[str, dict[str, str]]
    counts: dict[str, int]
    unresolved_references: list[str]
    players_by_program: dict[str, list[PlayerRecord]] = field(default_factory=dict)
    majors_by_institution: dict[str, list[MajorRecord]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Build indexes without modifying source observations."""
        for player in self.players:
            self.players_by_program.setdefault(player.program_id, []).append(player)
        for major in self.majors:
            self.majors_by_institution.setdefault(major.institution_id, []).append(
                major
            )
