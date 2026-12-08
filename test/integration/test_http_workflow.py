"""Exercise the recruiting-only HTTP workflow with actual internal components.

Only provider responses are controlled. Profile validation, evidence retrieval,
review, shortlisting, and refresh state cross the full application boundary."""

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
