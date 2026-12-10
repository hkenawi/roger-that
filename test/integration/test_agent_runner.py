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
    """Timeout and unavailable critic publish no assessment and release ownership."""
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
            "team": "Men",
            "arrival_season": "2027",
            "singles_goal": "undecided",
            "athletic_priority": "singles",
            "singles_rating": 11,
            "doubles_goal": "undecided",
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


@pytest.mark.parametrize("slow_stage", ["generating", "reviewing"])
async def test_timeout_identifies_the_stage_that_was_actually_running(
    dataset: RecruitingDataset,
    slow_stage: str,
) -> None:
    """A generator timeout must not be misreported as a completed review failure."""
    settings = load_settings()
    candidate = AgentCandidate(kind="answer", message="A supported explanation.")
    runner = RecruitingTurnRunner(
        create_generator_agent(
            settings,
            ScriptedModel(
                [candidate.model_dump_json()],
                delay=0.1 if slow_stage == "generating" else 0,
            ),
        ),
        create_critic_agent(
            settings,
            ScriptedModel(
                [
                    CriticVerdict(
                        sufficient=True, feedback="Sufficient"
                    ).model_dump_json()
                ],
                delay=0.1 if slow_stage == "reviewing" else 0,
            ),
        ),
        analysis_seconds=0.03,
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    result = await runner.run_turn(dataset, store, session.id, "Explain the school")
    assert result.review_status == "timed_out"
    assert slow_stage in result.message
    assert not session.busy


async def test_generator_receives_current_profile_without_duplicate_review_evidence(
    dataset: RecruitingDataset,
) -> None:
    """Supply current facts directly and keep prior tool payloads out of chat prose."""
    import json

    from openai.types.responses import ResponseFunctionToolCall

    settings: ApplicationSettings = load_settings()
    program_id: str = next(
        program.id
        for program in dataset.programs.values()
        if program.college == "Baylor University" and program.team == "Men"
    )
    candidate: AgentCandidate = AgentCandidate(
        kind="answer",
        message="A supported program explanation.",
        program_ids=[program_id],
    )
    generator: ScriptedModel = ScriptedModel(
        [
            item
            for index in range(2)
            for item in (
                ResponseFunctionToolCall(
                    type="function_call",
                    name="read_program_evidence",
                    call_id=f"facts-{index}",
                    arguments=json.dumps(
                        {"program_id": program_id, "subject_query": "Computer Science"}
                    ),
                ),
                candidate.model_dump_json(),
            )
        ]
    )
    critic: ScriptedModel = ScriptedModel(
        [
            CriticVerdict(sufficient=True, feedback="Sufficient").model_dump_json(),
        ]
        * 2
    )
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings, generator),
        create_critic_agent(settings, critic),
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(session.id, {"singles_goal": "Compete for a roster place"})
    await runner.run_turn(dataset, store, session.id, "Explain Baylor")
    store.update_profile(session.id, {"singles_goal": "Play singles by sophomore year"})
    await runner.run_turn(dataset, store, session.id, "Update that explanation")
    assert "Play singles by sophomore year" in (generator.instructions[-1] or "")
    assert "Compete for a roster place" not in (generator.instructions[-1] or "")
    review_input: object = critic.inputs[-1]
    if isinstance(review_input, list):
        review_message: object = review_input[-1]
        assert isinstance(review_message, dict)
        review_input = review_message.get("content")
    assert isinstance(review_input, str)
    review_payload: dict[str, object] = json.loads(review_input)
    conversation: object = review_payload["conversation"]
    assert isinstance(conversation, list)
    assert all(
        isinstance(message, dict) and "tool_calls" not in message
        for message in conversation
    )
    evidence: object = review_payload["tool_evidence"]
    assert isinstance(evidence, list)
    assert len(evidence) == 1
    assert len(session.activity) == 2


@pytest.mark.parametrize("kind", ["interview", "answer"])
async def test_responses_remove_em_dashes_without_changing_user_messages(
    dataset: RecruitingDataset,
    kind: str,
) -> None:
    """Normalize model prose before review and storage while preserving user input."""
    import json

    settings: ApplicationSettings = load_settings()
    original: str = "Consider Baylor—compare fees — then review your on-court fit."
    expected: str = "Consider Baylor, compare fees, then review your on-court fit."
    generator: ScriptedModel = ScriptedModel(
        [
            json.dumps({"kind": kind, "message": original, "program_ids": []}),
        ]
    )
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings, generator),
        create_critic_agent(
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
    session: PlayerSession = store.create_session()
    result: TurnOutcome = await runner.run_turn(dataset, store, session.id, original)
    assert result.message == expected
    assert result.candidate is not None
    assert result.candidate.message == expected
    assert session.messages[-1].content == expected
    assert session.messages[0].content == original
    if kind == "answer":
        assert session.assessments[-1].answer == expected


@pytest.mark.parametrize("start_year", ["freshman", "sophomore"])
async def test_recommendations_enforce_start_year_and_publish_development_warning(
    dataset: RecruitingDataset,
    start_year: str,
) -> None:
    """An allowed shortfall is disclosed in the reviewed and saved answer."""
    import json

    from dataclasses import replace
    from openai.types.responses import ResponseFunctionToolCall

    from src.recruiting_data.models import ProgramRecord

    settings: ApplicationSettings = load_settings()
    program: ProgramRecord = next(
        p
        for p in dataset.programs.values()
        if p.college == "Baylor University" and p.team == "Men"
    )
    sample: RecruitingDataset = replace(
        dataset,
        programs={program.id: program},
        players_by_program={},
        majors_by_institution={},
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(
        session.id,
        {
            "team": "Men",
            "arrival_season": "2027",
            "degree_level": "Undergraduate",
            "major": "Computer Science",
            "states": ["TX"],
            "annual_budget": 60000,
            "athletic_priority": "singles",
            "singles_rating": 12.1,
            "singles_required": True,
            "singles_start_year": start_year,
        },
    )
    candidate: AgentCandidate = AgentCandidate(
        kind="recommendation",
        message="The matching results are ready.",
        program_ids=[program.id] if start_year == "sophomore" else [],
    )
    reviewer: ScriptedModel = ScriptedModel(
        [
            CriticVerdict(sufficient=True, feedback="Sufficient").model_dump_json(),
        ]
    )
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(
            settings,
            ScriptedModel(
                [
                    ResponseFunctionToolCall(
                        type="function_call",
                        name="find_matching_programs",
                        call_id="goal-search",
                        arguments=json.dumps({"school_query": "", "offset": 0}),
                    ),
                    candidate.model_dump_json(),
                ]
            ),
        ),
        create_critic_agent(settings, reviewer),
    )
    result: TurnOutcome = await runner.run_turn(
        sample, store, session.id, "Find matching schools"
    )
    assert result.review_status == "passed"
    assert bool(session.shortlist) == (start_year == "sophomore")
    if start_year == "sophomore":
        assert "improve by 0.48 UTR" in result.message
        assert "not guaranteed" in result.message
        assert "improve by 0.48 UTR" in json.dumps(reviewer.inputs)
        assert session.messages[-1].content == result.message
        assert session.assessments[-1].answer == result.message


async def test_profile_update_claim_requires_a_successful_save(
    dataset: RecruitingDataset,
) -> None:
    """An acknowledgment without a mutation must be repaired before publication."""
    from openai.types.responses import ResponseFunctionToolCall

    settings: ApplicationSettings = load_settings()
    acknowledgment: AgentCandidate = AgentCandidate(
        kind="interview",
        message="I have updated your singles UTR to 11.2. Would you like an updated analysis?",
    )
    generator: ScriptedModel = ScriptedModel(
        [
            acknowledgment.model_dump_json(),
            ResponseFunctionToolCall(
                type="function_call",
                name="update_player_profile",
                call_id="profile-update",
                arguments='{"changes":[{"field":"singles_rating","value":11.2}]}',
            ),
            acknowledgment.model_dump_json(),
        ]
    )
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings, generator),
        create_critic_agent(settings, ScriptedModel([])),
    )
    result: TurnOutcome = await runner.run_turn(
        dataset, store, session.id, "Update my singles UTR to 11.2"
    )
    assert session.profile.singles_rating == 11.2
    assert result.feedback_returns == 1
    assert result.tool_calls[0].name == "update_player_profile"
    assert result.tool_calls[0].succeeded
    assert len(session.messages) == 2
