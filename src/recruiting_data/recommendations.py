"""Combine overall academic evidence, tennis strength, and recruit athletic fit.

National undergraduate overall ranks are normalized within comparable publisher,
category, and edition cohorts before aggregation. Missing ranks remain unknown;
state, graduate and subject lists are excluded. Two saved weights separately
control academic/tennis preference and the influence of the recruit's playing fit."""

import re

from enum import StrEnum
from statistics import fmean
from dataclasses import dataclass
from pydantic import (
    Field,
    BaseModel,
)

from src.memory.models import PlayerProfile
from src.recruiting_data.fit import AthleticFit
from src.recruiting_data.constants import WORKBOOK
from src.recruiting_data.models import AcademicRankingRecord


class OverallRankingCategory(StrEnum):
    """Identify the overall undergraduate lists represented in the available data."""

    INSTITUTION = "Institution overall"
    OVERALL = "Overall institution"
    COLLEGES = "Best colleges overall"
    ACADEMICS = "College academics"


@dataclass(frozen=True)
class RecommendationParameters:
    """Own academic scope and the interpretation of the derived strength index."""

    categories: type[OverallRankingCategory] = OverallRankingCategory
    national_scope: str = "United States"
    minimum_cohort_size: int = 2
    score_maximum: float = 100.0
    limitation: str = (
        "Academic strength is a derived index relative to available comparable "
        "national undergraduate overall rankings, not a published rank or percentile. "
        "Coverage and editions vary; rank bands use their conservative upper end."
    )


RECOMMENDATION: RecommendationParameters = RecommendationParameters()


class AcademicStrength(BaseModel):
    """Retain the derived academic score and the actual campus-specific evidence."""

    score: float | None = None
    institution_id: str | None = None
    institution_name: str | None = None
    rankings: list[AcademicRankingRecord] = Field(default_factory=list)
    limitation: str = RECOMMENDATION.limitation


class RecommendationScore(BaseModel):
    """Expose the overall score, its two weights, and non-fabricated components."""

    score: float | None
    school_strength_score: float | None
    tennis_strength_score: float | None
    athletic_fit_score: float | None
    academic: AcademicStrength
    academic_weight: float
    athletic_fit_weight: float
    unavailable_reasons: list[str]


def _read_conservative_rank(rank: int | str | None) -> int | None:
    """Use a positive exact rank or the upper end of an explicitly bounded band."""
    if isinstance(rank, int):
        return rank if rank > 0 else None
    if not isinstance(rank, str):
        return None
    match: re.Match[str] | None = re.fullmatch(
        r"\s*(\d+)\s*(?:[-–—]\s*(\d+))?\s*",
        rank,
    )
    if match is None:
        return None
    lower: int = int(match.group(1))
    upper: int = int(match.group(2) or lower)
    return upper if 0 < lower <= upper else None


def build_academic_strengths(
    rankings: list[AcademicRankingRecord],
) -> dict[str, AcademicStrength]:
    """Normalize comparable cohorts and give each publisher equal final weight."""
    maxima: dict[tuple[str, str, str | None], int] = {}
    members: dict[tuple[str, str, str | None], set[str]] = {}
    observations: dict[
        tuple[str, tuple[str, str, str | None]], tuple[AcademicRankingRecord, int]
    ] = {}
    for record in rankings:
        rank: int | None = _read_conservative_rank(record.rank)
        if (
            record.institution_id is None
            or rank is None
            or record.level != WORKBOOK.labels.UNDERGRADUATE
            or record.scope != RECOMMENDATION.national_scope
            or record.category not in RECOMMENDATION.categories
        ):
            continue
        series: tuple[str, str, str | None] = (
            record.publisher,
            record.category,
            record.edition,
        )
        maxima[series] = max(maxima.get(series, 1), rank)
        members.setdefault(series, set()).add(record.institution_id)
        key: tuple[str, tuple[str, str, str | None]] = (record.institution_id, series)
        previous: tuple[AcademicRankingRecord, int] | None = observations.get(key)
        if previous is None or rank > previous[1]:
            observations[key] = (record, rank)
    publisher_scores: dict[str, dict[str, list[float]]] = {}
    references: dict[str, list[AcademicRankingRecord]] = {}
    for (institution_id, series), (record, rank) in observations.items():
        if len(members[series]) < RECOMMENDATION.minimum_cohort_size:
            continue
        maximum: int = maxima[series]
        score: float = (
            RECOMMENDATION.score_maximum * (maximum - rank) / (maximum - 1)
            if maximum > 1
            else RECOMMENDATION.score_maximum
        )
        publisher_scores.setdefault(institution_id, {}).setdefault(
            record.publisher, []
        ).append(score)
        references.setdefault(institution_id, []).append(record)
    result: dict[str, AcademicStrength] = {}
    for institution_id, publishers in publisher_scores.items():
        evidence: list[AcademicRankingRecord] = references[institution_id]
        first: AcademicRankingRecord = evidence[0]
        name: str = (
            first.college if not first.campus else f"{first.college} ({first.campus})"
        )
        result[institution_id] = AcademicStrength(
            score=round(fmean(fmean(scores) for scores in publishers.values()), 2),
            institution_id=institution_id,
            institution_name=name,
            rankings=evidence,
        )
    return result


def _blend_scores(
    weight: float, first: float | None, second: float | None
) -> float | None:
    """Require an input only when its chosen weight is nonzero."""
    if weight == 1:
        return first
    if weight == 0:
        return second
    return (
        None
        if first is None or second is None
        else weight * first + (1 - weight) * second
    )


def calculate_recommendation_score(
    profile: PlayerProfile,
    athletic_fit: AthleticFit,
    academics: dict[str, AcademicStrength],
    institution_ids: list[str],
) -> RecommendationScore:
    """Blend school preference and playing fit without bypassing must-play gates.

    Shared teams use the best known academic member among the supplied eligible
    institutions, and expose that member's identity rather than merging campuses."""
    known: list[AcademicStrength] = [
        academics[key] for key in institution_ids if key in academics
    ]
    academic: AcademicStrength = (
        max(
            known,
            key=lambda value: value.score if value.score is not None else -1,
        )
        if known
        else AcademicStrength()
    )
    school: float | None = _blend_scores(
        profile.academic_weight,
        academic.score,
        athletic_fit.team_strength_score,
    )
    score: float | None = _blend_scores(
        profile.athletic_fit_weight,
        athletic_fit.athletic_score,
        school,
    )
    reasons: list[str] = []
    if profile.athletic_fit_weight < 1:
        if profile.academic_weight > 0 and academic.score is None:
            reasons.append(
                "Comparable national undergraduate overall academic ranking is unavailable"
            )
        if profile.academic_weight < 1 and athletic_fit.team_strength_score is None:
            reasons.append("Team UTR strength is unavailable")
    if not athletic_fit.eligible:
        score = None
        reasons.extend(
            athletic_fit.exclusion_reasons + athletic_fit.unavailable_reasons
        )
    return RecommendationScore(
        score=round(score, 2) if score is not None else None,
        school_strength_score=school,
        tennis_strength_score=athletic_fit.team_strength_score,
        athletic_fit_score=athletic_fit.athletic_score,
        academic=academic,
        academic_weight=profile.academic_weight,
        athletic_fit_weight=profile.athletic_fit_weight,
        unavailable_reasons=reasons,
    )
