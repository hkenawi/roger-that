"""Verify goal-based ranking and independent required-discipline thresholds.

A returning player establishes exact UTR benchmarks; a strong departing senior
provides a turnover bonus that must never bypass the minimum-fit requirement."""

import pytest

from src.memory.models import PlayerProfile
from src.recruiting_data.models import (
    PlayerRecord,
    SourceReference,
)
from src.recruiting_data.fit import (
    AthleticFit,
    calculate_athletic_fit,
)


@pytest.fixture
def fit_roster() -> list[PlayerRecord]:
    """Return one current benchmark and one assumed departing senior."""
    return [
        PlayerRecord(
            id=str(index),
            program_id="team",
            name=f"Player {index}",
            class_year=None,
            senior=bool(index),
            singles=singles,
            doubles=doubles,
            singles_generated=False,
            doubles_generated=False,
            source=SourceReference(sheet="Players", row=index + 2),
        )
        for index, (singles, doubles) in enumerate([(10.0, 12.0), (15.0, 15.0)])
    ]


@pytest.mark.parametrize(
    "priority, expected", [("singles", 45), ("doubles", 100), ("both", 76.25)]
)
def test_priority_weights_the_athletic_score(
    fit_roster: list[PlayerRecord],
    priority: str,
    expected: float,
) -> None:
    """Use only the prioritized discipline or equal weights for both."""
    result: AthleticFit = calculate_athletic_fit(
        PlayerProfile(
            athletic_priority=priority,
            singles_rating=9.5,
            doubles_rating=14,
        ),
        fit_roster,
    )
    assert result.athletic_score == expected


@pytest.mark.parametrize(
    "year, rating, eligible",
    [
        ("freshman", 9.99, False),
        ("freshman", 10, True),
        ("sophomore", 9.5, True),
        ("junior", 9.5, True),
        ("junior", 9.49, False),
    ],
)
def test_required_singles_fit_uses_only_the_agreed_development_allowance(
    fit_roster: list[PlayerRecord],
    year: str,
    rating: float,
    eligible: bool,
) -> None:
    """Strong doubles and senior bonuses cannot rescue an inadequate singles fit."""
    result: AthleticFit = calculate_athletic_fit(
        PlayerProfile(
            athletic_priority="both",
            singles_rating=rating,
            doubles_rating=16,
            singles_required=True,
            singles_start_year=year,
        ),
        fit_roster,
    )
    assert result.eligible is eligible
    if eligible and rating < 10:
        assert result.requirements[0].improvement_needed == 0.5
        assert "improve" in result.development_warnings[0].lower()
        assert "0.50" in result.development_warnings[0]
    else:
        assert result.development_warnings == []


def test_each_required_discipline_and_its_start_year_are_checked(
    fit_roster: list[PlayerRecord],
) -> None:
    """An allowed singles shortfall must not excuse a freshman doubles shortfall."""
    profile: PlayerProfile = PlayerProfile(
        athletic_priority="singles",
        singles_rating=9.5,
        doubles_rating=11.9,
        singles_required=True,
        singles_start_year="junior",
        doubles_required=True,
        doubles_start_year="freshman",
    )
    assert not calculate_athletic_fit(profile, fit_roster).eligible
    profile.doubles_start_year = "sophomore"
    assert calculate_athletic_fit(profile, fit_roster).eligible
    profile.doubles_start_year = None
    assert "doubles_start_year" in profile.list_missing_interview_fields()
    assert not calculate_athletic_fit(profile, fit_roster).eligible


def test_missing_relevant_ratings_cannot_pass_a_required_fit(
    fit_roster: list[PlayerRecord],
) -> None:
    """Unknown UTRs remain unknown; irrelevant doubles cannot block singles ranking."""
    profile: PlayerProfile = PlayerProfile(
        athletic_priority="singles", singles_rating=10
    )
    assert calculate_athletic_fit(profile, fit_roster).athletic_score == 57.5
    profile.singles_required = True
    profile.singles_start_year = "freshman"
    profile.singles_rating = None
    result: AthleticFit = calculate_athletic_fit(profile, fit_roster)
    assert result.athletic_score is None
    assert not result.eligible


@pytest.mark.parametrize(
    "priority, athletic, average, strength, recommendation",
    [
        ("singles", 45.0, 12.5, 78.125, 61.56),
        ("doubles", 100.0, 13.5, 84.375, 92.19),
        ("both", 76.25, 13.0, 81.25, 78.75),
    ],
)
def test_recommendation_score_balances_fit_with_priority_team_strength(
    fit_roster: list[PlayerRecord],
    priority: str,
    athletic: float,
    average: float,
    strength: float,
    recommendation: float,
) -> None:
    """Use worked 50/50 examples on a common scale without changing playing fit."""
    result: AthleticFit = calculate_athletic_fit(
        PlayerProfile(
            athletic_priority=priority,
            athletic_fit_weight=0.5,
            singles_rating=9.5,
            doubles_rating=14,
        ),
        fit_roster,
    )
    assert result.athletic_score == athletic
    assert result.team_average_utr == average
    assert result.team_strength_score == strength
    from src.recruiting_data.recommendations import calculate_recommendation_score

    profile: PlayerProfile = PlayerProfile(academic_weight=0, athletic_fit_weight=0.5)
    assert (
        calculate_recommendation_score(profile, result, {}, []).score == recommendation
    )
