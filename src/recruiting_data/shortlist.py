"""Calculate the roster and athletic-fit details displayed for saved programs.

Team averages include every listed player with an available rating, including
seniors. Playing scores reuse the existing combined opportunity calculation for
the current confirmed profile; no model calculates these values."""

from statistics import fmean
from pydantic import BaseModel

from src.observability import trace_span
from src.memory.models import PlayerProfile
from src.observability.constants import TRACE
from src.recruiting_data.models import (
    CoachRecord,
    PlayerRecord,
    RecruitingDataset,
)
from src.recruiting_data.opportunity import (
    OpportunityScore,
    calculate_opportunity_score,
)


class ShortlistProgramDetails(BaseModel):
    """Describe listed coaches, available roster averages, and current player fit."""

    coach_names: list[str]
    average_singles_utr: float | None
    average_doubles_utr: float | None
    singles_rating_count: int
    doubles_rating_count: int
    opportunity: OpportunityScore


def calculate_shortlist_details(
    dataset: RecruitingDataset,
    profile: PlayerProfile,
    program_id: str,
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
        return ShortlistProgramDetails(
            coach_names=list(
                dict.fromkeys(coach.name for coach in head_coaches or coaches)
            ),
            average_singles_utr=fmean(singles) if singles else None,
            average_doubles_utr=fmean(doubles) if doubles else None,
            singles_rating_count=len(singles),
            doubles_rating_count=len(doubles),
            opportunity=calculate_opportunity_score(profile, players),
        )
