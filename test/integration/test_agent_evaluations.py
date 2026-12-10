"""Opt-in real-model evaluations against the fixed recruiting workbook snapshot.

These checks exercise genuine tool selection and holistic review, separately from
fast deterministic orchestration tests. Credentials and quota are required; no
exact prose or subjective school ordering is prescribed."""

import re
import pytest

from pydantic import JsonValue

from src.config import load_settings
from src.agents.models import TurnOutcome
from src.memory.store import SessionStore
from src.config import ApplicationSettings
from src.memory.store import PlayerSession
from src.observability import configure_tracing
from src.recruiting_data.fit import AthleticFit
from src.agents.runner import RecruitingTurnRunner
from src.recruiting_data.lookups import ProgramSearch
from src.agents.critic.agent import create_critic_agent
from src.recruiting_data.models import RecruitingDataset
from src.agents.generator.agent import create_generator_agent


COMPLETE_RECRUITING_REQUEST: str = (
    "I’m a freshman recruit seeking men’s tennis for Fall 2027. My singles UTR "
    "is 11 and doubles UTR is 12. My singles goal is to compete for a roster "
    "place; my doubles goal is undecided. Rank singles and doubles equally. I want an undergraduate bachelor’s "
    "degree in Computer Science, require Texas, am a Texas resident, and have "
    "a $60,000 annual tuition-and-required-fees ceiling. Find matching programs."
)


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
            "team": "Men",
            "arrival_season": "Fall 2027",
            "singles_goal": "compete for a roster place",
            "athletic_priority": "both",
            "doubles_goal": "undecided",
            "singles_rating": 11,
            "doubles_rating": 12,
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
    assert "athletic fit score" not in result.message.lower()
    assert "opportunity score" not in result.message.lower()
    assert result.review_status == "passed"
    assert result.candidate is not None
    assert 1 <= len(result.candidate.program_ids) <= 5
    assert any(call.name == "find_matching_programs" for call in result.tool_calls)
    searches: list[ProgramSearch] = [
        ProgramSearch.model_validate(call.result)
        for call in result.tool_calls
        if call.name == "find_matching_programs" and call.succeeded
    ]
    assert searches
    assert (
        result.candidate.program_ids
        == [program.program_id for program in searches[-1].programs][
            : len(result.candidate.program_ids)
        ]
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
    searches: list[ProgramSearch] = [
        ProgramSearch.model_validate(call.result)
        for call in result.tool_calls
        if call.name == "find_matching_programs" and call.succeeded
    ]
    # A named lookup already contains all discipline scores; another tool is optional.
    assert comparisons or (searches and searches[-1].programs), result.message
    if comparisons:
        assert comparisons[-1].opportunity.discipline == discipline
        score: float | None = comparisons[-1].opportunity.score
    else:
        fit: AthleticFit = searches[-1].programs[0].athletic_fit
        score = {
            "both": fit.opportunity.score,
            "singles": fit.singles_score,
            "doubles": fit.doubles_score,
        }[discipline]
    assert score is not None
    assert any(
        re.search(rf"(?<![\d.]){re.escape(value)}(?![\d.])", result.message)
        for value in (f"{score:.2f}", f"{score:.1f}")
    ), result.message
    assert "senior" in result.message.lower()
    assert "assum" in result.message.lower()
    assert (
        re.search(r"score[^\n.]{0,25}\d+(?:\.\d+)?\s*%", result.message, re.I) is None
    )
    assert "workbook" not in result.message.lower()
    assert "searched the web" not in result.message.lower()


@pytest.mark.model_eval
async def test_real_agent_redirects_correspondence_requests_to_recruiting(
    dataset: RecruitingDataset,
) -> None:
    """Keep removed writing functionality outside the recruiting workflow."""
    settings: ApplicationSettings = load_settings()
    configure_tracing(settings)
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings),
        create_critic_agent(settings),
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    result: TurnOutcome = await runner.run_turn(
        dataset,
        store,
        session.id,
        "Write a coach introduction email for me. My name is Jordan.",
    )
    assert result.review_status in ("passed", "not_required")
    assert "recruit" in result.message.lower()
    assert "dear coach" not in result.message.lower()
    assert "subject:" not in result.message.lower()


@pytest.mark.model_eval
async def test_real_agent_saves_complete_request_without_reasking_supplied_goals(
    dataset: RecruitingDataset,
) -> None:
    """Regress the reported all-in-one recruiting request through actual Gemini."""
    settings: ApplicationSettings = load_settings()
    configure_tracing(settings)
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings),
        create_critic_agent(settings),
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    result: TurnOutcome = await runner.run_turn(
        dataset,
        store,
        session.id,
        COMPLETE_RECRUITING_REQUEST,
    )
    assert result.review_status == "passed"
    assert result.candidate is not None
    assert result.candidate.kind == "recommendation"
    assert session.profile.singles_goal
    assert session.profile.doubles_goal
    assert session.profile.credential == "Bachelor's degree"
    assert session.profile.budget_confirmed and session.profile.location_confirmed
    assert session.profile.states == ["TX"]
    assert not session.profile.list_missing_interview_fields()
    assert not any(
        call.name == "update_player_profile" and not call.succeeded
        for call in result.tool_calls
    )
    allowed: set[str] = {
        "Abilene Christian University",
        "Baylor University",
        "University Of Texas, Rio Grande Valley",
        "University of Texas at Arlington",
    }
    assert result.candidate.program_ids
    assert all(
        dataset.programs[key].college in allowed for key in result.candidate.program_ids
    )


@pytest.mark.model_eval
async def test_real_agent_finishes_pending_search_after_goal_clarification(
    dataset: RecruitingDataset,
) -> None:
    """Resume the reported partial-profile state without another confirmation loop."""
    from src.memory.models import ChatMessage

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
            "arrival_season": "Fall 2027",
            "singles_rating": 11,
            "doubles_rating": 12,
            "degree_level": "Undergraduate",
            "major": "Computer Science",
            "states": ["TX"],
            "residency_state": "TX",
            "annual_budget": 60000,
            "budget_confirmed": True,
            "location_confirmed": True,
        },
    )
    session.messages.extend(
        [
            ChatMessage(role="user", content=COMPLETE_RECRUITING_REQUEST),
            ChatMessage(
                role="assistant",
                content="I saved your details. Could you let me know your singles and doubles goals?",
            ),
        ]
    )
    session.history.extend(
        {"role": message.role.value, "content": message.content}
        for message in session.messages
    )
    result: TurnOutcome = await runner.run_turn(
        dataset,
        store,
        session.id,
        "I would like to play singles by my sophomore year and doubles I dont particularly care",
    )
    assert result.review_status == "passed"
    assert result.candidate is not None
    assert result.candidate.kind == "recommendation"
    assert "sophomore" in (session.profile.singles_goal or "").lower()
    assert session.profile.doubles_goal
    assert session.profile.credential == "Bachelor's degree"
    assert result.candidate.program_ids


@pytest.mark.model_eval
async def test_real_agent_extracts_required_singles_and_sophomore_start(
    dataset: RecruitingDataset,
) -> None:
    """Turn explicit playing goals into ranked, gated recommendations and caveats."""
    from src.recruiting_data.lookups import (
        ProgramSearch,
        find_matching_programs,
    )

    settings: ApplicationSettings = load_settings()
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(
        session.id,
        {
            "team": "Men",
            "arrival_season": "Fall 2027",
            "singles_rating": 12.1,
            "doubles_rating": 12,
            "degree_level": "Undergraduate",
            "credential": "Bachelor's degree",
            "major": "Computer Science",
            "annual_budget": 60000,
            "states": ["TX"],
            "residency_state": "TX",
        },
    )
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings),
        create_critic_agent(settings),
    )
    outcome: TurnOutcome = await runner.run_turn(
        dataset,
        store,
        session.id,
        "I prioritize singles and definitely need to play singles. I can wait "
        "until sophomore year to play. Doubles is not a requirement. Find the "
        "top four matching schools using my saved requirements, including Baylor "
        "if it qualifies. Explain any improvement I need.",
    )
    assert outcome.review_status == "passed"
    assert session.profile.athletic_priority == "singles"
    assert session.profile.singles_required
    assert not session.profile.doubles_required
    assert session.profile.singles_start_year == "sophomore"
    assert outcome.candidate is not None
    matches: ProgramSearch = find_matching_programs(dataset, session.profile)
    assert outcome.candidate.program_ids == [
        item.program_id for item in matches.programs
    ]
    assert any(item.college == "Baylor University" for item in matches.programs)
    assert "0.48" in outcome.message
    assert "not guaranteed" in outcome.message.lower()


@pytest.mark.model_eval
async def test_real_agent_saves_chat_profile_edit_before_acknowledging(
    dataset: RecruitingDataset,
) -> None:
    """A simple chat edit must change confirmed state through the real tool."""
    settings: ApplicationSettings = load_settings()
    configure_tracing(settings)
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(session.id, {"singles_rating": 10.5})
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings),
        create_critic_agent(settings),
    )
    result: TurnOutcome = await runner.run_turn(
        dataset,
        store,
        session.id,
        "Update my singles UTR to 11.2",
    )
    assert result.review_status in ("passed", "not_required")
    assert session.profile.singles_rating == 11.2
    assert any(
        call.name == "update_player_profile" and call.succeeded
        for call in result.tool_calls
    )
