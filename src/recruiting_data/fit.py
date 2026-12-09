"""Rank athletic fit and enforce independent discipline requirements in Python.

The existing opportunity calculation supplies current returning-roster UTR
benchmarks and rating points. Priority selects the relevant disciplines. Ranking
blends playing fit with team UTR strength using the recruit's saved balance; required
singles/doubles fit is checked separately before any senior bonus is considered.
Only an explicit sophomore/junior start permits the agreed development allowance."""

from statistics import fmean
from pydantic import BaseModel
from dataclasses import dataclass

from src.observability.constants import TRACE
from src.recruiting_data.models import PlayerRecord
from src.observability.tracing import (
    trace_span,
    record_event,
)
from src.memory.models import (
    PROFILE,
    PlayerProfile,
    AthleticPriority,
    PlayingStartYear,
)
from src.recruiting_data.opportunity import (
    OpportunityScore,
    calculate_opportunity_score,
)


@dataclass(frozen=True)
class AthleticFitParameters:
    """Own the configurable development allowance and comparison tolerance."""

    maximum_utr: float = 16.0
    development_allowance: float = 0.5
    comparison_tolerance: float = 1e-9


FIT: AthleticFitParameters = AthleticFitParameters()


class AthleticRequirement(BaseModel):
    """Expose the UTR gap and threshold for one required discipline."""

    discipline: AthleticPriority
    start_year: PlayingStartYear | None
    rating_gap: float | None
    allowed_shortfall: float
    improvement_needed: float | None
    eligible: bool


class AthleticFit(BaseModel):
    """Keep weighted ranking separate from minimum-fit eligibility and caveats."""

    priority: AthleticPriority
    ranking_score: float | None
    athletic_score: float | None
    team_average_utr: float | None
    team_strength_score: float | None
    athletic_weight: float
    team_strength_weight: float
    eligible: bool
    requirements: list[AthleticRequirement]
    development_warnings: list[str]
    exclusion_reasons: list[str]
    unavailable_reasons: list[str]
    opportunity: OpportunityScore


def calculate_athletic_fit(
    profile: PlayerProfile,
    players: list[PlayerRecord],
    parameters: AthleticFitParameters = FIT,
) -> AthleticFit:
    """Blend athletic fit and roster strength after checking required disciplines."""
    with trace_span(TRACE.spans.ATHLETIC_FIT) as span:
        priority: AthleticPriority = (
            profile.athletic_priority or PROFILE.priorities.BOTH
        )
        opportunity: OpportunityScore = calculate_opportunity_score(profile, players)
        points: list[float] = []
        team_averages: list[float] = []
        requirements: list[AthleticRequirement] = []
        unavailable: list[str] = []
        exclusions: list[str] = []
        warnings: list[str] = []
        for component in opportunity.components:
            selected: bool = priority in (PROFILE.priorities.BOTH, component.discipline)
            singles: bool = component.discipline == PROFILE.priorities.SINGLES
            required: bool = (
                profile.singles_required if singles else profile.doubles_required
            )
            start_year: PlayingStartYear | None = (
                profile.singles_start_year if singles else profile.doubles_start_year
            )
            if selected:
                team_ratings: list[float] = [
                    rating
                    for player in players
                    if (rating := player.singles if singles else player.doubles)
                    is not None
                ]
                if team_ratings:
                    team_averages.append(fmean(team_ratings))
                if component.rating_score is None:
                    unavailable.append(
                        f"Current {component.discipline.value} UTR or returning-roster benchmark is missing"
                    )
                else:
                    points.append(component.rating_score)
            if not required:
                continue
            allowance: float = (
                parameters.development_allowance
                if start_year
                in (
                    PROFILE.start_years.SOPHOMORE,
                    PROFILE.start_years.JUNIOR,
                )
                else 0.0
            )
            gap: float | None = component.rating_gap
            eligible: bool = (
                start_year is not None
                and gap is not None
                and (gap + allowance >= -parameters.comparison_tolerance)
            )
            if gap is None:
                unavailable.append(
                    f"Cannot verify required {component.discipline.value} fit without current UTR and benchmark"
                )
            elif start_year is None:
                unavailable.append(
                    f"Ask when the recruit wants to start playing {component.discipline.value}"
                )
            elif not eligible:
                exclusions.append(
                    f"Required {component.discipline.value} fit falls below the {start_year.value}-year threshold"
                )
            improvement: float | None = (
                None if gap is None else round(max(0.0, -gap), 2)
            )
            requirements.append(
                AthleticRequirement(
                    discipline=component.discipline,
                    start_year=start_year,
                    rating_gap=gap,
                    allowed_shortfall=allowance,
                    improvement_needed=improvement,
                    eligible=eligible,
                )
            )
            if eligible and gap is not None and gap < 0 and start_year is not None:
                warnings.append(
                    f"For {component.discipline.value}, you need to improve by {improvement:.2f} UTR "
                    f"to reach the current returning-roster benchmark before playing in your "
                    f"{start_year.value} year. Improvement and playing time are not guaranteed."
                )
        expected_components: int = 2 if priority == PROFILE.priorities.BOTH else 1
        athletic_score: float | None = None
        if len(points) == expected_components:
            athletic_score = round(
                min(
                    opportunity.parameters.upper_bound,
                    sum(points) / expected_components + opportunity.senior_bonus,
                ),
                2,
            )
        team_average: float | None = (
            fmean(team_averages) if len(team_averages) == expected_components else None
        )
        team_strength: float | None = (
            min(100.0, max(0.0, team_average / parameters.maximum_utr * 100.0))
            if team_average is not None
            else None
        )
        athletic_weight: float = profile.athletic_fit_weight
        strength_weight: float = 1.0 - athletic_weight
        ranking_score: float | None = (
            round(athletic_weight * athletic_score + strength_weight * team_strength, 2)
            if athletic_score is not None and team_strength is not None
            else None
        )
        eligible = ranking_score is not None and not exclusions and not unavailable
        span.set_attribute(TRACE.attributes.ATHLETIC_PRIORITY, priority.value)
        span.set_attribute(TRACE.attributes.FIT_ELIGIBLE, eligible)
        record_event(
            TRACE.events.FIT_EVALUATED,
            {TRACE.attributes.DEVELOPMENT_COUNT: len(warnings) if eligible else 0},
        )
        return AthleticFit(
            priority=priority,
            ranking_score=ranking_score,
            athletic_score=athletic_score,
            team_average_utr=team_average,
            team_strength_score=team_strength,
            athletic_weight=athletic_weight,
            team_strength_weight=strength_weight,
            eligible=eligible,
            requirements=requirements,
            development_warnings=warnings if eligible else [],
            exclusion_reasons=exclusions,
            unavailable_reasons=unavailable,
            opportunity=opportunity,
        )
