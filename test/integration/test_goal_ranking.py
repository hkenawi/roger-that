"""Verify discovery ranks all matches before pagination and enforces playing goals.

Controlled roster observations are input data; actual academic/budget matching,
opportunity arithmetic, and direct-school lookup functions remain in use."""

import pytest

from dataclasses import replace

from src.memory.models import PlayerProfile
from src.recruiting_data.lookups import (
    ProgramSearch,
    find_matching_programs,
)
from src.recruiting_data.models import (
    PlayerRecord,
    ProgramRecord,
    RecruitingDataset,
)


@pytest.fixture
def ranked_dataset(dataset: RecruitingDataset) -> RecruitingDataset:
    """Give two academically eligible schools opposite singles/doubles strengths."""
    templates: list[ProgramRecord] = [
        p for p in dataset.programs.values() if p.team == "Men"
    ][:2]
    programs: list[ProgramRecord] = [
        template.model_copy(update={"college": name})
        for template, name in zip(templates, ("Alpha", "Zulu"), strict=True)
    ]
    players: list[PlayerRecord] = [
        dataset.players[0].model_copy(
            update={
                "id": program.id,
                "program_id": program.id,
                "singles": singles,
                "doubles": doubles,
                "senior": False,
            }
        )
        for program, singles, doubles in zip(
            programs, (12.0, 10.0), (8.0, 12.0), strict=True
        )
    ]
    return replace(
        dataset,
        programs={p.id: p for p in programs},
        players=players,
        players_by_program={},
        majors_by_institution={},
    )


def create_search_profile(priority: str) -> PlayerProfile:
    """Provide complete nonrestrictive preferences with known current UTRs."""
    return PlayerProfile(
        team="Men",
        arrival_season="2027",
        degree_level="Undergraduate",
        major="undecided",
        budget_confirmed=True,
        location_confirmed=True,
        athletic_priority=priority,
        singles_rating=10,
        doubles_rating=10,
    )


@pytest.mark.parametrize(
    "priority, expected",
    [
        ("singles", ["Zulu", "Alpha"]),
        ("doubles", ["Alpha", "Zulu"]),
        ("both", ["Alpha", "Zulu"]),
    ],
)
def test_discovery_ranks_goal_fit_before_alphabetical_order_and_pagination(
    ranked_dataset: RecruitingDataset,
    priority: str,
    expected: list[str],
) -> None:
    """Goal priority changes the order rather than merely changing the explanation."""
    profile: PlayerProfile = create_search_profile(priority)
    result: ProgramSearch = find_matching_programs(ranked_dataset, profile)
    assert [program.college for program in result.programs] == expected
    assert (
        find_matching_programs(ranked_dataset, profile, offset=1).programs[0].college
        == expected[1]
    )


def test_required_fit_filters_discovery_but_keeps_direct_school_research_available(
    ranked_dataset: RecruitingDataset,
) -> None:
    """A strong doubles score does not admit a team failing required singles fit."""
    profile: PlayerProfile = create_search_profile("doubles")
    profile.athletic_fit_weight = 0.0
    profile.singles_required = True
    profile.singles_start_year = "freshman"
    result: ProgramSearch = find_matching_programs(ranked_dataset, profile)
    assert [program.college for program in result.programs] == ["Zulu"]
    assert result.athletic_excluded_programs == 1
    direct: ProgramSearch = find_matching_programs(ranked_dataset, profile, "Alpha")
    assert direct.programs[0].college == "Alpha"
    assert not direct.programs[0].athletic_fit.eligible


@pytest.mark.parametrize(
    "weight, expected",
    [(0.0, ["Zulu", "Alpha"]), (0.5, ["Zulu", "Alpha"]), (1.0, ["Alpha", "Zulu"])],
)
def test_balanced_stronger_team_can_outrank_the_easiest_team(
    ranked_dataset: RecruitingDataset,
    weight: float,
    expected: list[str],
) -> None:
    """Higher playing fit alone must not always win the recommendation order."""
    players: list[PlayerRecord] = [
        player.model_copy(update={"singles": rating, "doubles": rating})
        for player, rating in zip(ranked_dataset.players, (2.0, 9.0), strict=True)
    ]
    sample: RecruitingDataset = replace(
        ranked_dataset,
        players=players,
        players_by_program={},
        majors_by_institution={},
    )
    profile: PlayerProfile = create_search_profile("both")
    profile.athletic_fit_weight = weight
    result: ProgramSearch = find_matching_programs(sample, profile)
    assert [program.college for program in result.programs] == expected
