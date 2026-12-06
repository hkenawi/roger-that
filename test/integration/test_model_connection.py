"""Opt-in provider evaluation of typed tools and structured Gemini output.

This check requires configured Vertex credentials and never runs in fast CI."""

import pytest

from agents import RunResult
from pydantic import BaseModel
from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace import TracerProvider
from agents import (
    Agent,
    Runner,
    ModelSettings,
    function_tool,
)
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from src.config import ApplicationSettings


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

    settings: ApplicationSettings = load_settings()
    from agents.extensions.models.litellm_model import LitellmModel

    exporter: InMemorySpanExporter = InMemorySpanExporter()
    provider: TracerProvider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    instrumentor: OpenAIAgentsInstrumentor = OpenAIAgentsInstrumentor()
    instrumentor.instrument(tracer_provider=provider)
    agent: Agent[None] = Agent(
        name="Connection check",
        instructions="Call calculate_connection_total with 17 and 25. Return its total.",
        tools=[calculate_connection_total],
        model=LitellmModel(model=settings.model_name),
        model_settings=ModelSettings(
            include_usage=True, extra_args=settings.model_arguments
        ),
        output_type=ConnectionResult,
    )
    try:
        result: RunResult = await Runner.run(agent, "Check the connection.")
        assert result.final_output.total == 42
        assert any(item.type == "tool_call_item" for item in result.new_items)
        spans: tuple[ReadableSpan, ...] = exporter.get_finished_spans()
        assert any(
            span.attributes.get("openinference.span.kind") == "TOOL" for span in spans
        )
        assert any(
            span.attributes.get("openinference.span.kind") == "LLM" for span in spans
        )
        assert any(
            span.attributes.get("llm.token_count.total", 0) > 0 for span in spans
        )
    finally:
        instrumentor.uninstrument()
        provider.shutdown()
