"""Calculate the roster and athletic-fit details displayed for saved programs.

Team averages include every listed player with an available rating, including
seniors. Playing scores reuse the existing combined opportunity calculation for
the current confirmed profile; no model calculates these values."""

from statistics import fmean
from pydantic import BaseModel

from src.observability import trace_span
from src.memory.models import PlayerProfile
from src.observability.constants import TRACE
from src.recruiting_data.fit import AthleticFit
from src.recruiting_data.opportunity import OpportunityScore
from src.recruiting_data.recommendations import RecommendationScore
from src.recruiting_data.models import (
    CoachRecord,
    PlayerRecord,
    RecruitingDataset,
)
from src.recruiting_data.lookups import (
    ProgramComparison,
    compare_recruit_with_program,
)


class ShortlistProgramDetails(BaseModel):
    """Describe listed coaches, available roster averages, and current player fit."""

    coach_names: list[str]
    average_singles_utr: float | None
    average_doubles_utr: float | None
    singles_rating_count: int
    doubles_rating_count: int
    opportunity: OpportunityScore
    athletic_fit: AthleticFit
    recommendation: RecommendationScore


def calculate_shortlist_details(
    dataset: RecruitingDataset,
    profile: PlayerProfile,
    program_id: str,
    comparison: ProgramComparison | None = None,
) -> ShortlistProgramDetails:
    """Summarize a team's current roster without treating missing ratings as zero."""
    with trace_span(TRACE.spans.SHORTLIST_DETAILS):
        players: list[PlayerRecord] = dataset.players_by_program.get(program_id, [])
        coaches: list[CoachRecord] = [
            coach for coach in dataset.coaches if program_id in coach.program_ids
        ]
        head_coaches: list[CoachRecord] = [
            coach
            for coach in coaches
            if coach.role and coach.role.casefold().startswith("head")
        ]
        singles: list[float] = [
            player.singles for player in players if player.singles is not None
        ]
        doubles: list[float] = [
            player.doubles for player in players if player.doubles is not None
        ]
        current: ProgramComparison = (
            comparison
            if comparison is not None
            and comparison.profile == profile
            and not comparison.temporary
            else compare_recruit_with_program(dataset, profile, program_id)
        )
        athletic_fit: AthleticFit = current.athletic_fit
        return ShortlistProgramDetails(
            coach_names=list(
                dict.fromkeys(coach.name for coach in head_coaches or coaches)
            ),
            average_singles_utr=fmean(singles) if singles else None,
            average_doubles_utr=fmean(doubles) if doubles else None,
            singles_rating_count=len(singles),
            doubles_rating_count=len(doubles),
            opportunity=athletic_fit.opportunity,
            athletic_fit=athletic_fit,
            recommendation=current.recommendation,
        )
