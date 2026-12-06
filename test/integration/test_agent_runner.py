"""Verify bounded review and failure behavior through the public turn runner.

Only external provider responses/time are controlled. The SDK executes the real
agents and the store owns operation state throughout the complete turn."""

import pytest

from src.config import load_settings
from test.model_stub import ScriptedModel
from src.memory.store import SessionStore
from src.agents.models import AgentCandidate, CriticVerdict
from src.agents.runner import RecruitingTurnRunner
from src.agents.critic.agent import create_critic_agent
from src.recruiting_data.models import RecruitingDataset
from src.agents.generator.agent import create_generator_agent


@pytest.mark.parametrize("failures", [0, 1, 4])
async def test_holistic_review_pass_correction_and_three_feedback_ceiling(
    dataset: RecruitingDataset,
    failures: int,
) -> None:
    """Expose only accepted prose, with at most three returns for revision."""
    settings = load_settings()
    candidate = AgentCandidate(kind="answer", message="Supported school explanation")
    generator = ScriptedModel([candidate.model_dump_json()] * 4)
    verdicts = [CriticVerdict(sufficient=False, feedback="Address the user's question")] * failures
    verdicts += [CriticVerdict(sufficient=True, feedback="Sufficient")]
    critic = ScriptedModel([verdict.model_dump_json() for verdict in verdicts])
    runner = RecruitingTurnRunner(
        create_generator_agent(settings, generator),
        create_critic_agent(settings, critic),
    )
    store: SessionStore = SessionStore()
    session = store.create_session()
    result = await runner.run_turn(dataset, store, session.id, "Explain this school")
    assert result.review_status == ("insufficient" if failures == 4 else "passed")
    assert result.reviews == (4 if failures == 4 else failures + 1)
    assert result.feedback_returns == min(failures, 3)
    assert len(session.messages) == 2
    assert not session.busy
    assert (result.candidate is not None) == (failures != 4)
    assert len(session.assessments) == (0 if failures == 4 else 1)


async def test_deadline_and_missing_reviewer_never_publish_unreviewed_answer(
    dataset: RecruitingDataset,
) -> None:
    """Timeout and unavailable critic leave no draft and release session ownership."""
    settings = load_settings()
    candidate = AgentCandidate(kind="answer", message="Unreviewed school explanation")
    for slow in (True, False):
        store: SessionStore = SessionStore()
        session = store.create_session()
        runner = RecruitingTurnRunner(
            create_generator_agent(settings, ScriptedModel([candidate.model_dump_json()])),
            create_critic_agent(settings, ScriptedModel(
                [RuntimeError("Provider unavailable")], delay=0.1 if slow else 0,
            )),
            analysis_seconds=0.02 if slow else 1,
        )
        result = await runner.run_turn(dataset, store, session.id, "Explain this school")
        assert result.review_status == ("timed_out" if slow else "unavailable")
        assert result.candidate is None
        assert not session.assessments
        assert session.draft is None
        assert not session.busy
