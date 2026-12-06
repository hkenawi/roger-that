"""Own the workbook's vocabulary and deliberate identity exceptions.

Source labels are scoped enums behind a typed configuration object so parsing
and queries share the same definitions without spreading spreadsheet strings."""

from enum import StrEnum
from dataclasses import dataclass


class WorkbookSheet(StrEnum):
    """Identify the seven source collections."""

    COLLEGES = "Colleges"
    TEAMS = "Teams"
    PLAYERS = "Players"
    COACHES = "Coaches"
    MAJORS = "Majors"
    ACADEMIC_RANKINGS = "Academic Rankings"
    PLAYER_RANKINGS = "ITA Player Rankings"


class WorkbookColumn(StrEnum):
    """Identify typed source fields used by the importer."""

    COLLEGE = "College"
    CAMPUS = "Campus"
    CITY = "City"
    STATE = "State"
    ADMIT_RATE = "Admit rate"
    UG_IN = "UG tuition in-state"
    UG_OUT = "UG tuition out-of-state"
    GRAD_IN = "Grad tuition in-state"
    GRAD_OUT = "Grad tuition out-of-state"
    HOUSING = "Food and housing"
    GPA = "GPA policy"
    TEST_POLICY = "SAT or ACT policy"
    SAT = "SAT middle 50%"
    ACT = "ACT middle 50%"
    WEBSITE = "Website"
    CATALOG = "Catalog"
    TEAM = "Team"
    DIVISION = "Division"
    MASCOT = "Mascot"
    PLAYER_COUNT = "Players"
    SENIORS = "Seniors"
    POWER = "Power 6"
    FIRST = "No. 1 UTR"
    THIRD = "No. 3 UTR"
    SIXTH = "No. 6 UTR"
    TEAM_RANK = "ITA team rank"
    RANK_DIVISION = "ITA ranking division"
    RANK_DATE = "ITA ranking date"
    COVERAGE = "Roster coverage"
    PLAYER = "Player"
    CLASS_YEAR = "Class year"
    SENIOR = "Senior?"
    SINGLES = "Singles UTR"
    DOUBLES = "Doubles UTR"
    GENERATED = "Made-up UTR (test only)"
    COACH = "Coach"
    ROLE = "Role"
    EMAIL = "Email"
    PHONE = "Phone"
    SUBJECT = "Field of study"
    LEVEL = "Level"
    CREDENTIAL = "Credential"
    CATEGORY = "Category"
    RANK = "Rank"
    PUBLISHER = "Publisher"
    SCOPE = "Scope"
    EDITION = "Edition"
    PARTNER = "Doubles partner"
    EVENT = "Event"
    NATIONAL_RANK = "National rank"
    PLAYER_RANK_DATE = "Ranking date"
    SOURCE = "Source"


class SourceLabel(StrEnum):
    """Preserve source categories without implying verification."""

    MEN = "Men"
    WOMEN = "Women"
    BOTH = "Both"
    SINGLES = "Singles"
    DOUBLES = "Doubles"
    YES = "Yes"
    NO = "No"
    UNSPECIFIED_MEMBER = "Member unspecified"
    UNDERGRADUATE = "Undergraduate"
    GRADUATE = "Graduate"
    BACHELOR = "Bachelor's degree"
    SNAPSHOT = "Workbook test snapshot"
    COST_PERIOD = "2024–25"
    BENCHMARK_PERIOD = "September 2026"


@dataclass(frozen=True)
class WorkbookConfiguration:
    """Collect source enums and the two documented name aliases."""

    sheets: type[WorkbookSheet] = WorkbookSheet
    columns: type[WorkbookColumn] = WorkbookColumn
    labels: type[SourceLabel] = SourceLabel
    aliases: tuple[tuple[str, str, str], ...] = (
        ("Baylor University", "Connor Henry Van Schalkwyk", "Connor Van Schalkwyk"),
        ("DePaul University", "Sasha Sakura Stula", "Sasha Stula"),
    )


WORKBOOK: WorkbookConfiguration = WorkbookConfiguration()
