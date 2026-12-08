"""Exercise the public HTTP workflow with real internal data and session state.

Only external provider responses are scripted. The test crosses the SDK tool,
critic, routes, and state boundaries, including restart and invalid-edit paths."""

from httpx import Response
from pydantic import JsonValue
from fastapi.testclient import TestClient
from openai.types.responses import ResponseFunctionToolCall

from src.config import load_settings
from test.model_stub import ScriptedModel
from src.api.app import create_application
from src.config import ApplicationSettings
from src.agents.runner import RecruitingTurnRunner
from src.recruiting_data.models import ProgramRecord
from src.agents.critic.agent import create_critic_agent
from src.recruiting_data.models import RecruitingDataset
from src.agents.models import (
    CriticVerdict,
    AgentCandidate,
)
from src.agents.generator.agent import create_generator_agent


def test_http_profile_chat_shortlist_draft_and_restore(
    dataset: RecruitingDataset,
) -> None:
    """Publish a reviewed draft and restore its edited version by session ID."""
    settings: ApplicationSettings = load_settings()
    program: ProgramRecord = next(
        item
        for item in dataset.programs.values()
        if item.college == "Baylor University" and item.team == "Men"
    )
    candidate: AgentCandidate = AgentCandidate(
        kind="introduction",
        message="Your introduction is ready to review and copy.",
        program_ids=[program.id],
        introduction={
            "program_id": program.id,
            "subject": "Jordan — prospective recruit",
            "body": "Coach, I am Jordan — I am interested in Baylor - and Computer Science.",
        },
    )
    provider_output: str = (
        candidate.model_dump_json()
        .replace(
            "Jordan, prospective recruit",
            "Jordan — prospective recruit",
        )
        .replace(
            "Coach, I am Jordan, I am interested in Baylor, and Computer Science.",
            "Coach, I am Jordan — I am interested in Baylor - and Computer Science.",
        )
    )
    model: ScriptedModel = ScriptedModel(
        [
            ResponseFunctionToolCall(
                type="function_call",
                name="read_program_evidence",
                call_id="evidence-1",
                arguments='{"program_id":"' + program.id + '","subject_query":""}',
            ),
            provider_output,
        ]
    )
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings, model),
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
            base + "/chat", json={"query": "Prepare my introduction"}
        )
        assert response.status_code == 200
        assert response.json()["outcome"]["review_status"] == "passed"
        assert response.json()["session"]["draft"]["program_id"] == program.id
        assert (
            response.json()["session"]["draft"]["subject"]
            == "Jordan, prospective recruit"
        )
        assert (
            response.json()["session"]["draft"]["body"]
            == "Coach, I am Jordan, I am interested in Baylor, and Computer Science."
        )
        assert (
            client.put(
                base + "/shortlist/" + program.id, json={"notes": "CS"}
            ).status_code
            == 200
        )
        assert (
            client.patch(
                base + "/draft",
                json={
                    "subject": "Edited subject",
                    "body": "My edited introduction — with experience - and a video: https://example.com/my-video",
                },
            ).status_code
            == 200
        )
        restored: dict[str, JsonValue] = client.get(base).json()
        assert restored["draft"]["subject"] == "Edited subject"
        assert (
            restored["draft"]["body"]
            == "My edited introduction, with experience, and a video: https://example.com/my-video"
        )
        assert restored["draft"]["user_edited"]
        assert len(restored["messages"]) == 3
        assert "now I know your preferences" in restored["messages"][0]["content"]
        assert len(restored["shortlist"]) == 1
        assert client.get("/api/sessions/missing").status_code == 404
        assert (
            client.put(base + "/shortlist/missing", json={"notes": ""}).status_code
            == 404
        )
