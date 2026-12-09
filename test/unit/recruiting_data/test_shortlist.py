"""Verify roster summaries preserve missing evidence at the public data boundary.

Small input rosters establish independent expected means and senior counts;
scoring continues through the application's real opportunity calculation."""

import pytest

from dataclasses import replace

from src.memory.models import PlayerProfile
from src.recruiting_data.models import (
    PlayerRecord,
    RecruitingDataset,
)
from src.recruiting_data.shortlist import (
    ShortlistProgramDetails,
    calculate_shortlist_details,
)


@pytest.mark.parametrize("has_players", [True, False])
def test_shortlist_averages_exclude_missing_ratings_and_preserve_unknown_scores(
    dataset: RecruitingDataset,
    has_players: bool,
) -> None:
    """Missing ratings are not zero and absent coaches or player fit stay unknown."""
    program_id: str = dataset.players[0].program_id
    players: list[PlayerRecord] = (
        [
            dataset.players[0].model_copy(
                update={
                    "singles": 10.0,
                    "doubles": None,
                    "senior": True,
                }
            ),
            dataset.players[0].model_copy(
                update={
                    "singles": None,
                    "doubles": 12.0,
                    "senior": None,
                }
            ),
        ]
        if has_players
        else []
    )
    sample: RecruitingDataset = replace(
        dataset,
        players=players,
        coaches=[],
        players_by_program={},
        majors_by_institution={},
    )
    result: ShortlistProgramDetails = calculate_shortlist_details(
        sample,
        PlayerProfile(),
        program_id,
    )
    assert result.coach_names == []
    assert result.average_singles_utr == (10.0 if has_players else None)
    assert result.average_doubles_utr == (12.0 if has_players else None)
    assert result.singles_rating_count == int(has_players)
    assert result.doubles_rating_count == int(has_players)
    assert result.opportunity.senior_count == int(has_players)
    assert result.opportunity.score is None
    assert result.opportunity.unavailable_reasons
