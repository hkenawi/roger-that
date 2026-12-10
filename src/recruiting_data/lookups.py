"""Expose bounded program discovery, evidence retrieval, and explicit comparisons.

Hard requirements are evaluated per member institution, so consortium costs and
academic records cannot be combined into an invented school. Goal-weighted
athletic ranking orders eligible schools before pagination. Direct school
lookups remain available even when a program fails the player's requirements."""

from typing import cast
from pydantic import (
    Field,
    BaseModel,
    JsonValue,
)

from src.config.constants import RUNTIME
from src.observability import trace_span
from src.observability.constants import TRACE
from src.memory.models import (
    PROFILE,
    PlayerProfile,
)
from src.recruiting_data.divisions import normalize_division_group
from src.recruiting_data.fit import (
    AthleticFit,
    calculate_athletic_fit,
)
from src.recruiting_data.comparisons import (
    COMPARISON,
    CostComparison,
    calculate_cost_comparison,
)
from src.recruiting_data.models import (
    MajorRecord,
    PlayerRecord,
    CollegeRecord,
    ProgramRecord,
    RecruitingDataset,
)
from src.recruiting_data.opportunity import (
    SCORING,
    ScoreDiscipline,
    OpportunityScore,
    calculate_opportunity_score,
)
from src.recruiting_data.recommendations import (
    AcademicStrength,
    RecommendationScore,
    build_academic_strengths,
    calculate_recommendation_score,
)


class InstitutionComparison(BaseModel):
    """Keep eligibility and matching subjects scoped to one actual institution."""

    institution: CollegeRecord
    cost: CostComparison
    matching_subjects: list[MajorRecord]
    failures: list[str] = Field(default_factory=list)
    unknowns: list[str] = Field(default_factory=list)
    preferences: list[str] = Field(default_factory=list)


class ProgramCandidate(BaseModel):
    """Summarize one team with the institutions that meet required criteria."""

    program_id: str
    college: str
    team: str
    division: str
    institutions: list[InstitutionComparison]
    first_rating: float | None
    third_rating: float | None
    sixth_rating: float | None
    source_row: int
    athletic_fit: AthleticFit
    recommendation: RecommendationScore


class ProgramSearch(BaseModel):
    """Return bounded matches or actionable missing interview topics."""

    programs: list[ProgramCandidate]
    total: int
    next_offset: int | None
    missing_fields: list[str]
    athletic_excluded_programs: int = 0
    athletic_unavailable_programs: int = 0
    ranking_unavailable_programs: int = 0
    excluded_institutions: int = 0
    unknown_institutions: int = 0
    lookup_only: bool = False
    limitation: str = COMPARISON.limitation


class RatingComparison(BaseModel):
    """Keep calculated singles and doubles differences independent."""

    recruit_singles: float | None
    recruit_doubles: float | None
    singles_minus_first: float | None
    singles_minus_third: float | None
    singles_minus_sixth: float | None
    doubles_minus_roster_median: float | None
    roster_doubles_median: float | None
    generated_singles_count: int
    generated_doubles_count: int


class ProgramComparison(BaseModel):
    """Attach the exact confirmed or hypothetical profile to calculated evidence."""

    program: ProgramRecord
    profile: PlayerProfile
    temporary: bool
    institutions: list[InstitutionComparison]
    ratings: RatingComparison
    opportunity: OpportunityScore
    athletic_fit: AthleticFit
    recommendation: RecommendationScore
    limitation: str = COMPARISON.limitation


def _compare_institution(
    dataset: RecruitingDataset,
    profile: PlayerProfile,
    institution_id: str,
) -> InstitutionComparison:
    """Evaluate required facts without borrowing facts from another campus."""
    college: CollegeRecord = dataset.colleges[institution_id]
    cost: CostComparison = calculate_cost_comparison(
        profile,
        college.state,
        college.undergraduate_in_state,
        college.undergraduate_out_of_state,
        college.graduate_in_state,
        college.graduate_out_of_state,
        college.food_and_housing,
    )
    majors: list[MajorRecord] = dataset.majors_by_institution.get(institution_id, [])
    subject: str = (profile.major or "").casefold().strip()
    unconstrained: bool = subject in (
        "",
        RUNTIME.unknowns.UNKNOWN,
        RUNTIME.unknowns.UNDECIDED,
        "no preference",
        "any",
        "none",
    )
    matching: list[MajorRecord] = [
        record
        for record in majors
        if (unconstrained or subject in record.subject.casefold())
        and (profile.degree_level is None or record.level == profile.degree_level)
        and (not profile.credential or record.credential == profile.credential)
    ]
    failures: list[str] = []
    unknowns: list[str] = []
    preferences: list[str] = []
    if cost.status == COMPARISON.statuses.EXCLUDED:
        failures.append("Tuition and required fees exceed the hard budget")
    elif cost.status == COMPARISON.statuses.UNKNOWN:
        unknowns.append("Applicable tuition and required fees are missing")
    if profile.states and college.state not in profile.states:
        if profile.location_strength == PROFILE.strengths.REQUIRED:
            failures.append("Outside required states")
        else:
            preferences.append("Outside preferred states")
    if not unconstrained and not matching:
        if profile.major_strength == PROFILE.strengths.REQUIRED:
            unknowns.append(
                "No compatible subject/degree/credential record in available data"
            )
        else:
            preferences.append("Preferred subject not confirmed in available data")
    return InstitutionComparison(
        institution=college,
        cost=cost,
        matching_subjects=matching[:10],
        failures=failures,
        unknowns=unknowns,
        preferences=preferences,
    )


def find_matching_programs(
    dataset: RecruitingDataset,
    profile: PlayerProfile,
    school_query: str = "",
    offset: int = 0,
) -> ProgramSearch:
    """Find up to five eligible teams, or resolve a direct school-name lookup."""
    with trace_span(
        TRACE.spans.FIND_PROGRAMS,
        {
            TRACE.attributes.OFFSET: offset,
            TRACE.attributes.DIRECT_LOOKUP: bool(school_query),
        },
    ):
        if offset < 0:
            raise ValueError("Offset must not be negative")
        missing: list[str] = profile.list_missing_interview_fields()
        if missing and not school_query:
            return ProgramSearch(
                programs=[],
                total=0,
                next_offset=None,
                missing_fields=missing,
            )
        academic_strengths: dict[str, AcademicStrength] = build_academic_strengths(
            dataset.academic_rankings
        )
        ranking_unavailable: int = 0
        candidates: list[ProgramCandidate] = []
        excluded: int = 0
        unknown: int = 0
        athletic_excluded: int = 0
        athletic_unavailable: int = 0
        for program in sorted(
            dataset.programs.values(),
            key=lambda item: (item.college, item.team),
        ):
            if profile.team and program.team != profile.team:
                continue
            if (
                school_query
                and school_query.casefold() not in program.college.casefold()
            ):
                continue
            if (
                not school_query
                and profile.divisions
                and normalize_division_group(program.division) not in profile.divisions
            ):
                continue
            institutions: list[InstitutionComparison] = []
            for institution_id in program.institution_ids:
                comparison: InstitutionComparison = _compare_institution(
                    dataset,
                    profile,
                    institution_id,
                )
                excluded += bool(comparison.failures)
                unknown += bool(comparison.unknowns)
                if school_query or not (comparison.failures or comparison.unknowns):
                    institutions.append(comparison)
            if institutions:
                athletic_fit: AthleticFit = calculate_athletic_fit(
                    profile,
                    dataset.players_by_program.get(program.id, []),
                )
                if not school_query and not athletic_fit.eligible:
                    athletic_excluded += bool(athletic_fit.exclusion_reasons)
                    athletic_unavailable += bool(athletic_fit.unavailable_reasons)
                    continue
                recommendation: RecommendationScore = calculate_recommendation_score(
                    profile,
                    athletic_fit,
                    academic_strengths,
                    [member.institution.id for member in institutions],
                )
                if not school_query and recommendation.score is None:
                    ranking_unavailable += 1
                    continue
                candidates.append(
                    ProgramCandidate(
                        program_id=program.id,
                        college=program.college,
                        team=program.team,
                        division=program.division,
                        institutions=institutions,
                        first_rating=program.first_rating,
                        third_rating=program.third_rating,
                        sixth_rating=program.sixth_rating,
                        source_row=program.source.row,
                        athletic_fit=athletic_fit,
                        recommendation=recommendation,
                    )
                )
        if not school_query:
            candidates.sort(
                key=lambda item: (
                    -(
                        item.recommendation.score
                        if item.recommendation.score is not None
                        else -1
                    ),
                    item.college.casefold(),
                    item.team,
                    item.program_id,
                )
            )
        end: int = offset + RUNTIME.recommendation_limit
        return ProgramSearch(
            programs=candidates[offset:end],
            total=len(candidates),
            next_offset=end if end < len(candidates) else None,
            missing_fields=[],
            athletic_excluded_programs=athletic_excluded,
            athletic_unavailable_programs=athletic_unavailable,
            ranking_unavailable_programs=ranking_unavailable,
            excluded_institutions=excluded,
            unknown_institutions=unknown,
            lookup_only=bool(school_query),
        )


def compare_recruit_with_program(
    dataset: RecruitingDataset,
    profile: PlayerProfile,
    program_id: str,
    overrides: dict[str, JsonValue] | None = None,
    discipline: ScoreDiscipline | str = SCORING.disciplines.BOTH,
) -> ProgramComparison:
    """Calculate costs and separate rating deltas without changing saved state."""
    with trace_span(TRACE.spans.COMPARE, {TRACE.attributes.TEMPORARY: bool(overrides)}):
        values: dict[str, JsonValue] = profile.model_dump(
            mode=RUNTIME.serialization.JSON.value
        )
        values.update(overrides or {})
        effective: PlayerProfile = PlayerProfile.model_validate(values)
        program: ProgramRecord = dataset.programs[program_id]
        players: list[PlayerRecord] = dataset.players_by_program.get(program_id, [])
        doubles: list[float] = sorted(
            player.doubles for player in players if player.doubles is not None
        )
        middle: int = len(doubles) // 2
        median: float | None = None
        if doubles:
            median = (
                doubles[middle]
                if len(doubles) % 2
                else (doubles[middle - 1] + doubles[middle]) / 2
            )
        singles: float | None = effective.singles_rating

        def subtract_rating(left: float | None, right: float | None) -> float | None:
            """Subtract known observations without fabricating missing values."""
            return None if left is None or right is None else round(left - right, 2)

        athletic_fit: AthleticFit = calculate_athletic_fit(effective, players)
        institutions: list[InstitutionComparison] = [
            _compare_institution(dataset, effective, member)
            for member in program.institution_ids
        ]
        return ProgramComparison(
            program=program,
            profile=effective,
            temporary=bool(overrides),
            athletic_fit=athletic_fit,
            recommendation=calculate_recommendation_score(
                effective,
                athletic_fit,
                build_academic_strengths(dataset.academic_rankings),
                [
                    member.institution.id
                    for member in institutions
                    if not member.failures and not member.unknowns
                ],
            ),
            opportunity=(
                athletic_fit.opportunity
                if ScoreDiscipline(discipline) == SCORING.disciplines.BOTH
                else calculate_opportunity_score(effective, players, discipline)
            ),
            institutions=institutions,
            ratings=RatingComparison(
                recruit_singles=singles,
                recruit_doubles=effective.doubles_rating,
                singles_minus_first=subtract_rating(singles, program.first_rating),
                singles_minus_third=subtract_rating(singles, program.third_rating),
                singles_minus_sixth=subtract_rating(singles, program.sixth_rating),
                doubles_minus_roster_median=subtract_rating(
                    effective.doubles_rating, median
                ),
                roster_doubles_median=median,
                generated_singles_count=sum(
                    player.singles_generated for player in players
                ),
                generated_doubles_count=sum(
                    player.doubles_generated for player in players
                ),
            ),
        )


def read_program_evidence(
    dataset: RecruitingDataset,
    program_id: str,
    subject_query: str = "",
) -> dict[str, JsonValue]:
    """Read bounded school/roster/academic evidence with snapshot provenance."""
    with trace_span(TRACE.spans.READ_EVIDENCE):
        program: ProgramRecord = dataset.programs[program_id]
        members: list[str] = program.institution_ids
        subject: str = subject_query.casefold()
        payload: dict[str, object] = {
            "program": program.model_dump(mode=RUNTIME.serialization.JSON.value),
            "institutions": [
                dataset.colleges[key].model_dump(mode=RUNTIME.serialization.JSON.value)
                for key in members
            ],
            "roster": [
                player.model_dump(mode=RUNTIME.serialization.JSON.value)
                for player in dataset.players_by_program.get(program_id, [])[:50]
            ],
            "coaches": [
                coach.model_dump(mode=RUNTIME.serialization.JSON.value)
                for coach in dataset.coaches
                if program_id in coach.program_ids
            ],
            "subjects": [
                major.model_dump(mode=RUNTIME.serialization.JSON.value)
                for member in members
                for major in dataset.majors_by_institution.get(member, [])
                if not subject or subject in major.subject.casefold()
            ][:40],
            "academic_rankings": [
                ranking.model_dump(mode=RUNTIME.serialization.JSON.value)
                for ranking in dataset.academic_rankings
                if (
                    ranking.institution_id in members
                    or (
                        ranking.institution_id is None
                        and ranking.college == program.college
                    )
                )
                and (not subject or subject in ranking.category.casefold())
            ][:12],
            "player_rankings": [
                ranking.model_dump(mode=RUNTIME.serialization.JSON.value)
                for ranking in dataset.player_rankings
                if ranking.program_id == program_id
            ],
            "limitation": COMPARISON.limitation,
            "academic_limitation": (
                "Reported completions, mainly 2024–25, do not verify current offerings. "
                "Rank bands, editions, campus, publisher, category and scope must stay "
                "attached; hyperlinks identify reference sources, not inspected live pages. "
                "GPA policy is not a numeric minimum. Senior labels are not departures."
            ),
            "header_definitions": dataset.metadata,
        }

        return cast(dict[str, JsonValue], payload)
