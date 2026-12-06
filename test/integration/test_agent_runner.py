"""Verify bounded review and failure behavior through the public turn runner.

Only external provider responses/time are controlled. The SDK executes the real
agents and the store owns operation state throughout the complete turn."""

import pytest

from src.config import load_settings
from src.agents.models import TurnOutcome
from src.memory.store import SessionStore
from test.model_stub import ScriptedModel
from src.config import ApplicationSettings
from src.memory.store import PlayerSession
from src.agents.runner import RecruitingTurnRunner
from src.agents.critic.agent import create_critic_agent
from src.recruiting_data.models import RecruitingDataset
from src.agents.models import (
    CriticVerdict,
    AgentCandidate,
)
from src.agents.generator.agent import create_generator_agent


@pytest.mark.parametrize("failures", [0, 1, 4])
async def test_holistic_review_pass_correction_and_three_feedback_ceiling(
    dataset: RecruitingDataset,
    failures: int,
) -> None:
    """Expose only accepted prose, with at most three returns for revision."""
    settings: ApplicationSettings = load_settings()
    candidate: AgentCandidate = AgentCandidate(
        kind="answer", message="Supported school explanation"
    )
    generator: ScriptedModel = ScriptedModel([candidate.model_dump_json()] * 4)
    verdicts: list[CriticVerdict] = [
        CriticVerdict(sufficient=False, feedback="Address the user's question")
    ] * failures
    verdicts += [CriticVerdict(sufficient=True, feedback="Sufficient")]
    critic: ScriptedModel = ScriptedModel(
        [verdict.model_dump_json() for verdict in verdicts]
    )
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings, generator),
        create_critic_agent(settings, critic),
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    result: TurnOutcome = await runner.run_turn(
        dataset, store, session.id, "Explain this school"
    )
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
    settings: ApplicationSettings = load_settings()
    candidate: AgentCandidate = AgentCandidate(
        kind="answer", message="Unreviewed school explanation"
    )
    for slow in (True, False):
        store: SessionStore = SessionStore()
        session: PlayerSession = store.create_session()
        runner: RecruitingTurnRunner = RecruitingTurnRunner(
            create_generator_agent(
                settings, ScriptedModel([candidate.model_dump_json()])
            ),
            create_critic_agent(
                settings,
                ScriptedModel(
                    [RuntimeError("Provider unavailable")],
                    delay=0.1 if slow else 0,
                ),
            ),
            analysis_seconds=0.02 if slow else 1,
        )
        result: TurnOutcome = await runner.run_turn(
            dataset, store, session.id, "Explain this school"
        )
        assert result.review_status == ("timed_out" if slow else "unavailable")
        assert result.candidate is None
        assert not session.assessments
        assert session.draft is None
        assert not session.busy


async def test_no_matches_is_an_accepted_honest_result(
    dataset: RecruitingDataset,
) -> None:
    """A zero-budget search can explain no matches without inventing a school."""
    from openai.types.responses import ResponseFunctionToolCall

    settings: ApplicationSettings = load_settings()
    generator: ScriptedModel = ScriptedModel(
        [
            ResponseFunctionToolCall(
                type="function_call",
                name="find_matching_programs",
                call_id="empty-1",
                arguments='{"school_query":"","offset":0}',
            ),
            AgentCandidate(
                kind="recommendation",
                message="No programs meet this budget in the snapshot.",
            ).model_dump_json(),
        ]
    )
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings, generator),
        create_critic_agent(
            settings,
            ScriptedModel(
                [
                    CriticVerdict(
                        sufficient=True, feedback="Honest no-match result"
                    ).model_dump_json(),
                ]
            ),
        ),
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(
        session.id,
        {
            "recruiting_path": "first-time",
            "team": "Men",
            "arrival_season": "2027",
            "singles_goal": "undecided",
            "doubles_goal": "undecided",
            "tennis_background": "unknown",
            "degree_level": "Undergraduate",
            "major": "Computer Science",
            "annual_budget": 0,
            "budget_confirmed": True,
            "location_confirmed": True,
        },
    )
    result: TurnOutcome = await runner.run_turn(
        dataset, store, session.id, "Find programs within my budget"
    )
    assert result.review_status == "passed"
    assert result.candidate is not None
    assert not result.candidate.program_ids


async def test_alternate_reviewer_failure_uses_configured_gemini_fallback(
    dataset: RecruitingDataset,
) -> None:
    """A configured alternate failure can still complete through Gemini review."""
    settings: ApplicationSettings = load_settings()
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(
            settings,
            ScriptedModel(
                [
                    AgentCandidate(
                        kind="answer", message="A qualified answer."
                    ).model_dump_json(),
                ]
            ),
        ),
        create_critic_agent(settings, ScriptedModel([RuntimeError("Unavailable")])),
        fallback_critic=create_critic_agent(
            settings,
            ScriptedModel(
                [
                    CriticVerdict(
                        sufficient=True, feedback="Sufficient"
                    ).model_dump_json(),
                ]
            ),
        ),
    )
    store: SessionStore = SessionStore()
    result: TurnOutcome = await runner.run_turn(
        dataset, store, store.create_session().id, "Explain the evidence"
    )
    assert result.review_status == "passed"
    assert result.candidate is not None
