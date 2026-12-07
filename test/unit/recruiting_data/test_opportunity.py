"""Verify the agreed opportunity-score arithmetic through its public function.

The worked roster has four returning players and two seniors. Literal expected
scores prove the senior exclusion, lower quartile, and combined calculation."""

import pytest

from src.memory.models import PlayerProfile
from src.recruiting_data.models import (
    PlayerRecord,
    SourceReference,
)
from src.recruiting_data.opportunity import (
    OpportunityScore,
    calculate_opportunity_score,
)


def create_roster() -> list[PlayerRecord]:
    """Create a worked example with deliberately strong departing seniors."""
    return [
        PlayerRecord(
            id=str(index),
            program_id="example",
            name=f"Player {index}",
            class_year=None,
            senior=index >= 4,
            singles=singles,
            doubles=doubles,
            singles_generated=False,
            doubles_generated=index == 0,
            source=SourceReference(sheet="Players", row=index + 2),
        )
        for index, (singles, doubles) in enumerate(
            [
                (9, 8),
                (10, 9),
                (11, 10),
                (12, 11),
                (15, 14),
                (16, 15),
            ]
        )
    ]


@pytest.mark.parametrize(
    "discipline, expected",
    [
        ("singles", 67.5),
        ("doubles", 80.0),
        ("both", 73.75),
    ],
)
def test_opportunity_score_excludes_seniors_and_adds_turnover_once(
    discipline: str,
    expected: float,
) -> None:
    """Apply 50 + 25 × gap, then one 15 × senior-share adjustment."""
    result: OpportunityScore = calculate_opportunity_score(
        PlayerProfile(singles_rating=10.25, doubles_rating=9.75),
        create_roster(),
        discipline,
    )
    assert result.score == expected
    assert result.senior_count == 2
    assert result.roster_count == 6
    assert result.senior_bonus == 5
    assert result.components[0].benchmark == (8.75 if discipline == "doubles" else 9.75)


@pytest.mark.parametrize("case", ["missing_rating", "empty_roster", "all_seniors"])
def test_unavailable_scores_do_not_invent_missing_evidence(case: str) -> None:
    """A combined score needs both recruit ratings and returning-player evidence."""
    roster: list[PlayerRecord] = create_roster()
    profile: PlayerProfile = PlayerProfile(singles_rating=10.25)
    if case == "empty_roster":
        roster = []
    elif case == "all_seniors":
        roster = [player.model_copy(update={"senior": True}) for player in roster]
    result: OpportunityScore = calculate_opportunity_score(profile, roster)
    assert result.score is None
    assert result.unavailable_reasons


@pytest.mark.parametrize("rating, expected", [(0, 5), (16.5, 100)])
def test_rating_points_and_final_score_are_bounded(
    rating: float, expected: float
) -> None:
    """Clamp rating points before adding the one senior bonus, then clamp total."""
    result: OpportunityScore = calculate_opportunity_score(
        PlayerProfile(singles_rating=rating),
        create_roster(),
        "singles",
    )
    assert result.score == expected
