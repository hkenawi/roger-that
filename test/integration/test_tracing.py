"""Verify real stdout traces across HTTP, SDK tools, review, and state boundaries.

The probe runs in a fresh process because OpenTelemetry owns one global provider
per process. Only external model responses are controlled; trace IDs, exported
JSON, redaction, and all application operations are real."""

import os
import sys
import json
import asyncio
import subprocess

from pathlib import Path
from pydantic import JsonValue


def run_trace_probe() -> None:
    """Exercise the recruiting lifecycle without model or observability networking."""
    from httpx import Response
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from openai.types.responses import ResponseFunctionToolCall

    from src.agents.models import TurnOutcome
    from src.memory.store import SessionStore
    from test.model_stub import ScriptedModel
    from src.api.app import create_application
    from src.api.models import ApplicationResources
    from src.observability import configure_tracing
    from src.agents.runner import RecruitingTurnRunner
    from src.recruiting_data import load_recruiting_data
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

    settings: ApplicationSettings = load_settings()
    configure_tracing(settings)
    data: RecruitingDataset = load_recruiting_data(settings.workbook_path)
    program: ProgramRecord = next(
        p
        for p in data.programs.values()
        if p.college == "Baylor University" and p.team == "Men"
    )

    def call(
        name: str, arguments: dict[str, object], number: int
    ) -> ResponseFunctionToolCall:
        """Create a normal external tool-selection result with private test values."""
        return ResponseFunctionToolCall(
            type="function_call",
            name=name,
            arguments=json.dumps(arguments),
            call_id=f"call-{number}",
        )

    candidate: AgentCandidate = AgentCandidate(
        kind="comparison", message="PRIVATE_RESPONSE_TEXT", program_ids=[program.id]
    )
    generator: ScriptedModel = ScriptedModel(
        [
            call("read_player_state", {}, 1),
            call(
                "update_player_profile",
                {"changes": [{"field": "annual_budget", "value": 60000}]},
                2,
            ),
            call("find_matching_programs", {"school_query": "Baylor", "offset": 0}, 3),
            call(
                "read_program_evidence",
                {"program_id": program.id, "subject_query": "Computer Science"},
                4,
            ),
            call(
                "compare_recruit_with_program",
                {
                    "program_id": program.id,
                    "temporary_changes": [],
                    "discipline": "both",
                },
                5,
            ),
            call(
                "save_shortlist_entry",
                {"program_id": program.id, "notes": "Ask about Computer Science"},
                6,
            ),
            candidate.model_dump_json(),
            call("find_matching_programs", {"school_query": "Baylor", "offset": 0}, 7),
            call(
                "update_player_profile",
                {"changes": [{"field": "annual_budget", "value": 55000}]},
                8,
            ),
            call("find_matching_programs", {"school_query": "Baylor", "offset": 0}, 9),
            candidate.model_dump_json(),
        ]
    )
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings, generator),
        create_critic_agent(
            settings,
            ScriptedModel(
                [
                    CriticVerdict(
                        sufficient=False, feedback="Explain the comparison evidence"
                    ).model_dump_json(),
                    CriticVerdict(
                        sufficient=True, feedback="Sufficient"
                    ).model_dump_json(),
                ]
            ),
        ),
    )
    app: FastAPI = create_application(settings, data, runner)
    with TestClient(app) as client:
        state: dict[str, JsonValue] = client.post("/api/sessions").json()
        base: str = f"/api/sessions/{state['id']}"
        assert (
            client.patch(
                base + "/profile",
                json={
                    "changes": {
                        "name": "PRIVATE_PROFILE_NAME",
                        "team": "Men",
                        "singles_rating": 11,
                        "doubles_rating": 12,
                    }
                },
            ).status_code
            == 200
        )
        response: Response = client.post(
            base + "/chat",
            json={"query": "PRIVATE_REQUEST_TEXT"},
            headers={
                "traceparent": "00-11111111111111111111111111111111-2222222222222222-01",
            },
        )
        assert response.json()["outcome"]["review_status"] == "passed"
        assert response.headers["x-trace-id"] == "11111111111111111111111111111111"
        assert client.get(base).status_code == 200
        assert client.delete(base + "/shortlist/" + program.id).status_code == 200
        assert (
            client.patch(
                base + "/profile",
                json={"changes": {"annual_budget": "PRIVATE_ERROR_VALUE"}},
            ).status_code
            == 422
        )
        assert client.get("/api/sessions/missing").status_code == 404
        assert client.post(base + "/chat", json={"query": ""}).status_code == 422
        resources: ApplicationResources = app.state.resources
        store: SessionStore = resources.store
        with store.own_operation(state["id"]):
            assert (
                client.patch(
                    base + "/profile", json={"changes": {"name": "busy"}}
                ).status_code
                == 409
            )

        async def check_failure_paths() -> None:
            """Observe real deadline cleanup, invalid tools, and reviewer fallback."""
            timed_runner: RecruitingTurnRunner = RecruitingTurnRunner(
                create_generator_agent(
                    settings, ScriptedModel([candidate.model_dump_json()], delay=1)
                ),
                create_critic_agent(settings, ScriptedModel([])),
                analysis_seconds=0.01,
            )
            timed: TurnOutcome = await timed_runner.run_turn(
                data, store, state["id"], "PRIVATE_TIMEOUT_QUERY"
            )
            assert timed.review_status == "timed_out"
            assert not store.read_session(state["id"]).busy
            interview: AgentCandidate = AgentCandidate(
                kind="interview", message="PRIVATE_INTERVIEW_TEXT", program_ids=[]
            )
            invalid_runner: RecruitingTurnRunner = RecruitingTurnRunner(
                create_generator_agent(
                    settings,
                    ScriptedModel(
                        [
                            call(
                                "read_program_evidence",
                                {"program_id": "missing", "subject_query": ""},
                                7,
                            ),
                            interview.model_dump_json(),
                        ]
                    ),
                ),
                create_critic_agent(settings, ScriptedModel([])),
            )
            invalid: TurnOutcome = await invalid_runner.run_turn(
                data, store, state["id"], "PRIVATE_INVALID_QUERY"
            )
            assert invalid.review_status == "not_required"
            assert not invalid.tool_calls[0].succeeded
            fallback_runner: RecruitingTurnRunner = RecruitingTurnRunner(
                create_generator_agent(
                    settings,
                    ScriptedModel(
                        [
                            call(
                                "read_program_evidence",
                                {"program_id": program.id, "subject_query": ""},
                                8,
                            ),
                            candidate.model_dump_json(),
                        ]
                    ),
                ),
                create_critic_agent(
                    settings, ScriptedModel([RuntimeError("PRIVATE_PROVIDER_ERROR")])
                ),
                fallback_critic=create_critic_agent(
                    settings,
                    ScriptedModel(
                        [
                            CriticVerdict(
                                sufficient=True, feedback="Fallback review passed"
                            ).model_dump_json(),
                        ]
                    ),
                ),
            )
            fallback: TurnOutcome = await fallback_runner.run_turn(
                data, store, state["id"], "Fallback review passed_QUERY"
            )
            assert fallback.review_status == "passed"

        asyncio.run(check_failure_paths())


def test_stdout_traces_keep_workflow_and_mutations_with_debug_details() -> None:
    """Export connected spans to stdout even without external tracing credentials."""
    environment: dict[str, str] = dict(os.environ)
    environment.update(
        {
            "ROGER_TRACING_ENABLED": "true",
            "LANGFUSE_PUBLIC_KEY": "",
            "LANGFUSE_SECRET_KEY": "",
        }
    )
    result: subprocess.CompletedProcess[str] = subprocess.run(
        [
            sys.executable,
            "-c",
            "from test.integration.test_tracing import run_trace_probe; run_trace_probe()",
        ],
        cwd=Path(__file__).resolve().parents[2],
        env=environment,
        capture_output=True,
        text=True,
        timeout=40,
    )
    assert result.returncode == 0, result.stderr[-4000:]
    spans: list[dict[str, JsonValue]] = [
        json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")
    ]
    assert spans
    names: set[str] = {str(span["name"]) for span in spans}
    assert {
        "profile.update",
        "shortlist.save",
        "shortlist.remove",
        "roger.turn",
        "roger.generate",
        "roger.review",
    } <= names
    assert not names.intersection(
        {
            "application.startup",
            "application.shutdown",
            "data.load",
            "data.collection.load",
            "session.create",
            "session.restore",
            "session.operation",
            "programs.find",
            "program.evidence",
            "program.compare",
            "athletic.fit",
            "opportunity.calculate",
            "roger.validate",
            "shortlist.details",
            "fastapi.dependencies",
            "fastapi.endpoint",
            "fastapi.serialization",
        }
    )
    assert "PRIVATE_" not in result.stdout
    chat_spans: list[dict[str, JsonValue]] = [
        span
        for span in spans
        if span["context"]["trace_id"] == "0x11111111111111111111111111111111"
    ]
    assert chat_spans
    assert any(span["name"] == "roger.turn" for span in chat_spans)
    assert (
        sum(
            span["attributes"].get("openinference.span.kind") == "TOOL"
            for span in chat_spans
        )
        == 9
    )
    event_names: set[str] = {
        event["name"] for span in spans for event in span["events"]
    }
    assert {
        "turn.timed_out",
        "operation.cancelled",
        "tool.failed",
        "critic.skipped",
        "critic.failed",
        "critic.fallback",
        "request.received",
        "response.sent",
        "tool.selected",
        "profile.updated",
        "critic.insufficient",
        "critic.passed",
        "revision.requested",
        "response.published",
        "request.rejected",
    } <= event_names
    assert not event_names.intersection(
        {
            "model.requested",
            "model.completed",
            "tool.started",
            "tool.completed",
            "session.created",
            "session.restored",
            "session.operation.acquired",
            "session.operation.released",
            "profile.context.loaded",
            "candidate.generated",
            "candidate.validated",
            "application.ready",
        }
    )
    reviews: list[dict[str, JsonValue]] = [
        event
        for span in chat_spans
        for event in span["events"]
        if event["name"] == "critic.insufficient"
    ]
    assert (
        reviews[0]["attributes"]["roger.critic_feedback"]
        == "Explain the comparison evidence"
    )
    searches: list[dict[str, JsonValue]] = [
        span for span in chat_spans if span["name"] == "find_matching_programs"
    ]
    assert len(searches) == 3
    assert all(
        json.loads(span["attributes"]["roger.tool_arguments"])
        == {"school_query": "Baylor", "offset": 0}
        for span in searches
    )
    assert all(span["attributes"]["roger.tool_call_id"] for span in searches)
    assert (
        searches[0]["attributes"]["roger.profile_fingerprint"]
        == searches[1]["attributes"]["roger.profile_fingerprint"]
    )
    assert (
        searches[1]["attributes"]["roger.profile_fingerprint"]
        != searches[2]["attributes"]["roger.profile_fingerprint"]
    )
    by_id: dict[str, dict[str, JsonValue]] = {
        span["context"]["span_id"]: span for span in chat_spans
    }
    assert all(
        span["parent_id"] == "0x2222222222222222" or span["parent_id"] in by_id
        for span in chat_spans
    )
