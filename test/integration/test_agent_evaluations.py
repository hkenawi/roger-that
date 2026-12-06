"""Opt-in real-model evaluations against the fixed recruiting workbook snapshot.

These checks exercise genuine tool selection and holistic review, separately from
fast deterministic orchestration tests. Credentials and quota are required; no
exact prose or subjective school ordering is prescribed."""

import pytest

from src.config import load_settings
from src.memory.store import SessionStore
from src.agents.runner import RecruitingTurnRunner
from src.observability import configure_tracing
from src.agents.critic.agent import create_critic_agent
from src.recruiting_data.models import RecruitingDataset
from src.agents.generator.agent import create_generator_agent


@pytest.mark.model_eval
async def test_real_agent_clarifies_broad_query(dataset: RecruitingDataset) -> None:
    """A broad discovery question asks for context before offering programs."""
    settings = load_settings()
    configure_tracing(settings)
    runner = RecruitingTurnRunner(
        create_generator_agent(settings), create_critic_agent(settings),
    )
    store: SessionStore = SessionStore()
    session = store.create_session()
    result = await runner.run_turn(dataset, store, session.id, "Find me good tennis schools")
    assert result.review_status == "not_required"
    assert result.candidate is not None
    assert not result.candidate.program_ids
    assert "?" in result.message


@pytest.mark.model_eval
async def test_real_agent_prepares_factual_copyable_introduction(
    dataset: RecruitingDataset,
) -> None:
    """Ground one Baylor introduction in explicit player facts and school tools."""
    settings = load_settings()
    configure_tracing(settings)
    runner = RecruitingTurnRunner(
        create_generator_agent(settings), create_critic_agent(settings),
    )
    store: SessionStore = SessionStore()
    session = store.create_session()
    store.update_profile(session.id, {
        "name": "Jordan", "team": "Men", "singles_rating": 11,
        "major": "Computer Science", "degree_level": "Undergraduate",
        "recruiting_path": "first-time", "arrival_season": "2027",
    })
    result = await runner.run_turn(
        dataset, store, session.id,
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
