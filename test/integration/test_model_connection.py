"""Opt-in provider evaluation of typed tools and structured Gemini output.

This check requires configured Vertex credentials and never runs in fast CI."""

import pytest

from pydantic import BaseModel
from agents import Agent, Runner, ModelSettings, function_tool
from agents.extensions.models.litellm_model import LitellmModel


class ConnectionResult(BaseModel):
    """Describe the known arithmetic result returned by the tool."""

    total: int


@function_tool
def calculate_connection_total(left: int, right: int) -> int:
    """Add two supplied integers explicitly in Python."""
    return left + right


@pytest.mark.model_eval
async def test_gemini_calls_typed_tool_and_returns_structured_result() -> None:
    """Exercise the same adapter used by the deployed generator."""
    from src.config import load_settings

    settings = load_settings()
    agent = Agent(
        name="Connection check",
        instructions="Call calculate_connection_total with 17 and 25. Return its total.",
        tools=[calculate_connection_total],
        model=LitellmModel(model=settings.model_name),
        model_settings=ModelSettings(extra_args=settings.model_arguments),
        output_type=ConnectionResult,
    )
    result = await Runner.run(agent, "Check the connection.")
    assert result.final_output.total == 42
    assert any(item.type == "tool_call_item" for item in result.new_items)
