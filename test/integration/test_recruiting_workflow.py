"""Exercise discovery, comparisons, and saved player state over real workbook data.

Expected Baylor fees come directly from its source row. The scenario proves a
hypothetical change cannot mutate the confirmed profile or bypass hard filters."""

from src.memory.store import SessionStore
from src.memory.store import PlayerSession
from src.memory.models import PlayerProfile
from src.recruiting_data.lookups import ProgramSearch
from src.recruiting_data.lookups import ProgramCandidate
from src.recruiting_data.models import RecruitingDataset
from src.recruiting_data.lookups import ProgramComparison
from src.recruiting_data.lookups import (
    find_matching_programs,
    compare_recruit_with_program,
)


def test_budget_filters_and_temporary_comparisons_use_confirmed_profile(
    dataset: RecruitingDataset,
) -> None:
    """Find Baylor only when the matching annual fee fits the explicit ceiling."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    profile: PlayerProfile = store.update_profile(
        session.id,
        {
            "team": "Men",
            "arrival_season": "2027",
            "singles_goal": "compete",
            "doubles_goal": "undecided",
            "singles_rating": 16,
            "doubles_rating": 16,
            "athletic_priority": "both",
            "credential": "Bachelor's degree",
            "major": "Computer Science",
            "annual_budget": 60000,
            "budget_confirmed": True,
            "location_confirmed": True,
            "residency_state": "TX",
            "states": ["TX"],
        },
    )
    matches: ProgramSearch = find_matching_programs(dataset, profile)
    baylor: ProgramCandidate = next(
        item for item in matches.programs if item.college == "Baylor University"
    )
    comparison: ProgramComparison = compare_recruit_with_program(
        dataset,
        profile,
        baylor.program_id,
        {"annual_budget": 50000},
    )
    assert comparison.institutions[0].cost.status == "excluded"
    assert comparison.institutions[0].cost.budget_remaining == -8100
    assert session.profile.annual_budget == 60000
    assert comparison.temporary
    assert not find_matching_programs(
        dataset,
        comparison.profile,
    ).programs or all(
        item.college != "Baylor University"
        for item in find_matching_programs(dataset, comparison.profile).programs
    )


def test_program_comparison_separates_ratings_and_consortium_costs(
    dataset: RecruitingDataset,
) -> None:
    """Use known Baylor observations and preserve the three CMS institutions."""
    profile: PlayerProfile = PlayerProfile(
        team="Men",
        degree_level="Undergraduate",
        singles_rating=11,
        doubles_rating=12,
        annual_budget=68000,
    )
    baylor: ProgramCandidate = find_matching_programs(
        dataset, profile, "Baylor"
    ).programs[0]
    comparison: ProgramComparison = compare_recruit_with_program(
        dataset, profile, baylor.program_id
    )
    assert comparison.ratings.singles_minus_first == -3.05
    assert comparison.ratings.roster_doubles_median == 12.95
    assert comparison.ratings.doubles_minus_roster_median == -0.95
    shared: ProgramCandidate = find_matching_programs(
        dataset, profile, "Claremont"
    ).programs[0]
    comparison: ProgramComparison = compare_recruit_with_program(
        dataset, profile, shared.program_id
    )
    assert {
        member.institution.campus: member.cost.status
        for member in comparison.institutions
    } == {
        "Claremont McKenna College": "eligible",
        "Harvey Mudd College": "excluded",
        "Scripps College": "eligible",
    }


def test_profile_normalizes_state_codes_and_keeps_degree_scope(
    dataset: RecruitingDataset,
) -> None:
    """Lowercase state input must not accidentally exclude a matching program."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    profile: PlayerProfile = store.update_profile(
        session.id,
        {
            "team": "Women",
            "arrival_season": "2027",
            "singles_goal": "undecided",
            "athletic_priority": "both",
            "singles_rating": 16,
            "doubles_rating": 16,
            "doubles_goal": "undecided",
            "degree_level": "Graduate",
            "credential": "Master's degree",
            "major": "Computer Science",
            "annual_budget": 45000,
            "residency_state": "tx",
            "states": ["tx"],
            "budget_confirmed": True,
            "location_confirmed": True,
        },
    )
    results: ProgramSearch = find_matching_programs(dataset, profile)
    matches: list[ProgramCandidate] = list(results.programs)
    while results.next_offset is not None:
        results = find_matching_programs(dataset, profile, offset=results.next_offset)
        matches.extend(results.programs)
    lamar: ProgramCandidate = next(
        item for item in matches if item.college == "Lamar University"
    )
    assert lamar.team == "Women"
    assert lamar.institutions[0].cost.tuition_and_fees == 8642
    assert lamar.institutions[0].matching_subjects[0].credential == "Master's degree"
    assert all(
        subject.level == "Graduate"
        for subject in lamar.institutions[0].matching_subjects
    )


def test_program_comparison_exposes_requested_opportunity_score(
    dataset: RecruitingDataset,
) -> None:
    """Apply the same scoring function to actual workbook player rows."""
    profile: PlayerProfile = PlayerProfile(singles_rating=11, doubles_rating=12)
    baylor: ProgramCandidate = find_matching_programs(
        dataset, profile, "Baylor"
    ).programs[0]
    comparison: ProgramComparison = compare_recruit_with_program(
        dataset,
        profile,
        baylor.program_id,
        discipline="singles",
    )
    assert comparison.opportunity.discipline == "singles"
    assert comparison.opportunity.senior_count == 4
    assert comparison.opportunity.roster_count == 10
    assert comparison.opportunity.senior_bonus == 6
    assert len(comparison.opportunity.components) == 1
    assert comparison.opportunity.components[0].returning_rating_count == 6
