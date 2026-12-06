"""Calculate deterministic fee and rating comparisons without model arithmetic.

Costs use annual tuition and required fees for 2024–25. A missing compatible
amount remains unknown; food and housing never silently change the hard ceiling.
Ratings describe test-snapshot differences, not future lineup predictions."""

from enum import StrEnum
from pydantic import BaseModel
from dataclasses import dataclass

from src.config.constants import RUNTIME
from src.recruiting_data.constants import WORKBOOK
from src.memory.models import (
    PROFILE,
    PlayerProfile,
)


class EligibilityStatus(StrEnum):
    ELIGIBLE = "eligible"
    EXCLUDED = "excluded"
    UNKNOWN = RUNTIME.unknowns.UNKNOWN.value
    UNRESTRICTED = "unrestricted"


@dataclass(frozen=True)
class ComparisonVocabulary:
    """Group comparison outcomes and evidence limitations."""

    statuses: type[EligibilityStatus] = EligibilityStatus
    limitation: str = (
        "Workbook test snapshot: costs 2024–25; team benchmarks September 2026. "
        "Ratings may be generated or perturbed. No future lineup, scholarship, "
        "admission, departure, or doubles partnership is established."
    )


COMPARISON: ComparisonVocabulary = ComparisonVocabulary()


class CostComparison(BaseModel):
    """Report the applicable fee amount and the independent hard-budget outcome."""

    tuition_and_fees: float | None
    budget: float | None
    budget_remaining: float | None
    status: EligibilityStatus
    basis: str
    period: str = WORKBOOK.labels.COST_PERIOD
    food_and_housing: float | None


def calculate_cost_comparison(
    profile: PlayerProfile,
    state: str | None,
    undergraduate_in_state: float | None,
    undergraduate_out_of_state: float | None,
    graduate_in_state: float | None,
    graduate_out_of_state: float | None,
    food_and_housing: float | None,
) -> CostComparison:
    """Select matching degree/residency fees and calculate the remaining budget."""
    in_state: bool = bool(
        profile.residency_state
        and state
        and profile.residency_state.casefold() == state.casefold()
    )
    fee: float | None = None
    if profile.degree_level == PROFILE.degrees.UNDERGRADUATE:
        fee = undergraduate_in_state if in_state else undergraduate_out_of_state
    elif profile.degree_level == PROFILE.degrees.GRADUATE:
        fee = graduate_in_state if in_state else graduate_out_of_state
    budget: float | None = profile.annual_budget
    status: EligibilityStatus = COMPARISON.statuses.UNRESTRICTED
    if budget is not None:
        status = (
            COMPARISON.statuses.UNKNOWN
            if fee is None
            else (
                COMPARISON.statuses.ELIGIBLE
                if fee <= budget
                else COMPARISON.statuses.EXCLUDED
            )
        )
    degree: str = profile.degree_level or "Unknown degree"
    residence: str = "in-state" if in_state else "out-of-state"
    return CostComparison(
        tuition_and_fees=fee,
        budget=budget,
        budget_remaining=None if fee is None or budget is None else budget - fee,
        status=status,
        basis=f"{degree} / {residence}",
        food_and_housing=food_and_housing,
    )
