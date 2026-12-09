"""Exercise the recruiting-only HTTP workflow with actual internal components.

Only provider responses are controlled. Profile validation, evidence retrieval,
review, shortlisting, and refresh state cross the full application boundary."""

import pytest

from httpx import Response
from pydantic import JsonValue
from fastapi.testclient import TestClient
from openai.types.responses import ResponseFunctionToolCall

from test.model_stub import ScriptedModel
from src.api.app import create_application
from src.agents.runner import RecruitingTurnRunner
from src.agents.critic.agent import create_critic_agent
from src.config import (
    load_settings,
    ApplicationSettings,
)
from src.agents.models import (
    CriticVerdict,
    AgentCandidate,
)
from src.agents.generator.agent import create_generator_agent
from src.recruiting_data.models import (
    ProgramRecord,
    RecruitingDataset,
)


def test_http_profile_comparison_shortlist_and_restore(
    dataset: RecruitingDataset,
) -> None:
    """Restore saved analysis and notes without an introduction feature."""
    settings: ApplicationSettings = load_settings()
    program: ProgramRecord = next(
        item
        for item in dataset.programs.values()
        if item.college == "Baylor University" and item.team == "Men"
    )
    candidate: AgentCandidate = AgentCandidate(
        kind="comparison",
        message="Baylor's evidence is ready to compare.",
        program_ids=[program.id],
    )
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(
            settings,
            ScriptedModel(
                [
                    ResponseFunctionToolCall(
                        type="function_call",
                        name="read_program_evidence",
                        call_id="evidence-1",
                        arguments='{"program_id":"'
                        + program.id
                        + '","subject_query":""}',
                    ),
                    candidate.model_dump_json(),
                ]
            ),
        ),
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
    with TestClient(create_application(settings, dataset, runner)) as client:
        assert client.get("/health").json()["status"] == "ok"
        frontend_response: Response = client.get("/")
        assert frontend_response.status_code == 200
        assert "/app.js?v=" in frontend_response.text
        assert client.get("/app.js").headers["cache-control"] == "no-store"
        session: dict[str, JsonValue] = client.post("/api/sessions").json()
        base: str = f"/api/sessions/{session['id']}"
        assert (
            client.patch(
                base + "/profile",
                json={
                    "changes": {"name": "Jordan", "team": "Men"},
                },
            ).json()["profile"]["name"]
            == "Jordan"
        )
        assert (
            client.patch(
                base + "/profile",
                json={
                    "changes": {"annual_budget": -1},
                },
            ).status_code
            == 422
        )
        response: Response = client.post(
            base + "/chat", json={"query": "Compare Baylor's program"}
        )
        assert response.status_code == 200
        assert response.json()["outcome"]["review_status"] == "passed"
        assert response.json()["session"]["shortlist"] == []
        assert "draft" not in response.json()["session"]
        assert (
            client.patch(
                base + "/draft", json={"subject": "test", "body": "test"}
            ).status_code
            == 404
        )
        assert (
            client.put(
                base + "/shortlist/" + program.id, json={"notes": "Ask about CS"}
            ).status_code
            == 200
        )
        restored: dict[str, JsonValue] = client.get(base).json()
        assert restored["shortlist"][0]["notes"] == "Ask about CS"
        assert len(restored["messages"]) == 3
        assert "now I know your preferences" in restored["messages"][0]["content"]
        assert len(restored["shortlist"]) == 1
        assert client.get("/api/sessions/missing").status_code == 404
        assert (
            client.put(base + "/shortlist/missing", json={"notes": ""}).status_code
            == 404
        )


@pytest.mark.parametrize("approved", [True, False])
def test_approved_recommendations_auto_save_with_team_metrics_and_keep_notes(
    dataset: RecruitingDataset,
    approved: bool,
) -> None:
    """Persist recommended teams once and expose roster facts on refresh."""
    import json

    settings: ApplicationSettings = load_settings()
    schools: list[ProgramRecord] = [
        next(
            program
            for program in dataset.programs.values()
            if program.college == name and program.team == "Men"
        )
        for name in ("Baylor University", "Abilene Christian University")
    ]
    candidate: AgentCandidate = AgentCandidate(
        kind="recommendation",
        message="These two programs fit your requirements.",
        program_ids=[schools[1].id, schools[0].id],
    )
    outputs: list[str | ResponseFunctionToolCall | Exception] = []
    for index in range(2 if approved else 4):
        outputs.extend(
            [
                ResponseFunctionToolCall(
                    type="function_call",
                    name="find_matching_programs",
                    call_id=f"discover-{index}",
                    arguments=json.dumps({"school_query": "", "offset": 0}),
                ),
                ResponseFunctionToolCall(
                    type="function_call",
                    name="read_program_evidence",
                    call_id=f"baylor-{index}",
                    arguments=json.dumps(
                        {"program_id": schools[0].id, "subject_query": ""}
                    ),
                ),
                candidate.model_dump_json(),
            ]
        )
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings, ScriptedModel(outputs)),
        create_critic_agent(
            settings,
            ScriptedModel(
                [
                    CriticVerdict(
                        sufficient=approved, feedback="Review result"
                    ).model_dump_json(),
                ]
                * (2 if approved else 4)
            ),
        ),
    )
    with TestClient(create_application(settings, dataset, runner)) as client:
        base: str = f"/api/sessions/{client.post('/api/sessions').json()['id']}"
        client.patch(
            base + "/profile",
            json={
                "changes": {
                    "team": "Men",
                    "arrival_season": "2027",
                    "singles_goal": "compete",
                    "athletic_priority": "both",
                    "doubles_goal": "undecided",
                    "singles_rating": 11,
                    "doubles_rating": 12,
                    "degree_level": "Undergraduate",
                    "major": "Computer Science",
                    "annual_budget": 60000,
                    "states": ["TX"],
                    "residency_state": "TX",
                }
            },
        )
        response: Response = client.post(
            base + "/chat", json={"query": "Find matching schools"}
        )
        if not approved:
            assert response.json()["outcome"]["review_status"] == "insufficient"
            assert client.get(base).json()["shortlist"] == []
            return
        assert response.json()["outcome"]["review_status"] == "passed"
        saved: list[dict[str, JsonValue]] = response.json()["session"]["shortlist"]
        assert {item["program_id"] for item in saved} == {
            school.id for school in schools
        }
        baylor: dict[str, JsonValue] = next(
            item for item in saved if item["program_id"] == schools[0].id
        )
        assert baylor["details"]["coach_names"] == ["Michael Woodson"]
        assert baylor["details"]["average_singles_utr"] == pytest.approx(13.255)
        assert baylor["details"]["average_doubles_utr"] == pytest.approx(13.039)
        assert baylor["details"]["opportunity"]["senior_count"] == 4
        assert baylor["details"]["opportunity"]["score"] == pytest.approx(29.25)
        client.put(base + "/shortlist/" + schools[0].id, json={"notes": "Keep my note"})
        repeated: Response = client.post(
            base + "/chat", json={"query": "Find matching schools again"}
        )
        assert repeated.json()["outcome"]["review_status"] == "passed"
        restored: list[dict[str, JsonValue]] = client.get(base).json()["shortlist"]
        assert len(restored) == 2
        assert (
            next(item for item in restored if item["program_id"] == schools[0].id)[
                "notes"
            ]
            == "Keep my note"
        )
        changed: Response = client.patch(
            base + "/profile", json={"changes": {"athletic_priority": "singles"}}
        )
        changed_baylor: dict[str, JsonValue] = next(
            item
            for item in changed.json()["shortlist"]
            if item["program_id"] == schools[0].id
        )
        assert changed_baylor["details"]["athletic_fit"]["priority"] == "singles"
        assert changed_baylor["comparison"]["athletic_fit"]["priority"] == "singles"
        client.delete(base + "/shortlist/" + schools[0].id)
        assert len(client.get(base).json()["shortlist"]) == 1
