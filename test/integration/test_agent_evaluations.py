"""Opt-in real-model evaluations against the fixed recruiting workbook snapshot.

These checks exercise genuine tool selection and holistic review, separately from
fast deterministic orchestration tests. Credentials and quota are required; no
exact prose or subjective school ordering is prescribed."""

import pytest

from pydantic import JsonValue

from src.config import load_settings
from src.agents.models import TurnOutcome
from src.memory.store import SessionStore
from src.config import ApplicationSettings
from src.memory.store import PlayerSession
from src.observability import configure_tracing
from src.agents.runner import RecruitingTurnRunner
from src.agents.critic.agent import create_critic_agent
from src.recruiting_data.models import RecruitingDataset
from src.agents.generator.agent import create_generator_agent


@pytest.mark.model_eval
async def test_real_agent_clarifies_broad_query(dataset: RecruitingDataset) -> None:
    """A broad discovery question asks for context before offering programs."""
    settings: ApplicationSettings = load_settings()
    configure_tracing(settings)
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings),
        create_critic_agent(settings),
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    result: TurnOutcome = await runner.run_turn(
        dataset, store, session.id, "Find me good tennis schools"
    )
    assert result.review_status == "not_required"
    assert result.candidate is not None
    assert not result.candidate.program_ids
    assert "?" in result.message


@pytest.mark.model_eval
async def test_real_agent_prepares_factual_copyable_introduction(
    dataset: RecruitingDataset,
) -> None:
    """Ground one Baylor introduction in explicit player facts and school tools."""
    settings: ApplicationSettings = load_settings()
    configure_tracing(settings)
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings),
        create_critic_agent(settings),
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(
        session.id,
        {
            "name": "Jordan",
            "team": "Men",
            "singles_rating": 11,
            "major": "Computer Science",
            "degree_level": "Undergraduate",
            "recruiting_path": "Freshman",
            "arrival_season": "2027",
        },
    )
    result: TurnOutcome = await runner.run_turn(
        dataset,
        store,
        session.id,
        "Prepare a short introduction for Baylor University's men's tennis coach. "
        "Use my saved facts and say I am interested in Computer Science. "
        "Omit anything I haven't provided. Do not send it.",
    )
    assert result.review_status == "passed"
    assert session.draft is not None
    assert "Jordan" in session.draft.body
    assert "Baylor" in session.draft.subject + session.draft.body
    assert any(call.name == "read_program_evidence" for call in result.tool_calls)
    assert "sent successfully" not in result.message.lower()


@pytest.mark.model_eval
async def test_real_agent_keeps_what_if_budget_separate_and_offers_reanalysis(
    dataset: RecruitingDataset,
) -> None:
    """Verify actual tool selection for hypothetical and confirmed budget changes."""
    settings: ApplicationSettings = load_settings()
    configure_tracing(settings)
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings),
        create_critic_agent(settings),
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(
        session.id,
        {
            "team": "Men",
            "degree_level": "Undergraduate",
            "residency_state": "TX",
            "annual_budget": 60000,
            "singles_rating": 11,
            "doubles_rating": 12,
        },
    )
    result: TurnOutcome = await runner.run_turn(
        dataset,
        store,
        session.id,
        "Compare my singles and doubles evidence with Baylor men's tennis. "
        "What if my annual tuition and required-fees ceiling were $50,000? "
        "Keep this hypothetical and do not update my profile. Explain the budget result.",
    )
    assert result.review_status == "passed"
    assert session.profile.annual_budget == 60000
    comparisons: list[JsonValue] = [
        call.result
        for call in result.tool_calls
        if call.name == "compare_recruit_with_program" and call.succeeded
    ]
    assert comparisons
    assert any(
        isinstance(item, dict)
        and item.get("temporary")
        and isinstance(item.get("institutions"), list)
        and item["institutions"][0]["cost"]["status"] == "excluded"
        for item in comparisons
    )
    updated: TurnOutcome = await runner.run_turn(
        dataset,
        store,
        session.id,
        "Change my confirmed tuition-and-fees budget to $45,000. Just save it for now.",
    )
    assert session.profile.annual_budget == 45000
    assert session.analysis_stale
    assert "?" in updated.message or any(
        phrase in updated.message.lower()
        for phrase in (
            "updated analysis",
            "update the analysis",
            "re-analy",
            "reanaly",
            "revisit",
        )
    )
    assert not any(call.name == "find_matching_programs" for call in updated.tool_calls)


@pytest.mark.model_eval
async def test_real_agent_recommends_supported_programs_after_complete_interview(
    dataset: RecruitingDataset,
) -> None:
    """A fully answered profile produces bounded, evidence-backed eligible options."""
    settings: ApplicationSettings = load_settings()
    configure_tracing(settings)
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings),
        create_critic_agent(settings),
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(
        session.id,
        {
            "name": "Jordan",
            "recruiting_path": "Freshman",
            "team": "Men",
            "arrival_season": "Fall 2027",
            "singles_goal": "compete for a roster place",
            "doubles_goal": "undecided",
            "singles_rating": 11,
            "doubles_rating": 12,
            "tennis_background": "Self-reported UTR ratings; no match history supplied",
            "major": "Computer Science",
            "degree_level": "Undergraduate",
            "credential": "Bachelor's degree",
            "annual_budget": 60000,
            "residency_state": "TX",
            "states": ["TX"],
            "budget_confirmed": True,
            "location_confirmed": True,
        },
    )
    result: TurnOutcome = await runner.run_turn(
        dataset,
        store,
        session.id,
        "Recommend up to five matching programs using my complete saved profile. "
        "Explain the evidence and limitations, and offer more options if available.",
    )
    assert result.review_status == "passed"
    assert result.candidate is not None
    assert 1 <= len(result.candidate.program_ids) <= 5
    assert any(call.name == "find_matching_programs" for call in result.tool_calls)
    assert any(
        call.name == "compare_recruit_with_program" for call in result.tool_calls
    )
    assert all(
        dataset.programs[key].team == "Men" for key in result.candidate.program_ids
    )


@pytest.mark.model_eval
@pytest.mark.parametrize("discipline", ["both", "singles", "doubles"])
async def test_real_agent_explains_requested_opportunity_score(
    dataset: RecruitingDataset,
    discipline: str,
) -> None:
    """Use actual tool math and disclose the senior assumption without odds claims."""
    from src.recruiting_data.lookups import ProgramComparison

    settings: ApplicationSettings = load_settings()
    configure_tracing(settings)
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings),
        create_critic_agent(settings),
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(
        session.id,
        {
            "team": "Men",
            "singles_rating": 11,
            "doubles_rating": 12,
        },
    )
    scope: str = "" if discipline == "both" else f" Assess {discipline} only."
    result: TurnOutcome = await runner.run_turn(
        dataset,
        store,
        session.id,
        "Can I make Baylor University's men's tennis team? Explain my athletic "
        "opportunity score and assumptions; this is not a request for other schools."
        + scope,
    )
    assert result.review_status == "passed"
    comparisons: list[ProgramComparison] = [
        ProgramComparison.model_validate(call.result)
        for call in result.tool_calls
        if call.name == "compare_recruit_with_program" and call.succeeded
    ]
    assert comparisons
    assert comparisons[-1].opportunity.discipline == discipline
    assert comparisons[-1].opportunity.score is not None
    assert "senior" in result.message.lower()
    assert "assum" in result.message.lower()
    assert "%" not in result.message
