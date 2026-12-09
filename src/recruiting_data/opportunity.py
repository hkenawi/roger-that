"""Calculate an explained athletic opportunity score from the workbook roster.

This heuristic compares the recruit with returning players after assuming seniors
leave. It describes rating fit and assumed turnover, never selection probability.
All tunable anchors live in ScoringParameters; no LLM performs this arithmetic."""

from enum import StrEnum
from pydantic import BaseModel
from dataclasses import (
    field,
    dataclass,
)

from src.memory.models import PlayerProfile
from src.observability.constants import TRACE
from src.recruiting_data.models import PlayerRecord
from src.observability import (
    trace_span,
    record_event,
)


class ScoreDiscipline(StrEnum):
    """Select a requested discipline or the equally weighted combined result."""

    SINGLES = "singles"
    DOUBLES = "doubles"
    BOTH = "both"


@dataclass(frozen=True)
class ScoringParameters:
    """Own the replaceable project heuristic, separate from school eligibility."""

    baseline: float = 50.0
    points_per_utr: float = 25.0
    maximum_senior_bonus: float = 15.0
    lower_bound: float = 0.0
    upper_bound: float = 100.0
    benchmark_quantile: float = 0.25
    version: str = "1"


@dataclass(frozen=True)
class ScoringConfiguration:
    """Group score vocabulary, default anchors, and common evidence limitations."""

    disciplines: type[ScoreDiscipline] = ScoreDiscipline
    parameters: ScoringParameters = field(default_factory=ScoringParameters)
    assumption: str = (
        "All listed seniors are assumed to leave; departures and recruiting "
        "vacancies are not confirmed. Incoming recruits are unknown."
    )
    limitation: str = (
        "Available ratings may be generated or perturbed. "
        "This 0–100 athletic opportunity score is not a selection probability, "
        "admission assessment, or guarantee of roster membership or match play. "
        "Doubles ratings do not establish partnerships or actual match usage."
    )


SCORING: ScoringConfiguration = ScoringConfiguration()


class DisciplineScore(BaseModel):
    """Retain one discipline's benchmark, sample, and calculated rating points."""

    discipline: ScoreDiscipline
    recruit_rating: float | None
    benchmark: float | None
    rating_gap: float | None
    rating_score: float | None
    returning_rating_count: int
    missing_returning_ratings: int
    generated_returning_ratings: int


class OpportunityScore(BaseModel):
    """Expose the combined result and every assumption needed to explain it."""

    discipline: ScoreDiscipline
    score: float | None
    rating_score: float | None
    senior_bonus: float
    senior_count: int
    roster_count: int
    returning_count: int
    unknown_senior_status_count: int
    components: list[DisciplineScore]
    parameters: ScoringParameters
    unavailable_reasons: list[str]
    assumption: str = SCORING.assumption
    limitation: str = SCORING.limitation


def calculate_opportunity_score(
    profile: PlayerProfile,
    players: list[PlayerRecord],
    discipline: ScoreDiscipline | str = SCORING.disciplines.BOTH,
    parameters: ScoringParameters = SCORING.parameters,
) -> OpportunityScore:
    """Compare returning-player lower quartiles and add one turnover adjustment."""
    with trace_span(TRACE.spans.OPPORTUNITY) as span:
        mode: ScoreDiscipline = ScoreDiscipline(discipline)
        returning: list[PlayerRecord] = [
            player for player in players if player.senior is not True
        ]
        seniors: int = sum(player.senior is True for player in players)
        bonus: float = (
            parameters.maximum_senior_bonus * seniors / len(players) if players else 0.0
        )
        unavailable: list[str] = []
        requested: list[ScoreDiscipline] = (
            [SCORING.disciplines.SINGLES, SCORING.disciplines.DOUBLES]
            if mode == SCORING.disciplines.BOTH
            else [mode]
        )
        components: list[DisciplineScore] = []
        for selected in requested:
            singles: bool = selected == SCORING.disciplines.SINGLES
            ratings: list[float] = sorted(
                value
                for player in returning
                if (value := player.singles if singles else player.doubles) is not None
            )
            benchmark: float | None = None
            if ratings:
                position: float = (len(ratings) - 1) * parameters.benchmark_quantile
                index: int = int(position)
                fraction: float = position - index
                benchmark = ratings[index] + fraction * (
                    ratings[min(index + 1, len(ratings) - 1)] - ratings[index]
                )
            else:
                unavailable.append(
                    f"No returning-player {selected.value} ratings are available"
                )
            recruit: float | None = (
                profile.singles_rating if singles else profile.doubles_rating
            )
            if recruit is None:
                unavailable.append(
                    f"The recruit's {selected.value} UTR is missing; ask for it"
                )
            gap: float | None = (
                None if recruit is None or benchmark is None else recruit - benchmark
            )
            points: float | None = (
                None
                if gap is None
                else min(
                    parameters.upper_bound,
                    max(
                        parameters.lower_bound,
                        parameters.baseline + parameters.points_per_utr * gap,
                    ),
                )
            )
            components.append(
                DisciplineScore(
                    discipline=selected,
                    recruit_rating=recruit,
                    benchmark=benchmark,
                    rating_gap=gap,
                    rating_score=points,
                    returning_rating_count=len(ratings),
                    missing_returning_ratings=len(returning) - len(ratings),
                    generated_returning_ratings=sum(
                        player.singles_generated
                        if singles
                        else player.doubles_generated
                        for player in returning
                    ),
                )
            )
        available_points: list[float] = [
            component.rating_score
            for component in components
            if component.rating_score is not None
        ]
        base: float | None = (
            sum(available_points) / len(components)
            if len(available_points) == len(components)
            else None
        )
        result: OpportunityScore = OpportunityScore(
            discipline=mode,
            score=None
            if base is None
            else round(
                min(
                    parameters.upper_bound,
                    max(
                        parameters.lower_bound,
                        base + bonus,
                    ),
                ),
                2,
            ),
            rating_score=base,
            senior_bonus=bonus,
            senior_count=seniors,
            roster_count=len(players),
            returning_count=len(returning),
            unknown_senior_status_count=sum(
                player.senior is None for player in players
            ),
            components=components,
            parameters=parameters,
            unavailable_reasons=unavailable,
        )

        span.set_attribute(TRACE.attributes.DISCIPLINE, result.discipline.value)
        span.set_attribute(TRACE.attributes.SCORE_AVAILABLE, result.score is not None)
        span.set_attribute(
            TRACE.attributes.ALGORITHM_VERSION, result.parameters.version
        )
        record_event(
            TRACE.events.SCORE_CALCULATED
            if result.score is not None
            else TRACE.events.SCORE_UNAVAILABLE,
            {TRACE.attributes.REASON_COUNT: len(result.unavailable_reasons)},
        )
        return result
