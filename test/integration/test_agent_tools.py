"""Run the focused SDK tools with trusted context over the real workbook.

The SDK tool invocation boundary is public: model arguments never select another
session. This workflow verifies validated profile edits and idempotent shortlist
mutations without replacing any internal collaborator."""

import json

from pydantic import JsonValue
from agents import FunctionTool
from agents.tool_context import ToolContext

from src.memory.store import SessionStore
from src.memory.store import PlayerSession
from src.recruiting_data.models import RecruitingDataset
from src.agents.generator.tools import (
    RecruitingContext,
    create_generator_tools,
)


async def test_tools_save_explicit_profile_and_shortlist_in_current_session(
    dataset: RecruitingDataset,
) -> None:
    """Resolve a real program and save it twice without duplicate entries."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    other: PlayerSession = store.create_session()
    context: RecruitingContext = RecruitingContext(
        dataset=dataset, store=store, session_id=session.id
    )
    tools: dict[str, FunctionTool] = {
        tool.name: tool for tool in create_generator_tools()
    }
    wrapper: ToolContext[RecruitingContext] = ToolContext(
        context=context,
        tool_name="workflow",
        tool_call_id="test",
        tool_arguments="{}",
    )
    updated: dict[str, JsonValue] = json.loads(
        await tools["update_player_profile"].on_invoke_tool(
            wrapper,
            json.dumps({"changes": [{"field": "name", "value": "Jordan"}]}),
        )
    )
    assert updated["profile"]["name"] == "Jordan"
    result: dict[str, JsonValue] = json.loads(
        await tools["find_matching_programs"].on_invoke_tool(
            wrapper,
            json.dumps({"school_query": "Baylor", "offset": 0}),
        )
    )
    program_id: str = result["programs"][0]["program_id"]
    for _ in range(2):
        await tools["save_shortlist_entry"].on_invoke_tool(
            wrapper,
            json.dumps({"program_id": program_id, "notes": "Ask about CS"}),
        )
    assert len(session.shortlist) == 1
    assert not other.shortlist
    assert other.profile.name is None
    assert len(context.tool_calls) == 4
    assert all(call.succeeded for call in context.tool_calls)
