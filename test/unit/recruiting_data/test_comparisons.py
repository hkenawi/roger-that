"""Verify financial decisions and separate tennis arithmetic at public seams.

Worked amounts are literal examples independent of the implementation. Missing
required cost evidence must never appear as a zero-cost eligible option."""

from src.memory.models import PlayerProfile
from src.recruiting_data.comparisons import calculate_cost_comparison


def test_cost_ceiling_uses_degree_and_residency_and_preserves_unknowns() -> None:
    """Select the correct fee basis and exclude amounts above the hard ceiling."""
    profile: PlayerProfile = PlayerProfile(
        degree_level="Undergraduate",
        residency_state="CA",
        annual_budget=30000,
    )
    assert calculate_cost_comparison(
        profile,
        "CA",
        12000,
        42000,
        22000,
        48000,
        18000,
    ).model_dump() == {
        "tuition_and_fees": 12000.0,
        "budget": 30000.0,
        "budget_remaining": 18000.0,
        "status": "eligible",
        "basis": "Undergraduate / in-state",
        "period": "2024–25",
        "food_and_housing": 18000.0,
    }
    assert (
        calculate_cost_comparison(
            profile,
            "NY",
            12000,
            42000,
            22000,
            48000,
            18000,
        ).status
        == "excluded"
    )
    assert (
        calculate_cost_comparison(
            profile,
            "NY",
            12000,
            None,
            22000,
            48000,
            18000,
        ).status
        == "unknown"
    )
    graduate: PlayerProfile = profile.model_copy(update={"degree_level": "Graduate"})
    assert (
        calculate_cost_comparison(
            graduate,
            "CA",
            12000,
            42000,
            22000,
            48000,
            18000,
        ).tuition_and_fees
        == 22000
    )
