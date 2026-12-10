"""Verify academic normalization and the two independent recommendation weights.

Small published-rank inputs and exact UTR examples define expected scores without
using the application's implementation to calculate the expected outcomes."""

import pytest

from src.memory.models import PlayerProfile
from src.recruiting_data.fit import AthleticFit
from src.recruiting_data.fit import calculate_athletic_fit
from src.recruiting_data.models import (
    PlayerRecord,
    SourceReference,
    AcademicRankingRecord,
)
from src.recruiting_data.recommendations import (
    AcademicStrength,
    RecommendationScore,
    build_academic_strengths,
    calculate_recommendation_score,
)


def create_ranking(
    institution: str, rank: int | str, **changes: str
) -> AcademicRankingRecord:
    """Create an explicit national undergraduate overall ranking observation."""
    return AcademicRankingRecord(
        institution_id=institution,
        college=institution,
        campus=None,
        category=changes.get("category", "Institution overall"),
        level=changes.get("level", "Undergraduate"),
        rank=rank,
        publisher=changes.get("publisher", "Example Publisher"),
        scope=changes.get("scope", "United States"),
        edition="2026",
        source_url=None,
        source=SourceReference(sheet="Academic Rankings", row=2),
    )


def test_academic_strength_uses_comparable_overall_rankings_and_preserves_bands() -> (
    None
):
    """State, graduate and subject lists must not distort overall academic scores."""
    strengths: dict[str, AcademicStrength] = build_academic_strengths(
        [
            create_ranking("A", "10–20"),
            create_ranking("B", 100),
            create_ranking("State", 1, scope="State"),
            create_ranking("Graduate", 1, level="Graduate"),
            create_ranking("Subject", 1, category="Computer Science"),
        ]
    )
    assert set(strengths) == {"A", "B"}
    assert strengths["A"].score == pytest.approx(80.81)
    assert strengths["A"].rankings[0].rank == "10–20"
    assert strengths["B"].score == 0


@pytest.mark.parametrize(
    "academics, fit_weight, expected",
    [
        (0.5, 0.5, 60.0),
        (1.0, 0.0, 100.0),
        (0.0, 0.0, 80.0),
        (0.5, 1.0, 30.0),
    ],
)
def test_two_sliders_separate_school_preference_from_athletic_fit(
    academics: float,
    fit_weight: float,
    expected: float,
) -> None:
    """A 12.8 team UTR means strength 80; a recruit UTR of 12 means fit 30."""
    profile: PlayerProfile = PlayerProfile(
        singles_rating=12,
        doubles_rating=12,
        athletic_priority="both",
        academic_weight=academics,
        athletic_fit_weight=fit_weight,
    )
    player: PlayerRecord = PlayerRecord(
        id="player",
        program_id="team",
        name="Player",
        class_year=None,
        senior=False,
        singles=12.8,
        doubles=12.8,
        singles_generated=False,
        doubles_generated=False,
        source=SourceReference(sheet="Players", row=2),
    )
    result: RecommendationScore = calculate_recommendation_score(
        profile,
        calculate_athletic_fit(profile, [player]),
        {
            "A": AcademicStrength(
                score=100, institution_id="A", institution_name="A", rankings=[]
            )
        },
        ["A"],
    )
    assert result.score == expected


def test_missing_academic_ranking_is_not_zero_or_an_invented_rank() -> None:
    """A missing component matters only when the chosen weights actually use it."""
    profile: PlayerProfile = PlayerProfile(
        athletic_priority="both",
        singles_rating=12,
        doubles_rating=12,
    )
    player: PlayerRecord = PlayerRecord(
        id="player",
        program_id="team",
        name="Player",
        class_year=None,
        senior=False,
        singles=12,
        doubles=12,
        singles_generated=False,
        doubles_generated=False,
        source=SourceReference(sheet="Players", row=2),
    )
    fit: AthleticFit = calculate_athletic_fit(profile, [player])
    missing: RecommendationScore = calculate_recommendation_score(
        profile, fit, {}, ["missing"]
    )
    assert missing.academic.score is None
    assert missing.score is None
    profile.academic_weight = 0
    tennis_only: RecommendationScore = calculate_recommendation_score(
        profile, fit, {}, ["missing"]
    )
    assert tennis_only.score is not None
